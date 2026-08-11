import pandas as pd
import random
import numpy as np
import requests
import json
import re
import math
from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
import logging
from openai import OpenAI
from dotenv import load_dotenv
import jieba
from rapidfuzz import fuzz
import time
from requests.exceptions import Timeout
import os  # 新增：用于文件路径处理

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(BASE_DIR, ".env"))

app = Flask(__name__)
CORS(app, resources={r"/plan_route": {"origins": "*"}}, supports_credentials=True)

# 配置参数（新增Excel数据路径、输出JSON数据集路径）
CONFIG = {
    "POI_DATA_PATH": os.getenv("POI_DATA_PATH", os.path.join(BASE_DIR, "data", "processed", "poiiii.csv")),
    "USER_DATA_PATH": os.getenv("USER_DATA_PATH", os.path.join(BASE_DIR, "data", "raw", "user_profile_input.xlsx")), 
    "OUTPUT_DATASET_PATH": os.getenv("OUTPUT_DATASET_PATH", os.path.join(BASE_DIR, "data", "processed", "dataset.json")),
    "LLM_API_URL": os.getenv("LLM_API_URL", "https://integrate.api.nvidia.com/v1"),
    "LLM_API_KEY": os.getenv("NVIDIA_API_KEY", ""),
    "LLM_MODEL": "deepseek-ai/deepseek-r1",
    "ALLOWED_TYPES": ["自然休闲型", "历史文化型", "美食体验型", "艺术潮流型", "社交娱乐型"],
    "GAODE_API_KEY": os.getenv("GAODE_API_KEY", ""),
    "LLM_MAX_RETRIES": 5,  # LLM调用最大重试次数
    "LLM_RETRY_DELAYS": [2, 4, 8, 16, 32]  # 重试延迟（秒）
}

# 初始化LLM客户端
client = OpenAI(base_url=CONFIG["LLM_API_URL"], api_key=CONFIG["LLM_API_KEY"])

# ---------------------- 新增：Excel数据读取函数 ----------------------
def read_user_excel(file_path):
    """
    从Excel读取user_profile和input配对数据
    假设Excel包含两列："user_profile"（用户画像）、"input"（用户自然语言输入）
    返回格式：列表，每个元素为{"user_profile": "...", "input": "..."}
    """
    try:
        # 读取Excel，仅保留"user_profile"和"input"列
        df = pd.read_excel(file_path, usecols=["user_profile", "input"])
        # 过滤空值（排除user_profile或input为空的行）
        df = df.dropna(subset=["user_profile", "input"])
        # 转换为字典列表
        user_data_list = df.to_dict("records")
        logger.info(f"成功读取Excel数据，共{len(user_data_list)}条有效用户数据")
        return user_data_list
    except Exception as e:
        logger.error(f"读取Excel失败：{str(e)}", exc_info=True)
        raise Exception(f"Excel读取错误：{str(e)}")

# ---------------------- 优化：LLM调用函数（适配数据集生成） ----------------------
def extract_json_from_response(response_text):
    """从LLM返回的文本中提取纯JSON（处理可能的多余字符）"""
    try:
        # 正则匹配JSON格式内容（匹配{}包裹的完整JSON）
        json_match = re.search(r"\{.*\}", response_text, re.DOTALL)
        if not json_match:
            raise ValueError("LLM返回结果中未找到有效JSON")
        json_str = json_match.group()
        # 解析JSON
        return json.loads(json_str)
    except json.JSONDecodeError as e:
        logger.error(f"JSON解析失败：{str(e)}，原始文本：{response_text[:500]}")
        raise
    except Exception as e:
        logger.error(f"提取JSON失败：{str(e)}")
        raise

def call_llm_for_dataset(user_profile, user_input):
    """
    调用LLM，根据user_profile和user_input生成符合格式的output
    输出严格匹配：{"constraints": {...}, "pois": [...]}
    """
    # 构造System Prompt（强调格式约束和任务要求）
    system_prompt = f"""你需要完成以下任务：
1. 结合用户画像（{user_profile}）和用户输入（{user_input}），提取结构化约束条件。
2. 根据约束条件，推荐符合要求的上海POI（仅限{', '.join(CONFIG['ALLOWED_TYPES'])}类型）。
3. 严格按照以下JSON格式返回结果，**不要包含任何额外内容**（如解释、备注等）：
{{
  "constraints": {{
    "time": "",  # 时间限制，用户未提及默认为"3h以内"
    "distance": "",  # 整条路线长度，用户未提及默认为"8km以内"（仅步行）
    "location": "",  # 中心区域，用户未提及可不填（需为上海的地点，如"陆家嘴"）
    "budget": "",  # 预算，用户未提及可不填（支持"人均XX元"或"总XX元"）
    "type": ["", ""]  # POI类型，从{', '.join(CONFIG['ALLOWED_TYPES'])}中选择，至少填1个
  }},
  "pois": [
    {{
      "name": "",  # POI名称（需为上海真实存在的地点，如"上海迪士尼乐园"）
      "longitude":"",
      "latitude":"",
      "type": "",  # POI类型（可填多个，用逗号分隔，如"风景名胜,亲子游乐"）
      "reason": "1....；2....；3...."  # 推荐理由，至少3条，每条对应约束或用户画像
    }}
  ]
}}
额外要求：
- POI数量控制在3-5个（必须在上海），路线总距离2km-8km（仅步行）。
- 推荐理由需结合用户画像（如"爱好亲子活动"则理由需体现"亲子友好"）。
- 若用户未提及某约束项，按注释填写默认值（如time未提及则填"3h以内"）。"""

    # 构造User Prompt（合并用户画像和输入）
    user_prompt = f"用户画像：{user_profile}\n用户需求：{user_input}"

    # LLM调用（带重试机制）
    for attempt in range(CONFIG["LLM_MAX_RETRIES"]):
        try:
            completion = client.chat.completions.create(
                model=CONFIG["LLM_MODEL"],
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.6,  # 控制随机性（0.6兼顾多样性和准确性）
                top_p=0.7,
                max_tokens=1500,  # 增加token上限（确保能输出3-5个POI）
                response_format={"type": "json_object"},  # 强制LLM返回JSON
                timeout=120
            )

            # 提取并解析LLM返回的JSON
            llm_response = completion.choices[0].message.content
            logger.info(f"LLM调用成功（第{attempt+1}次尝试），原始返回：{llm_response[:500]}...")
            json_output = extract_json_from_response(llm_response)

            # 校验output格式（确保包含constraints和pois）
            if not all(key in json_output for key in ["constraints", "pois"]):
                raise ValueError("LLM返回的output缺少'constraints'或'pois'字段")
            if len(json_output["pois"]) < 3 or len(json_output["pois"]) > 5:
                raise ValueError(f"POI数量不符合要求（需3-5个），实际返回{len(json_output['pois'])}个")
            
            return json_output  # 格式正确，返回output

        except Timeout:
            logger.warning(f"LLM调用超时（第{attempt+1}次尝试），将在{CONFIG['LLM_RETRY_DELAYS'][attempt]}秒后重试")
            if attempt < CONFIG["LLM_MAX_RETRIES"] - 1:
                time.sleep(CONFIG["LLM_RETRY_DELAYS"][attempt])
            else:
                raise Exception(f"LLM调用超时（已重试{CONFIG['LLM_MAX_RETRIES']}次）")
        except Exception as e:
            logger.error(f"LLM调用失败（第{attempt+1}次尝试）：{str(e)}", exc_info=True)
            if attempt == CONFIG["LLM_MAX_RETRIES"] - 1:
                raise Exception(f"LLM调用失败（已重试{CONFIG['LLM_MAX_RETRIES']}次）：{str(e)}")

