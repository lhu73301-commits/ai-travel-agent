"""常用路线收藏"""
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional


class FavoriteRoutes:
    """管理用户收藏的常用路线"""

    MAX_ITEMS = 20

    def __init__(self):
        self.items: List[Dict[str, Any]] = []

    def add(
        self,
        origin: str,
        destination: str,
        city: str,
        name: Optional[str] = None,
    ) -> Dict[str, Any]:
        origin = origin.strip()
        destination = destination.strip()
        if not origin or not destination:
            raise ValueError("起点和终点不能为空")

        for item in self.items:
            if (
                item["origin"] == origin
                and item["destination"] == destination
                and item["city"] == city
            ):
                return item

        route = {
            "id": str(uuid.uuid4())[:8],
            "name": name or f"{origin} → {destination}",
            "origin": origin,
            "destination": destination,
            "city": city,
            "created_at": datetime.now().isoformat(),
        }
        self.items.insert(0, route)
        if len(self.items) > self.MAX_ITEMS:
            self.items = self.items[: self.MAX_ITEMS]
        return route

    def list_all(self) -> List[Dict[str, Any]]:
        return list(self.items)

    def get(self, route_id: str) -> Optional[Dict[str, Any]]:
        for item in self.items:
            if item["id"] == route_id:
                return item
        return None

    def remove(self, route_id: str) -> bool:
        before = len(self.items)
        self.items = [i for i in self.items if i["id"] != route_id]
        return len(self.items) < before

    def to_text(self) -> str:
        if not self.items:
            return "暂无收藏路线"
        lines = ["收藏的常用路线："]
        for i, item in enumerate(self.items, 1):
            lines.append(
                f"{i}. [{item['id']}] {item['name']}（{item['city']}）"
                f" {item['origin']} → {item['destination']}"
            )
        return "\n".join(lines)

    def clear(self):
        self.items.clear()
