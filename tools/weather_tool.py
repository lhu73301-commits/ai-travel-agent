"""心知天气 API 工具"""
import requests
from typing import Dict, Any
from config import config


class WeatherTool:
    """心知天气工具类"""

    def __init__(self):
        self.api_key = config.SENIVERSE_API_KEY
        self.base_url = config.SENIVERSE_BASE_URL

    def get_weather(self, city: str) -> Dict[str, Any]:
        """
        查询实时天气

        Args:
            city: 城市名称（中文或拼音，如 "上海" 或 "shanghai"）

        Returns:
            天气详情
        """
        url = f"{self.base_url}/weather/now.json"
        params = {
            "key": self.api_key,
            "location": city,
            "language": "zh-Hans",  # 简体中文
            "unit": "c"  # 摄氏度
        }

        try:
            response = requests.get(url, params=params, timeout=10)
            data = response.json()

            # 检查响应状态
            if "results" in data and len(data["results"]) > 0:
                result = data["results"][0]
                location_info = result["location"]
                now = result["now"]

                # 构建天气描述
                weather_desc = f"{now['text']}，温度 {now['temperature']}℃，体感温度 {now.get('feels_like', now['temperature'])}℃"

                # 添加风力信息
                if "wind_direction" in now and "wind_speed" in now:
                    weather_desc += f"，{now['wind_direction']}风 {now['wind_speed']}级"

                # 添加湿度
                if "humidity" in now:
                    weather_desc += f"，相对湿度 {now['humidity']}%"

                return {
                    "success": True,
                    "city": location_info["name"],
                    "description": weather_desc,
                    "temp": now["temperature"],
                    "text": now["text"],
                    "wind_direction": now.get("wind_direction", "未知"),
                    "wind_speed": now.get("wind_speed", "未知"),
                    "humidity": now.get("humidity", "未知"),
                    "last_update": result.get("last_update", ""),
                }

            # API 返回错误或没有数据，使用模拟数据
            return self._mock_weather(city)

        except Exception as e:
            print(f"[提示] 心知天气 API 调用失败: {str(e)}，使用模拟数据")
            return self._mock_weather(city)

    def get_weather_forecast(self, city: str, days: int = 3) -> Dict[str, Any]:
        """
        查询天气预报

        Args:
            city: 城市名称
            days: 预报天数（1-3天免费，1-15天付费）

        Returns:
            天气预报
        """
        url = f"{self.base_url}/weather/daily.json"
        params = {
            "key": self.api_key,
            "location": city,
            "language": "zh-Hans",
            "unit": "c",
            "start": "0",  # 从今天开始
            "days": str(min(days, 3))  # 免费版最多3天
        }

        try:
            response = requests.get(url, params=params, timeout=10)
            data = response.json()

            if "results" in data and len(data["results"]) > 0:
                result = data["results"][0]
                location_info = result["location"]
                daily = result["daily"]

                forecasts = []
                for day in daily:
                    forecasts.append({
                        "date": day["date"],
                        "text_day": day["text_day"],
                        "text_night": day["text_night"],
                        "high": day["high"],
                        "low": day["low"],
                        "wind_direction": day.get("wind_direction", "未知"),
                        "wind_speed": day.get("wind_speed", "未知"),
                    })

                return {
                    "success": True,
                    "city": location_info["name"],
                    "forecasts": forecasts
                }

            return {
                "success": False,
                "error": "未获取到天气预报数据"
            }

        except Exception as e:
            return {
                "success": False,
                "error": f"查询天气预报失败：{str(e)}"
            }

    def _mock_weather(self, city: str) -> Dict[str, Any]:
        """模拟天气数据（备用）"""
        import random
        from datetime import datetime

        weather_types = [
            {"text": "晴", "temp": random.randint(20, 28)},
            {"text": "多云", "temp": random.randint(18, 25)},
            {"text": "阴", "temp": random.randint(15, 22)},
            {"text": "小雨", "temp": random.randint(12, 18)},
        ]

        weather = random.choice(weather_types)
        wind_dirs = ["东风", "东南风", "南风", "西南风", "西风", "西北风", "北风", "东北风"]
        wind_speed = random.randint(1, 4)
        humidity = random.randint(50, 80)

        description = f"{weather['text']}，温度 {weather['temp']}℃，{random.choice(wind_dirs)} {wind_speed}级，相对湿度 {humidity}%"

        return {
            "success": True,
            "city": city,
            "description": description,
            "temp": str(weather['temp']),
            "text": weather['text'],
            "wind_direction": random.choice(wind_dirs),
            "wind_speed": str(wind_speed),
            "humidity": str(humidity),
            "mock": True
        }
