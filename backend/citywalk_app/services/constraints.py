import re

from citywalk_app.config import CONFIG, logger


def parse_constraints(user_input, user_profile):
    # 内部使用的完整约束
    full_constraints = {
        "distance_desc": "5km（推荐基准，实际路线需在2km-10km之间）",
        "distance_min": CONFIG["ROUTE_MIN_DISTANCE"],
        "distance_max": CONFIG["ROUTE_MAX_DISTANCE"],
        "distance_base": CONFIG["DEFAULT_DISTANCE_BASE"],
        "time": "3h以内",
        "time_limit_min": CONFIG["DEFAULT_TIME_LIMIT"],
        "location": "",
        "budget": "",
        "type": []
    }

    # 解析距离约束
    dist_match = re.search(r'(\d+)(km|米)', user_input)
    if dist_match:
        dist_val = int(dist_match.group(1))
        dist_unit = dist_match.group(2)
        if dist_unit == "km":
            user_dist_m = dist_val * 1000
            full_constraints["distance_desc"] = f"{dist_val}km（实际路线需在2km-10km之间）"
        else:
            user_dist_m = dist_val
            full_constraints["distance_desc"] = f"{dist_val}米（实际路线需在2000米-10000米之间）"
        
        # 强制落在区间内
        if user_dist_m < CONFIG["ROUTE_MIN_DISTANCE"]:
            full_constraints["distance_base"] = CONFIG["ROUTE_MIN_DISTANCE"]
        elif user_dist_m > CONFIG["ROUTE_MAX_DISTANCE"]:
            full_constraints["distance_base"] = CONFIG["ROUTE_MAX_DISTANCE"]
        else:
            full_constraints["distance_base"] = user_dist_m

    # 解析时间约束
    time_match = re.search(r'(\d+)(h|小时|分钟)', user_input)
    if time_match:
        time_val = int(time_match.group(1))
        time_unit = time_match.group(2)
        if time_unit in ["h", "小时"]:
            full_constraints["time_limit_min"] = min(time_val * 60, 360)  # 最大6小时
            full_constraints["time"] = f"{time_val}h以内"
        else:
            full_constraints["time_limit_min"] = min(time_val, 360)
            full_constraints["time"] = f"{time_val}分钟以内"

    # 解析POI类型
    for poi_type in CONFIG["ALLOWED_TYPES"]:
        if poi_type in user_input or poi_type in user_profile:
            if poi_type not in full_constraints["type"]:
                full_constraints["type"].append(poi_type)
    if not full_constraints["type"]:
        full_constraints["type"] = ["自然休闲型"]  # 默认类型

    # 生成对外展示的精简约束（仅保留需要的字段）
    display_constraints = {
        "time": full_constraints["time"],
        "distance": full_constraints["distance_desc"],
        "location": full_constraints["location"],
        "budget": full_constraints["budget"],
        "type": full_constraints["type"]
    }

    logger.info(f"解析后约束: {display_constraints}")
    return full_constraints, display_constraints
