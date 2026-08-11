from citywalk_app.config import logger


def pretty_log_route(endpoint, pois, dist, duration,user_input):
    logger.info("\n" + "="*60)
    logger.info(f"CityWalk路径规划 | 接口: {endpoint}")
    logger.info("-"*60)
    logger.info(f"用户输入: {user_input}")
    logger.info(f"路线距离: {dist/1000:.2f} km")
    logger.info(f"⏱预计总时长: {int(duration)} 分钟")
    logger.info(f"POI数量: {len(pois)}")
    logger.info(" ")

    logger.info("POI详情：")
    for i,p in enumerate(pois,1):
        logger.info(f"{i}) {p['name']} ({p['longitude']}, {p['latitude']})")
        logger.info(f"   类型: {p['type']}")
        logger.info(f"   理由: {p['reason']}")
        logger.info(f"   停留: {p['time']}")
    logger.info(" ")

    seq = " → ".join([p["name"] for p in pois])
    logger.info(f"路线顺序:\n{seq}")
    logger.info("="*60 + "\n")


def pretty_log_profile(result):
    logger.info("\n" + "="*60)
    logger.info("用户画像计算完成")
    logger.info("-"*60)
    primary = result["tags"]["primary"]
    logger.info(f"主类型: {primary}")
