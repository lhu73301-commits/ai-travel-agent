"""会话上下文记忆 — 跨轮次记住用户出行意图"""
from typing import Any, Dict, List, Optional

from config import config


class SessionContext:
    """记录当前对话中的出行上下文，供推理引擎参考"""

    def __init__(self):
        self.origin: Optional[str] = None
        self.destination: Optional[str] = None
        self.city: str = config.DEFAULT_CITY
        self.departure_time: Optional[str] = None
        self.preference: Optional[str] = None
        self.last_topic: Optional[str] = None

    def clear(self):
        self.origin = None
        self.destination = None
        self.city = config.DEFAULT_CITY
        self.departure_time = None
        self.preference = None
        self.last_topic = None

    def set_city(self, city: str) -> str:
        self.city = config.normalize_city(city)
        return self.city

    def update_from_tool(self, action: str, params: Dict[str, Any]):
        action = (action or "").lower()
        if action == "set_city":
            if params.get("city"):
                self.set_city(params["city"])
        elif action == "geocode":
            addr = params.get("address")
            if addr and not self.origin:
                self.origin = addr
            elif addr and self.origin and addr != self.origin:
                self.destination = addr
        elif action in ("get_routes", "compare_routes", "save_favorite", "load_favorite"):
            if params.get("origin"):
                self.origin = params["origin"]
            if params.get("destination"):
                self.destination = params["destination"]
            if params.get("city"):
                self.set_city(params["city"])
            if action == "compare_routes" and params.get("priority"):
                self.preference = params["priority"]
        elif action in ("get_weather", "get_forecast"):
            if params.get("city"):
                self.set_city(params["city"])
        elif action == "get_time_context":
            if params.get("time_expression"):
                self.departure_time = params["time_expression"]

    def update_from_user_input(self, text: str):
        """从用户输入中提取偏好、城市、起终点"""
        from utils.landmarks import detect_city_from_text, extract_route_places

        detected_city = detect_city_from_text(text)
        if detected_city:
            self.set_city(detected_city)

        route = extract_route_places(text)
        if route.get("origin"):
            self.origin = route["origin"]
        if route.get("destination"):
            self.destination = route["destination"]

        pref_map = {
            "最快": "fast", "赶时间": "fast", "急速": "fast",
            "省钱": "cheap", "便宜": "cheap", "少花钱": "cheap",
            "舒适": "comfort", "轻松": "comfort", "不想挤": "comfort",
        }
        for keyword, pref in pref_map.items():
            if keyword in text:
                self.preference = pref
                break

        time_keywords = ["今天", "明天", "后天", "早上", "下午", "晚上", "点", "周"]
        for kw in time_keywords:
            if kw in text:
                self.departure_time = text
                break

        if any(k in text for k in ("收藏", "常用路线", "保存路线")):
            self.last_topic = "favorites"
        elif any(k in text for k in ("切换", "改成", "换到")) and any(
            c in text for c in config.SUPPORTED_CITIES
        ):
            self.last_topic = "city_switch"

    def to_prompt(self) -> str:
        parts = [f"当前城市：{self.city}"]
        if self.origin:
            parts.append(f"已知起点：{self.origin}")
        if self.destination:
            parts.append(f"已知终点：{self.destination}")
        if self.departure_time:
            parts.append(f"出发时间：{self.departure_time}")
        if self.preference:
            pref_label = {"fast": "求快", "cheap": "省钱", "comfort": "舒适", "balanced": "综合"}.get(
                self.preference, self.preference
            )
            parts.append(f"用户偏好：{pref_label}")

        return "【对话上下文】\n" + "\n".join(parts) + "\n（用户可能在追问或补充，请结合上下文理解）"

    def update_from_steps(self, steps: List[Dict[str, Any]]):
        for step in steps:
            self.update_from_tool(step.get("action", ""), step.get("params") or {})
