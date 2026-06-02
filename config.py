"""配置管理模块"""
import os
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()


class Config:
    """应用配置类"""

    # API Keys
    ZHIPUAI_API_KEY = os.getenv("ZHIPUAI_API_KEY", "")
    TIANDITU_API_KEY = os.getenv("TIANDITU_API_KEY", "")
    SENIVERSE_API_KEY = os.getenv("SENIVERSE_API_KEY", "")

    # 默认配置
    DEFAULT_CITY = os.getenv("DEFAULT_CITY", "上海")
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

    # 支持的城市（中心坐标用于地图默认视野）
    SUPPORTED_CITIES = {
        "上海": {"center": [31.2304, 121.4737], "weather": "上海"},
        "北京": {"center": [39.9042, 116.4074], "weather": "北京"},
        "广州": {"center": [23.1291, 113.2644], "weather": "广州"},
        "深圳": {"center": [22.5431, 114.0579], "weather": "深圳"},
        "杭州": {"center": [30.2741, 120.1551], "weather": "杭州"},
        "成都": {"center": [30.5728, 104.0668], "weather": "成都"},
        "南京": {"center": [32.0603, 118.7969], "weather": "南京"},
        "武汉": {"center": [30.5928, 114.3055], "weather": "武汉"},
    }

    @classmethod
    def get_city_center(cls, city: str):
        info = cls.SUPPORTED_CITIES.get(city)
        if info:
            return info["center"]
        return cls.SUPPORTED_CITIES[cls.DEFAULT_CITY]["center"]

    @classmethod
    def normalize_city(cls, city: str) -> str:
        if city in cls.SUPPORTED_CITIES:
            return city
        for name in cls.SUPPORTED_CITIES:
            if name in (city or ""):
                return name
        return cls.DEFAULT_CITY

    # 模型配置
    LLM_MODEL = "glm-4"  # 智谱 AI 模型
    LLM_TEMPERATURE = 0.85

    # API 端点
    SENIVERSE_BASE_URL = "https://api.seniverse.com/v3"

    @classmethod
    def validate(cls):
        """验证必需的配置项"""
        required = {
            "ZHIPUAI_API_KEY": cls.ZHIPUAI_API_KEY,
            "TIANDITU_API_KEY": cls.TIANDITU_API_KEY,
            "SENIVERSE_API_KEY": cls.SENIVERSE_API_KEY,
        }

        missing = [key for key, value in required.items() if not value]

        if missing:
            raise ValueError(
                f"缺少必需的配置项: {', '.join(missing)}\n"
                f"请在 .env 文件中设置这些环境变量"
            )

        return True


# 导出配置实例
config = Config()
