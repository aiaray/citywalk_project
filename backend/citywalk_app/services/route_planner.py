import re

from citywalk_app.config import CONFIG, logger
from citywalk_app.geo import calculate_route_linear_distance, haversine, tsp_optimize
from citywalk_app.services.gaode import get_gaode_route, poi_match


def is_route_in_range(pois, full_constraints):
    poi_count = len(pois)
    # 验证POI数量
    if not (CONFIG["POI_COUNT_RANGE"][0] <= poi_count <= CONFIG["POI_COUNT_RANGE"][1]):
        msg = f"POI数量不合理: {poi_count}个（需{CONFIG['POI_COUNT_RANGE'][0]}-{CONFIG['POI_COUNT_RANGE'][1]}个）"
        return False, msg
    
    # 验证直线距离
    linear_dist = calculate_route_linear_distance(pois)
    if linear_dist < full_constraints["distance_min"] * 0.8:
        msg = f"直线距离过短: {linear_dist:.0f}米（需≥{full_constraints['distance_min']*0.8:.0f}米）"
        return False, msg
    if linear_dist > full_constraints["distance_max"] * 1.1:
        msg = f"直线距离过长: {linear_dist:.0f}米（需≤{full_constraints['distance_max']*1.1:.0f}米）"
        return False, msg
    
    return True, f"初步验证通过（POI{poi_count}个，直线距离{linear_dist:.0f}米）"

def adjust_route_to_range(pois, full_constraints):
    # 优化POI顺序
    points = [(p['longitude'], p['latitude']) for p in pois]
    optimized_indices = tsp_optimize(points)
    adjusted_pois = [pois[i] for i in optimized_indices]
    
    # 获取实际步行距离
    route_info = get_gaode_route([(p['longitude'], p['latitude']) for p in adjusted_pois])
    actual_dist = route_info["distance"]
    
    # 增强短距离修复逻辑
    retry_count = 0
    max_retries = 3
    while retry_count < max_retries and actual_dist < full_constraints["distance_min"]:
        logger.info(f"步行距离{actual_dist:.0f}米<3km，尝试补充POI延长路线")
        # 计算现有POI的地理中心
        avg_lon = sum(p['longitude'] for p in adjusted_pois) / len(adjusted_pois)
        avg_lat = sum(p['latitude'] for p in adjusted_pois) / len(adjusted_pois)
        # 搜索中心周边2km内的同类型POI
        main_type = adjusted_pois[0]['type'].split(',')[0] if adjusted_pois else "自然休闲型"
        new_poi = poi_match(f"{main_type} 上海 {avg_lon:.4f},{avg_lat:.4f} 2km内")
        
        if new_poi and new_poi["name"] not in [p["name"] for p in adjusted_pois]:
            # 转换新POI格式为我们需要的字段
            formatted_poi = {
                "name": new_poi["name"],
                "longitude": new_poi["location"][0],
                "latitude": new_poi["location"][1],
                "type": main_type,
                "reason": f"1. 补充同类型{main_type}POI；2. 延长路线距离至合理区间",
                "time": CONFIG["DEFAULT_STAY_TIME"]
            }
            adjusted_pois.append(formatted_poi)
            # 重新优化顺序并计算距离
            points = [(p['longitude'], p['latitude']) for p in adjusted_pois]
            optimized_indices = tsp_optimize(points)
            adjusted_pois = [adjusted_pois[i] for i in optimized_indices]
            route_info = get_gaode_route([(p['longitude'], p['latitude']) for p in adjusted_pois])
            actual_dist = route_info["distance"]
        
        retry_count += 1
    
    # 处理过长距离
    while retry_count < max_retries and actual_dist > full_constraints["distance_max"]:
        logger.info(f"步行距离{actual_dist:.0f}米>10km，尝试减少POI缩短路线")
        if len(adjusted_pois) > CONFIG["POI_COUNT_RANGE"][0]:
            # 移除离起点最远的POI
            farthest_idx = max(range(len(adjusted_pois)), key=lambda i: haversine(
                adjusted_pois[0]['longitude'], adjusted_pois[0]['latitude'],
                adjusted_pois[i]['longitude'], adjusted_pois[i]['latitude']
            ))
            adjusted_pois.pop(farthest_idx)
            # 重新计算
            points = [(p['longitude'], p['latitude']) for p in adjusted_pois]
            optimized_indices = tsp_optimize(points)
            adjusted_pois = [adjusted_pois[i] for i in optimized_indices]
            route_info = get_gaode_route([(p['longitude'], p['latitude']) for p in adjusted_pois])
            actual_dist = route_info["distance"]
        retry_count += 1
    
    # 验证时间约束
    total_stay_min = 0
    for poi in adjusted_pois:
        stay_time = poi.get("time", CONFIG["DEFAULT_STAY_TIME"])
        stay_match = re.search(r'(\d+)', stay_time)
        stay_val = int(stay_match.group(1)) if stay_match else 25
        if "小时" in stay_time or "h" in stay_time:
            stay_val *= 60
        total_stay_min += stay_val
    
    total_time_min = route_info["duration"] + total_stay_min
    if total_time_min > full_constraints["time_limit_min"]:
        # 按比例压缩停留时间（最小15分钟）
        excess_time = total_time_min - full_constraints["time_limit_min"]
        compression_ratio = 1 - (excess_time / total_stay_min)
        compression_ratio = max(compression_ratio, 0.6) 
        
        for poi in adjusted_pois:
            stay_time = poi.get("time", CONFIG["DEFAULT_STAY_TIME"])
            stay_match = re.search(r'(\d+)', stay_time)
            stay_val = int(stay_match.group(1)) if stay_match else 25
            is_hour = "小时" in stay_time or "h" in stay_time
            if is_hour:
                stay_val *= 60
            
            new_stay_val = max(round(stay_val * compression_ratio), 15)
            if new_stay_val >= 60:
                poi["time"] = f"{new_stay_val // 60}小时{new_stay_val % 60}分钟"
            else:
                poi["time"] = f"{new_stay_val}分钟"
        
        # 重新计算总时间
        total_stay_min = sum(
            int(re.search(r'(\d+)', p["time"]).group(1)) * (60 if "小时" in p["time"] or "h" in p["time"] else 1)
            for p in adjusted_pois
        )
        total_time_min = route_info["duration"] + total_stay_min

    # 最终结果封装
    route_info["total_stay_min"] = total_stay_min
    route_info["total_time_min"] = total_time_min
    route_info["actual_distance_range"] = f"{actual_dist:.0f}米（符合3000-10000米区间）" if (full_constraints["distance_min"] <= actual_dist <= full_constraints["distance_max"]) else f"{actual_dist:.0f}米（已尽力调整）"
    return adjusted_pois, route_info