# ---------------------- 新增：数据集生成主函数 ----------------------
def generate_poi_dataset():
    """
    生成完整数据集：
    1. 读取Excel中的user_profile和input
    2. 逐个调用LLM生成output
    3. 组装为{"instruction": "...", "user_profile": "...", "input": "...", "output": "..."}格式
    4. 保存为JSON文件
    """
    # 步骤1：读取用户数据（Excel）
    user_data_list = read_user_excel(CONFIG["USER_DATA_PATH"])
    if not user_data_list:
        logger.error("无有效用户数据，无法生成数据集")
        return

    # 步骤2：逐个处理用户数据，生成完整样本
    dataset = []
    total = len(user_data_list)
    for idx, user_data in enumerate(user_data_list, 1):
        user_profile = user_data["user_profile"]
        user_input = user_data["input"]
        logger.info(f"正在处理第{idx}/{total}条数据：user_profile={user_profile[:50]}...")

        try:
            # 调用LLM生成output
            output = call_llm_for_dataset(user_profile, user_input)

            # 组装完整样本（严格匹配要求格式）
            sample = {
                "instruction": "请结合用户画像，从用户输入中提取结构化约束条件，并推荐符合条件的POI",
                "user_profile": user_profile,
                "input": user_input,
                "output": output
            }
            dataset.append(sample)
            logger.info(f"第{idx}/{total}条数据处理完成，已生成有效样本")

            # 每处理10条数据，临时保存一次（防止程序中断丢失数据）
            if idx % 10 == 0:
                with open(CONFIG["OUTPUT_DATASET_PATH"], "w", encoding="utf-8") as f:
                    json.dump(dataset, f, ensure_ascii=False, indent=2)
                logger.info(f"临时保存：已处理{idx}条数据，数据集已保存至{CONFIG['OUTPUT_DATASET_PATH']}")

        except Exception as e:
            logger.error(f"第{idx}/{total}条数据处理失败：{str(e)}", exc_info=True)
            # 失败的数据可记录到错误日志，后续手动处理
            with open("dataset_error.log", "a", encoding="utf-8") as f:
                f.write(f"时间：{time.strftime('%Y-%m-%d %H:%M:%S')}，失败数据：{json.dumps(user_data, ensure_ascii=False)}，错误：{str(e)}\n")
            continue

    # 步骤3：保存完整数据集
    with open(CONFIG["OUTPUT_DATASET_PATH"], "w", encoding="utf-8") as f:
        json.dump(dataset, f, ensure_ascii=False, indent=2)
    logger.info(f"数据集生成完成！共处理{total}条数据，成功生成{len(dataset)}个有效样本，保存路径：{CONFIG['OUTPUT_DATASET_PATH']}")

    # 输出统计信息
    logger.info(f"数据集统计：")
    logger.info(f"- 总用户数据：{total}条")
    logger.info(f"- 成功生成样本：{len(dataset)}条")
    logger.info(f"- 失败数据：{total - len(dataset)}条（详见dataset_error.log）")
    return dataset


# ---------------------- 新增：数据集生成入口（直接运行脚本即可触发） ----------------------
if __name__ == "__main__":
    # 选择：1. 运行Flask服务；2. 生成数据集（二选一，默认生成数据集）
    mode = "generate_dataset"  # 可选："generate_dataset"（生成数据集）或 "run_flask"（运行接口）

    if mode == "generate_dataset":
        logger.info("=== 开始生成POI推荐数据集 ===")
        try:
            generate_poi_dataset()
            logger.info("=== 数据集生成流程结束 ===")
        except Exception as e:
            logger.error(f"数据集生成失败：{str(e)}", exc_info=True)
    elif mode == "run_flask":
        logger.info("=== 启动Flask路线规划服务 ===")
        app.run(host="0.0.0.0", port=5000, debug=True)
