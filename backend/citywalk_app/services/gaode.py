import re
import time

import requests
from rapidfuzz import fuzz

from citywalk_app.config import CONFIG, logger
from citywalk_app.geo import haversine


def poi_match(query):
    logger.info(f"高德API搜索: {query}")
    try:
        resp = requests.get(
            "https://restapi.amap.com/v5/place/text",
            params={
                "key": CONFIG["GAODE_API_KEY"],
                "keywords": query,
                "region": "上海",
                "city_limit": "true",
                "show_fields": "name,address,location"
            },
            timeout=8
        )
        if resp.status_code == 200 and resp.json().get('status') == '1':
            pois = resp.json().get('pois', [])
            if pois:
                best_gaode = max(pois, key=lambda p: fuzz.ratio(query, p.get('name','')))
                lon, lat = map(float, best_gaode['location'].split(','))
                if 120.8 <= lon <= 122.2 and 30.7 <= lat <= 31.8:
                    logger.info(f"匹配成功: {query} -> {best_gaode['name']}")
                    return {
                        'name': best_gaode['name'],
                        'location': [lon, lat],
                        'address': best_gaode.get('address', '')
                    }
    except Exception as e:
        logger.error(f"高德API失败: {str(e)}")
    return None

def get_gaode_route(points):
    DIR_DELTA = {
        '东': (0.00015, 0), '西': (-0.00015, 0),
        '南': (0, -0.00013), '北': (0, 0.00013),
        '右': (0.0001, 0), '左': (-0.0001, 0)
    }
    correction_factor = 1.2  # 步行时间修正系数
    distances = []
    durations = []
    segments = []
    full_path = []
    try:
        for i in range(len(points) - 1):
            origin = f"{points[i][0]},{points[i][1]}"
            destination = f"{points[i + 1][0]},{points[i + 1][1]}"
            retries = 0
            success = False
            while not success and retries < 3:
                try:
                    resp = requests.get(
                        "https://restapi.amap.com/v3/direction/walking",
                        params={
                            "key": CONFIG["GAODE_API_KEY"],
                            "origin": origin,
                            "destination": destination,
                            "extensions": "all"
                        },
                        timeout=8
                    )
                    data = resp.json()
                    if data.get('status') == '1' and data.get('route'):
                        path = data['route']['paths'][0]
                        distances.append(float(path['distance']))
                        durations.append(float(path['duration']) / 60 * correction_factor)  
                        
                        # 解析路径点（压缩冗余）
                        segment_points = []
                        for step in path.get('steps', []):
                            if polyline := step.get('polyline', ''):
                                for pair in polyline.split(';'):
                                    try:
                                        lon, lat = map(float, pair.split(','))
                                        segment_points.append((lon, lat))
                                        full_path.append((lon, lat))
                                    except:
                                        logger.warning(f"无效坐标: {pair}")
                            else:
                                start = list(map(float, step.get('start_location', '').split(','))) if step.get('start_location') else None
                                end = list(map(float, step.get('end_location', '').split(','))) if step.get('end_location') else start
                                if start and end:
                                    segment_points.extend([(start[0], start[1]), (end[0], end[1])])
                                    full_path.extend([(start[0], start[1]), (end[0], end[1])])
                                    if (instruction := step.get('instruction')) and (match := re.search(r'向([东南西北右左])', instruction)):
                                        dx, dy = DIR_DELTA.get(match.group(1), (0, 0))
                                        segment_points.append((end[0] + dx, end[1] + dy))
                                        full_path.append((end[0] + dx, end[1] + dy))
                        
                        # 压缩路径点
                        compressed_segment = []
                        last_point = None
                        for point in segment_points:
                            if last_point is None or haversine(last_point[0], last_point[1], point[0], point[1]) >= 0.01:
                                compressed_segment.append(point)
                                last_point = point
                        segments.append({
                            "points": compressed_segment,
                            "distance": float(path['distance']),
                            "duration": float(path['duration']) / 60 * correction_factor
                        })
                        success = True
                except Exception as e:
                    logger.warning(f"高德API重试: {str(e)}, 第{retries + 1}次")
                    retries += 1
                    time.sleep(0.5 * retries)
        return {
            "path": {"segments": segments, "full": full_path},
            "distance": round(sum(distances), 2),  # 实际步行距离（米）
            "duration": round(sum(durations), 2)   # 实际步行时间（分钟）
        }
    except Exception as e:
        logger.error(f"路线规划失败: {str(e)}")
        return {"path": {"segments": [], "full": []}, "distance": 0, "duration": 0}
