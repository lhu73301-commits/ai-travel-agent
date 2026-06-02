"""辅助解析工具"""
from datetime import datetime, timedelta
from typing import Optional
import re


class TimeParser:
    """时间解析器"""

    @staticmethod
    def parse_time_expression(time_str: str) -> Optional[datetime]:
        """
        解析自然语言时间表达式

        Args:
            time_str: 时间表达式，如"明天早上8点"、"周六下午3点"

        Returns:
            解析后的 datetime 对象，失败返回 None
        """
        now = datetime.now()
        time_str = time_str.lower().strip()

        # 今天
        if "今天" in time_str or "今日" in time_str:
            base_date = now
        # 明天
        elif "明天" in time_str or "明日" in time_str:
            base_date = now + timedelta(days=1)
        # 后天
        elif "后天" in time_str:
            base_date = now + timedelta(days=2)
        # 周几
        elif "周" in time_str or "星期" in time_str:
            weekday_map = {
                "一": 0, "二": 1, "三": 2, "四": 3,
                "五": 4, "六": 5, "日": 6, "天": 6
            }
            for key, value in weekday_map.items():
                if key in time_str:
                    target_weekday = value
                    current_weekday = now.weekday()
                    days_ahead = (target_weekday - current_weekday) % 7
                    if days_ahead == 0:
                        days_ahead = 7  # 下周同一天
                    base_date = now + timedelta(days=days_ahead)
                    break
            else:
                return None
        else:
            base_date = now

        # 解析具体时间
        hour = None
        minute = 0

        # 早上/上午
        if "早上" in time_str or "早晨" in time_str:
            hour = 8
        elif "上午" in time_str:
            hour = 10
        # 中午
        elif "中午" in time_str:
            hour = 12
        # 下午
        elif "下午" in time_str:
            hour = 15
        # 晚上
        elif "晚上" in time_str or "晚间" in time_str:
            hour = 19

        # 提取具体时间点（如"3点"、"8:30"）
        time_pattern = r"(\d{1,2})[点:：](\d{1,2})?分?"
        match = re.search(time_pattern, time_str)
        if match:
            hour = int(match.group(1))
            if match.group(2):
                minute = int(match.group(2))

            # 如果有"下午"且小时数<=12，加12
            if ("下午" in time_str or "晚上" in time_str) and hour <= 12:
                hour += 12

        if hour is not None:
            return base_date.replace(hour=hour, minute=minute, second=0, microsecond=0)

        return None

    @staticmethod
    def format_datetime(dt: datetime) -> str:
        """
        格式化时间为友好的字符串

        Args:
            dt: datetime 对象

        Returns:
            格式化后的字符串
        """
        now = datetime.now()
        diff = (dt.date() - now.date()).days

        if diff == 0:
            day_str = "今天"
        elif diff == 1:
            day_str = "明天"
        elif diff == 2:
            day_str = "后天"
        else:
            weekday_map = {0: "周一", 1: "周二", 2: "周三", 3: "周四", 4: "周五", 5: "周六", 6: "周日"}
            day_str = weekday_map[dt.weekday()]

        time_str = dt.strftime("%H:%M")
        return f"{day_str} {time_str}"


class LocationParser:
    """地点解析器"""

    @staticmethod
    def is_valid_location(location: str) -> bool:
        """
        检查是否是有效的地点名称

        Args:
            location: 地点名称

        Returns:
            是否有效
        """
        if not location or len(location.strip()) < 2:
            return False

        # 过滤无效字符
        invalid_chars = ["?", "？", "！", "!"]
        for char in invalid_chars:
            if char in location:
                return False

        return True

    @staticmethod
    def extract_city(location: str) -> Optional[str]:
        """
        从地点名称中提取城市

        Args:
            location: 地点名称

        Returns:
            城市名称
        """
        city_patterns = [
            r"(北京|上海|天津|重庆)",
            r"([一-龥]{2,4}市)",
        ]

        for pattern in city_patterns:
            match = re.search(pattern, location)
            if match:
                return match.group(1)

        return None
