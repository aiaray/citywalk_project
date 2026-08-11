import json
import re
import time

from openai import OpenAI
from requests.exceptions import Timeout

from citywalk_app.config import CONFIG, logger
from citywalk_app.services.constraints import parse_constraints
from citywalk_app.services.route_planner import adjust_route_to_range, is_route_in_range


client = OpenAI(base_url=CONFIG["LLM_API_URL"], api_key=CONFIG["LLM_API_KEY"])

def extract_json_from_response(response_text):
    try:
        json_match = re.search(r"\{.*\}", response_text, re.DOTALL)
        if not json_match:
            raise ValueError("未找到有效JSON")
        return json.loads(json_match.group())
    except json.JSONDecodeError as e:
        logger.error(f"JSON解析失败: {str(e)}，原始文本前500字符: {response_text[:500]}")
        raise
    except Exception as e:
        logger.error(f"提取JSON失败: {str(e)}")
        raise

def extract_deepseek_thoughts(text):
    """提取 <think> 思考过程 和 最终回答部分"""
    think = ""
    answer = text
    m = re.search(r"<think>(.*?)</think>", text, re.S)
    if m:
        think = m.group(1).strip()
        answer = text.replace(m.group(0), "").strip()
    return think, answer

def call_llm_for_dataset(user_profile, user_input):
    # 解析约束（生成完整约束和展示约束）
    full_constraints, display_constraints = parse_constraints(user_input, user_profile)
    
    # 构造System Prompt，强调严格的输出格式
    system_prompt = f"""你是上海POI路线规划专家，必须严格遵守以下约束：
### 1. 路线距离约束（核心）
- 区间要求：实际步行总距离必须在{full_constraints['distance_min']/1000}km-{full_constraints['distance_max']/1000}km之间
- 默认基准：用户无明确要求时，推荐以{full_constraints['distance_base']/1000}km为核心
- 区域要求：POI需集中在上海同一或相邻区域，避免跨区导致距离失控

### 2. 时间约束
- 总时间 = 步行时间 + 所有POI停留时间 ≤ {full_constraints['time_limit_min']}分钟（{full_constraints['time']}）
- 停留时间：单POI15-45分钟（自然/历史类30-45分钟，美食/潮流类15-30分钟）

### 3. POI要求
- 数量：{CONFIG['POI_COUNT_RANGE'][0]}-{CONFIG['POI_COUNT_RANGE'][1]}个（上海真实地点）
- 类型：从{', '.join(CONFIG['ALLOWED_TYPES'])}中选，优先{full_constraints['type']}
- 经纬度：精确到小数点后4位（如121.4875，31.2272），必须为数字类型（无引号）

### 输出格式（严格JSON，仅包含指定字段，禁止添加任何额外字段）
{{
  "constraints": {{
    "time": "{display_constraints['time']}",
    "distance": "{display_constraints['distance']}",
    "location": "{display_constraints['location']}",
    "budget": "{display_constraints['budget']}",
    "type": {json.dumps(display_constraints['type'])}
  }},
  "pois": [
    {{
      "name": "上海真实POI名称",
      "longitude": 0.0000,  # 经度，数字类型，4位小数
      "latitude": 0.0000,   # 纬度，数字类型，4位小数
      "type": "",  # 类型，可多个（逗号分隔）
      "reason": "1. 结合用户画像{user_profile[:30]}...；2. 符合{display_constraints['type'][0]}类型；3. 助力路线距离合规",
      "time": "停留时间（如'10分钟','20分钟'等）"
    }}
  ]
}}

特别注意：
- 输出只能是上述格式的JSON，不能有任何多余文字
- 严格按照字段列表输出，不得添加额外字段（如location、address等）
- longitude和latitude必须是数字类型，不能带引号
"""

    user_prompt = f"用户画像：{user_profile}\n用户需求：{user_input}\n请按3-10km区间和{full_constraints['distance_base']/1000}km基准生成路线"

    # LLM调用+重试
    for attempt in range(CONFIG["LLM_MAX_RETRIES"]):
        try:
            completion = client.chat.completions.create(
                model=CONFIG["LLM_MODEL"],
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.55,
                max_tokens=2500,
                timeout=120
            )

            raw_reply = completion.choices[0].message.content

            # 提取 DeepSeek 思考链
            think, answer = extract_deepseek_thoughts(raw_reply)
            if think:
                logger.info("[LLM思考链]:\n" + think)
            

            json_output = extract_json_from_response(answer)
            pois = json_output["pois"]

            # 验证并清理POI字段
            for poi in pois:
                # 验证并转换经纬度为数字
                try:
                    poi["longitude"] = round(float(poi["longitude"]), 4)
                    poi["latitude"] = round(float(poi["latitude"]), 4)
                except:
                    raise ValueError(f"POI「{poi.get('name')}」经纬度错误（需为数字，如121.4875）")
                
                # 确保停留时间格式正确
                if not re.search(r'(\d+)(小时|分钟|h)', poi.get("time", "")):
                    poi["time"] = CONFIG["DEFAULT_STAY_TIME"]
                
                # 移除可能存在的额外字段
                allowed_keys = ["name", "longitude", "latitude", "type", "reason", "time"]
                for key in list(poi.keys()):
                    if key not in allowed_keys:
                        del poi[key]

            # 预校验路线是否符合区间
            is_pre_valid, pre_msg = is_route_in_range(pois, full_constraints)
            if not is_pre_valid:
                raise ValueError(f"路线预校验失败：{pre_msg}")

            # 调整路线至合理区间
            adjusted_pois, route_info = adjust_route_to_range(pois, full_constraints)
            actual_dist = route_info["distance"]

            # 最终验证区间和时间
            if not (full_constraints["distance_min"] - 500 <= actual_dist <= full_constraints["distance_max"] + 500):
                raise ValueError(f"路线距离仍超出3-10km区间：{actual_dist:.0f}米（已尽力调整）")
            if route_info["total_time_min"] > full_constraints["time_limit_min"] + 10:
                raise ValueError(f"总时间超约束：{route_info['total_time_min']:.0f}分钟（约束{full_constraints['time_limit_min']}分钟）")

            # 使用精简的约束信息
            json_output["constraints"] = display_constraints
            json_output["pois"] = adjusted_pois            
            full_path = route_info.get("path", {}).get("full", []) or []

            try:
                json_output["path"] = [[float(pt[0]), float(pt[1])] for pt in full_path]
            except Exception:       
                json_output["path"] = []

            logger.info(f"LLM调用成功（第{attempt+1}次）：路线{actual_dist:.0f}米（3-10km区间内），总时间{route_info['total_time_min']:.0f}分钟")
            return (
                json_output,
                actual_dist,
                route_info["duration"],
                [p["time"] for p in adjusted_pois],
            )

        except Timeout:
            logger.warning(f"LLM超时（第{attempt+1}次），{CONFIG['LLM_RETRY_DELAYS'][attempt]}秒后重试")
            if attempt < CONFIG["LLM_MAX_RETRIES"] - 1:
                time.sleep(CONFIG["LLM_RETRY_DELAYS"][attempt])
            else:
                raise Exception(f"LLM调用超时（重试{CONFIG['LLM_MAX_RETRIES']}次）")
        except Exception as e:
            error_msg = str(e)
            logger.error(f"LLM调用失败（第{attempt+1}次）：{error_msg}")
            if attempt < CONFIG["LLM_MAX_RETRIES"] - 1:
                user_prompt = f"用户画像：{user_profile}\n用户需求：{user_input}\n上一次失败原因：{error_msg}\n请修正：1. 确保POI步行距离在3-10km；2. 总时间≤{full_constraints['time_limit_min']}分钟；3. POI数量{CONFIG['POI_COUNT_RANGE'][0]}-{CONFIG['POI_COUNT_RANGE'][1]}个；4. 只保留指定字段，不要添加额外字段"
                time.sleep(CONFIG["LLM_RETRY_DELAYS"][attempt])
            else:
                raise Exception(f"LLM调用失败（重试{CONFIG['LLM_MAX_RETRIES']}次）：{error_msg}")

