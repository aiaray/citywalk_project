import logging
import os
from pathlib import Path

from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env")

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

CONFIG = {
    "LLM_API_URL": os.getenv("LLM_API_URL", "https://integrate.api.nvidia.com/v1"),
    "LLM_API_KEY": os.getenv("NVIDIA_API_KEY", ""), 
    "LLM_MODEL": "deepseek-ai/deepseek-r1-distill-llama-8b",
    "GAODE_API_KEY": os.getenv("GAODE_API_KEY", ""), 
    "ALLOWED_TYPES": ["自然休闲型", "历史文化型", "美食体验型", "艺术潮流型", "社交娱乐型"],
    "LLM_MAX_RETRIES": 5,
    "LLM_RETRY_DELAYS": [2, 4, 8, 16, 32],
    "ROUTE_MIN_DISTANCE": 2000,
    "ROUTE_MAX_DISTANCE": 10000,
    "DEFAULT_DISTANCE_BASE": 5000,
    "DEFAULT_TIME_LIMIT": 240,
    "DEFAULT_STAY_TIME": "25分钟",
    "WALKING_SPEED": 80,
    "OPTIMAL_ROUTE_MAX_RETRIES": 3,
    "POI_COUNT_RANGE": [3, 6]
}

cluster_names = ["自然休闲型","历史文化型","艺术潮流型","美食体验型","社交娱乐型"]
sub_options_dict = {
    "nature": ["公园漫步","湖边休闲","城市绿道"],
    "history": ["历史建筑","博物馆","古街区"],
    "art": ["艺术展览","潮流街区","创意市集"],
    "food": ["美食街","餐饮探索","特色小吃"],
    "social": ["聚会","朋友小聚","热门景点拍照"]
}
