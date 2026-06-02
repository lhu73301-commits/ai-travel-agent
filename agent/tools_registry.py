"""工具注册与执行"""
import json
from datetime import datetime
from typing import Any, Dict, List, Optional

from config import config
from utils.parser import TimeParser, LocationParser
from .advisor import format_comparison, get_time_context, score_routes


def _location_to_latlng(location: str) -> Optional[List[float]]:
    """天地图坐标 lon,lat → Leaflet [lat, lng]"""
    try:
        lon, lat = map(float, location.split(","))
        return [lat, lon]
    except (ValueError, AttributeError):
        return None


class ToolExecutor:
    """执行 Agent 推理过程中决定的工具调用"""

    MODES = ("driving", "transit", "bicycling", "walking")

    def __init__(self, map_tool, weather_tool, session_context=None, favorites=None):
        self.map_tool = map_tool
        self.weather_tool = weather_tool
        self.session_context = session_context
        self.favorites = favorites
        self._geo_cache: Dict[str, Dict[str, Any]] = {}
        self._call_cache: Dict[str, str] = {}
        self.observations: List[Dict[str, Any]] = []
        self._last_weather: str = ""
        self.last_map_data: Optional[Dict[str, Any]] = None

    def reset(self):
        self._geo_cache.clear()
        self._call_cache.clear()
        self.observations.clear()
        self._last_weather = ""

    def execute(self, action: str, params: Dict[str, Any]) -> str:
        action = (action or "").strip().lower()
        params = params or {}

        cache_key = f"{action}:{json.dumps(params, sort_keys=True, ensure_ascii=False)}"
        if cache_key in self._call_cache:
            return self._call_cache[cache_key]

        handlers = {
            "geocode": self._geocode,
            "search_places": self._search_places,
            "get_routes": self._get_routes,
            "compare_routes": self._compare_routes,
            "get_time_context": self._get_time_context,
            "get_weather": self._get_weather,
            "get_forecast": self._get_forecast,
            "set_city": self._set_city,
            "save_favorite": self._save_favorite,
            "list_favorites": self._list_favorites,
            "load_favorite": self._load_favorite,
        }
        handler = handlers.get(action)
        if not handler:
            result = (
                f"未知工具：{action}，可用：geocode, search_places, get_routes, "
                f"compare_routes, get_time_context, get_weather, get_forecast, "
                f"set_city, save_favorite, list_favorites, load_favorite, finish"
            )
            self._record(action, params, result)
            return result

        try:
            result = handler(params)
        except Exception as e:
            result = f"工具 {action} 执行失败：{str(e)}"

        self._call_cache[cache_key] = result
        self._record(action, params, result)

        if self.session_context:
            self.session_context.update_from_tool(action, params)

        return result

    def get_summary(self) -> str:
        if not self.observations:
            return "（暂无工具查询结果）"
        parts = []
        for i, obs in enumerate(self.observations, 1):
            parts.append(f"[{i}] {obs['action']}({obs['params']})\n→ {obs['result']}")
        return "\n\n".join(parts)

    def _record(self, action: str, params: Dict[str, Any], result: str):
        self.observations.append({
            "action": action,
            "params": params,
            "result": result,
        })

    def _resolve_city(self, params: Dict[str, Any]) -> str:
        city = params.get("city")
        if city:
            return city
        if self.session_context and self.session_context.city:
            return self.session_context.city
        return config.DEFAULT_CITY

    def _resolve_location(self, place: str, city: str) -> Optional[Dict[str, Any]]:
        key = f"{city}:{place}"
        if key in self._geo_cache:
            return self._geo_cache[key]

        geo = self.map_tool.geocode(place, city)
        if geo.get("success"):
            self._geo_cache[key] = geo
            if geo.get("city") and self.session_context:
                self.session_context.set_city(geo["city"])
        return geo if geo.get("success") else None

    def _update_map_data(
        self,
        origin_name: str,
        dest_name: str,
        origin_geo: Dict[str, Any],
        dest_geo: Dict[str, Any],
        city: str,
        route_data: Optional[Dict[str, Any]] = None,
    ):
        o_ll = _location_to_latlng(origin_geo["location"])
        d_ll = _location_to_latlng(dest_geo["location"])
        if not o_ll or not d_ll:
            return
        self.last_map_data = {
            "city": city,
            "origin": {
                "name": origin_name,
                "address": origin_geo.get("formatted_address", origin_name),
                "lat": o_ll[0],
                "lng": o_ll[1],
            },
            "destination": {
                "name": dest_name,
                "address": dest_geo.get("formatted_address", dest_name),
                "lat": d_ll[0],
                "lng": d_ll[1],
            },
        }

        # 如果有真实路径数据，添加到地图数据中
        if route_data and route_data.get("path"):
            self.last_map_data["path"] = route_data["path"]

    def _get_departure_time(self, params: Dict[str, Any]) -> Optional[datetime]:
        time_expr = params.get("time_expression") or ""
        if not time_expr and self.session_context and self.session_context.departure_time:
            time_expr = self.session_context.departure_time
        if time_expr:
            return TimeParser.parse_time_expression(time_expr)
        return None

    def _geocode(self, params: Dict[str, Any]) -> str:
        address = params.get("address", "").strip()
        city = self._resolve_city(params)
        if not address:
            return "缺少 address 参数"

        geo = self._resolve_location(address, city)
        if not geo:
            return f"未找到地点：{address}（城市：{city}），可尝试 search_places 搜索更多候选"
        return f"{address} → {geo['formatted_address']}（坐标 {geo['location']}）"

    def _search_places(self, params: Dict[str, Any]) -> str:
        keyword = params.get("keyword", "").strip()
        city = self._resolve_city(params)
        count = min(int(params.get("count", 5)), 8)

        if not keyword:
            return "缺少 keyword 参数"

        result = self.map_tool.search_places(keyword, city, count)
        if not result.get("success"):
            return result.get("error", "搜索失败")

        lines = [f"「{keyword}」相关地点（{city}）："]
        for i, place in enumerate(result["places"], 1):
            lines.append(f"{i}. {place['name']} — {place.get('address', '')}")
        lines.append("（如有多个相似地点，可请用户确认具体是哪一个）")
        return "\n".join(lines)

    def _get_routes(self, params: Dict[str, Any]) -> str:
        origin = params.get("origin", "").strip()
        destination = params.get("destination", "").strip()
        city = self._resolve_city(params)
        modes = params.get("modes") or ["driving", "transit", "bicycling"]

        if not origin and self.session_context and self.session_context.origin:
            origin = self.session_context.origin
        if not destination and self.session_context and self.session_context.destination:
            destination = self.session_context.destination

        if not origin or not destination:
            return "缺少 origin 或 destination，请向用户确认起终点"

        origin_geo = self._resolve_location(origin, city)
        dest_geo = self._resolve_location(destination, city)
        if not origin_geo:
            return f"无法定位起点：{origin}，建议用 search_places 搜索"
        if not dest_geo:
            return f"无法定位终点：{destination}，建议用 search_places 搜索"

        departure = self._get_departure_time(params)
        dep_hour = departure.hour if departure else None
        dep_weekday = departure.weekday() if departure else None

        origin_loc = origin_geo["location"]
        dest_loc = dest_geo["location"]
        lines = [f"路线：{origin}（{origin_geo['formatted_address']}）→ {destination}（{dest_geo['formatted_address']}）"]

        route_methods = {
            "driving": lambda o, d: self.map_tool.calculate_route(o, d, "driving", dep_hour, dep_weekday),
            "transit": lambda o, d: self.map_tool.calculate_route(o, d, "transit", dep_hour, dep_weekday),
            "bicycling": lambda o, d: self.map_tool.calculate_route(o, d, "bicycling", dep_hour, dep_weekday),
            "walking": lambda o, d: self.map_tool.calculate_route(o, d, "walking", dep_hour, dep_weekday),
        }

        # 保存第一个成功的路线数据（包含真实路径）
        first_route_with_path = None

        for mode in modes:
            if mode not in route_methods:
                continue
            route = route_methods[mode](origin_loc, dest_loc)
            if route.get("success"):
                label = route.get("type", mode)
                detail = f"{label}：{route['duration']}，{route['distance']}，{route['cost']}"
                if route.get("transfers"):
                    detail += f"，{route['transfers']}"
                lines.append(detail)

                # 保存第一个带有真实路径的路线数据
                if not first_route_with_path and route.get("path"):
                    first_route_with_path = route
            else:
                lines.append(f"{mode}：{route.get('error', '查询失败')}")

        # 传递路径数据到地图
        self._update_map_data(origin, destination, origin_geo, dest_geo, city, first_route_with_path)
        return "\n".join(lines)

    def _compare_routes(self, params: Dict[str, Any]) -> str:
        origin = params.get("origin", "").strip()
        destination = params.get("destination", "").strip()
        city = self._resolve_city(params)
        priority = params.get("priority", "balanced")

        if self.session_context and self.session_context.preference:
            priority = self.session_context.preference

        if not origin and self.session_context:
            origin = self.session_context.origin or origin
        if not destination and self.session_context:
            destination = self.session_context.destination or destination

        if not origin or not destination:
            return "缺少起终点，无法对比方案"

        origin_geo = self._resolve_location(origin, city)
        dest_geo = self._resolve_location(destination, city)
        if not origin_geo or not dest_geo:
            return "起终点定位失败，请先 geocode 或 search_places"

        departure = self._get_departure_time(params)
        dep_hour = departure.hour if departure else None
        dep_weekday = departure.weekday() if departure else None

        routes = []
        first_route_with_path = None

        for mode, label in [("driving", "驾车"), ("transit", "公交/地铁"), ("bicycling", "骑行"), ("walking", "步行")]:
            route = self.map_tool.calculate_route(
                origin_geo["location"], dest_geo["location"], mode, dep_hour, dep_weekday
            )
            if route.get("success"):
                routes.append(route)
                # 保存第一个带有真实路径的路线
                if not first_route_with_path and route.get("path"):
                    first_route_with_path = route

        weather = self.weather_tool.get_weather(city)
        weather_text = weather.get("description", "") if weather.get("success") else self._last_weather

        scored = score_routes(routes, priority, weather_text)
        self._update_map_data(origin, destination, origin_geo, dest_geo, city, first_route_with_path)
        return format_comparison(scored, priority)

    def _get_time_context(self, params: Dict[str, Any]) -> str:
        time_expr = params.get("time_expression", "")
        if not time_expr and self.session_context and self.session_context.departure_time:
            time_expr = self.session_context.departure_time
        return get_time_context(time_expr)

    def _get_weather(self, params: Dict[str, Any]) -> str:
        city = self._resolve_city(params)
        extracted = LocationParser.extract_city(city) or city
        weather = self.weather_tool.get_weather(extracted)
        if weather.get("success"):
            self._last_weather = weather["description"]
            return f"{weather.get('city', city)}实时天气：{weather['description']}"
        return f"天气查询失败：{weather.get('error', '未知错误')}"

    def _get_forecast(self, params: Dict[str, Any]) -> str:
        city = self._resolve_city(params)
        days = min(int(params.get("days", 3)), 3)
        forecast = self.weather_tool.get_weather_forecast(city, days)
        if not forecast.get("success"):
            return f"天气预报查询失败：{forecast.get('error', '未知错误')}"

        lines = [f"{forecast.get('city', city)}未来{days}天预报："]
        for day in forecast.get("forecasts", []):
            lines.append(
                f"{day['date']}：{day['text_day']} / {day['text_night']}，"
                f"{day['low']}～{day['high']}℃"
            )
        return "\n".join(lines)

    def _set_city(self, params: Dict[str, Any]) -> str:
        city = params.get("city", "").strip()
        if not city:
            return "缺少 city 参数"
        if city not in config.SUPPORTED_CITIES:
            supported = "、".join(config.SUPPORTED_CITIES.keys())
            return f"暂不支持城市「{city}」，可选：{supported}"
        if self.session_context:
            self.session_context.set_city(city)
        center = config.get_city_center(city)
        return f"已切换到{city}（地图中心 {center[0]:.2f}, {center[1]:.2f}）"

    def _save_favorite(self, params: Dict[str, Any]) -> str:
        if not self.favorites:
            return "收藏功能不可用"
        origin = params.get("origin", "").strip()
        destination = params.get("destination", "").strip()
        city = self._resolve_city(params)
        name = params.get("name", "").strip() or None

        if not origin and self.session_context:
            origin = self.session_context.origin or ""
        if not destination and self.session_context:
            destination = self.session_context.destination or ""
        if not origin or not destination:
            return "缺少起终点，无法收藏。请先查询路线或确认起终点。"

        try:
            route = self.favorites.add(origin, destination, city, name)
            return f"已收藏路线：{route['name']}（ID: {route['id']}）"
        except ValueError as e:
            return str(e)

    def _list_favorites(self, params: Dict[str, Any]) -> str:
        if not self.favorites:
            return "收藏功能不可用"
        return self.favorites.to_text()

    def _load_favorite(self, params: Dict[str, Any]) -> str:
        if not self.favorites:
            return "收藏功能不可用"
        route_id = params.get("id", "").strip()
        if not route_id:
            return "缺少 id 参数"

        route = self.favorites.get(route_id)
        if not route:
            return f"未找到收藏路线 ID: {route_id}，请 list_favorites 查看"

        if self.session_context:
            self.session_context.origin = route["origin"]
            self.session_context.destination = route["destination"]
            self.session_context.set_city(route["city"])

        return (
            f"已加载收藏：{route['name']}\n"
            f"城市：{route['city']}\n"
            f"路线：{route['origin']} → {route['destination']}\n"
            f"（可继续 get_routes 或 compare_routes 查询）"
        )