def call_llm_modify_existing_route(last_route, user_turn, user_tags):
    old_pois = last_route["pois"]
    poi_names = [p["name"] for p in old_pois]

    sys_prompt = f"""
你是上海CityWalk路线的微调助手。
当前路线：{', '.join(poi_names)}

任务：
- 根据用户的新需求，只做必要微调
- 优先保留原路线与区域
- 允许：替换 / 删除 / 新增 少量POI
- POI总数保持 3-6，不要大变动
- 返回“新的POI名称列表”，不要提供经纬度
- 格式必须是JSON：
{{
 "keep": [...],
 "drop": [...],
 "add": [...]
}}
"""

    user_prompt = f"用户新需求：{user_turn}\n用户画像：{user_tags}"

    completion = client.chat.completions.create(
        model=CONFIG["LLM_MODEL"],
        messages=[
            {"role": "system", "content": sys_prompt},
            {"role": "user", "content": user_prompt}
        ],
        temperature=0.4,
        max_tokens=800
    )

    raw = completion.choices[0].message.content
    think, answer = extract_deepseek_thoughts(raw)
    logger.info("[修改思考链] " + think[:200])

    data = extract_json_from_response(answer)
    keep = data.get("keep", poi_names)
    drop = data.get("drop", [])
    add = data.get("add", [])

    new_list = []
    for n in poi_names:
        if n not in drop:
            new_list.append(n)
    for n in add:
        if n not in new_list:
            new_list.append(n)

    new_input = " ".join(new_list)
    output, actual_dist, actual_dur, poi_times = call_llm_for_dataset(user_tags, new_input)

    output["modify_basis"] = {
        "old_route": poi_names,
        "keep": keep,
        "drop": drop,
        "add": add,
        "model_thought": think
    }

    return output, actual_dist, actual_dur, poi_times
