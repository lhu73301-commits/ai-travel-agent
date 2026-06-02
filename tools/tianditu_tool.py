"""天地图 API 工具"""
import json
import math
import requests
from datetime import datetime
from typing import Dict, Any, List, Optional


class TiandituTool:
    """天地图工具类"""

    def __init__(self, api_key: str):
        self.api_key = api_key
        self.geocode_url = "http://api.tianditu.gov.cn/geocoder"
        self.search_url = "http://api.tianditu.gov.cn/search"
        self.route_url = "http://api.tianditu.gov.cn/drive"

    def geocode(self, address: str, city: str = "上海") -> Dict[str, Any]:
        """
        地理编码：将地址转换为经纬度
        """
        from utils.landmarks import lookup_landmark

        landmark = lookup_landmark(address, city)
        if landmark:
            return {
                "success": True,
                "location": landmark["location"],
                "formatted_address": landmark["formatted"],
                "address": address,
                "city": landmark["city"],
            }

        # 无城市限定匹配时，尝试全国地标
        if not landmark:
            landmark = lookup_landmark(address)
            if landmark:
                return {
                    "success": True,
                    "location": landmark["location"],
                    "formatted_address": landmark["formatted"],
                    "address": address,
                    "city": landmark["city"],
                }

        search_keyword = f"{address} {city}" if city and city not in address else address
        url = self.geocode_url
        params = {
            "ds": json.dumps({
                "keyWord": search_keyword,
                "level": "12",
                "mapBound": "-180,-90,180,90",
                "queryType": "1",
                "count": "10",
                "start": "0"
            }),
            "tk": self.api_key
        }

        try:
            response = requests.get(url, params=params, timeout=10)
            data = response.json()

            if data.get("status") == "0" and data.get("pois"):
                poi = data["pois"][0]
                lon, lat = poi["lonlat"].split(",")

                return {
                    "success": True,
                    "location": f"{lon},{lat}",
                    "formatted_address": poi.get("name", address),
                    "address": address
                }

            return self._get_preset_location(address, city)

        except Exception:
            return self._get_preset_location(address, city)

    def search_places(self, keyword: str, city: str = "上海", count: int = 5) -> Dict[str, Any]:
        """搜索地点，返回多个候选"""
        params = {
            "ds": json.dumps({
                "keyWord": keyword,
                "level": "12",
                "mapBound": "-180,-90,180,90",
                "queryType": "1",
                "count": str(count),
                "start": "0"
            }),
            "tk": self.api_key
        }

        try:
            response = requests.get(self.geocode_url, params=params, timeout=10)
            data = response.json()

            if data.get("status") == "0" and data.get("pois"):
                places = []
                for poi in data["pois"][:count]:
                    places.append({
                        "name": poi.get("name", keyword),
                        "address": poi.get("address", poi.get("name", "")),
                        "location": poi.get("lonlat", ""),
                    })
                return {"success": True, "places": places, "keyword": keyword}

            preset = self._get_preset_location(keyword, city)
            if preset.get("success"):
                return {
                    "success": True,
                    "places": [{
                        "name": preset["formatted_address"],
                        "address": preset["formatted_address"],
                        "location": preset["location"],
                    }],
                    "keyword": keyword,
                }
            return {"success": False, "error": f"未找到与「{keyword}」相关的地点", "places": []}

        except Exception:
            preset = self._get_preset_location(keyword, city)
            if preset.get("success"):
                return {
                    "success": True,
                    "places": [{
                        "name": preset["formatted_address"],
                        "address": preset["formatted_address"],
                        "location": preset["location"],
                    }],
                    "keyword": keyword,
                }
            return {"success": False, "error": f"搜索失败：{keyword}", "places": []}

    @staticmethod
    def _traffic_factor(hour: int, weekday: int) -> float:
        """早晚高峰拥堵系数"""
        is_weekend = weekday >= 5
        if is_weekend:
            if 10 <= hour < 18:
                return 1.15
            return 1.0
        if (7 <= hour < 9) or (17 <= hour < 19):
            return 1.45
        if 9 <= hour < 17:
            return 1.1
        return 1.0

    def _get_preset_location(self, address: str, city: str = "上海") -> Dict[str, Any]:
        """获取预设的常用地点坐标"""
        from utils.landmarks import lookup_landmark

        landmark = lookup_landmark(address, city) or lookup_landmark(address)
        if landmark:
            return {
                "success": True,
                "location": landmark["location"],
                "formatted_address": landmark["formatted"],
                "address": address,
            }

        return {
            "success": False,
            "error": f"未找到地点：{address}（当前城市：{city}）",
            "address": address
        }

    def calculate_route(
        self, origin: str, destination: str, mode: str = "driving",
        departure_hour: Optional[int] = None, departure_weekday: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        调用天地图 API 计算真实路线
        """
        try:
            # 先尝试调用天地图 API 获取真实路线
            if mode == "driving":
                real_route = self._call_tianditu_driving_api(origin, destination)
                if real_route.get("success"):
                    return real_route
            elif mode == "transit":
                real_route = self._call_tianditu_transit_api(origin, destination)
                if real_route.get("success"):
                    return real_route

            # API 调用失败时，使用距离估算作为备选
            return self._calculate_route_fallback(origin, destination, mode, departure_hour, departure_weekday)

        except Exception as e:
            return {
                "success": False,
                "error": f"路线计算失败：{str(e)}"
            }

    def _call_tianditu_driving_api(self, origin: str, destination: str) -> Dict[str, Any]:
        """调用天地图驾车路线规划 API"""
        try:
            postStr = {
                "orig": origin,
                "dest": destination,
                "style": "0"  # 0=推荐，1=最快，2=最短
            }

            params = {
                "postStr": json.dumps(postStr),
                "type": "search",
                "tk": self.api_key
            }

            response = requests.get(self.route_url, params=params, timeout=10)
            data = response.json()

            if data.get("status") == "0" and data.get("data"):
                route_data = data["data"]
                routes = route_data.get("routes", [])

                if routes:
                    route = routes[0]
                    distance_m = route.get("distance", 0)
                    duration_s = route.get("duration", 0)

                    # 提取路径坐标点
                    path_points = []
                    for step in route.get("steps", []):
                        if "path" in step:
                            coords = step["path"].split(";")
                            for coord in coords:
                                if coord:
                                    path_points.append(coord)

                    distance_km = distance_m / 1000
                    duration_min = duration_s / 60
                    fuel_cost = distance_km * 0.7
                    toll_cost = distance_km * 0.3
                    total_cost = fuel_cost + toll_cost

                    return {
                        "success": True,
                        "type": "驾车",
                        "distance": f"{distance_km:.1f}公里",
                        "duration": f"{int(duration_min)}分钟",
                        "cost": f"{int(total_cost)}元（油费+过路费）",
                        "mode": "driving",
                        "path": path_points,  # 真实路径坐标
                        "raw_data": route
                    }

            return {"success": False, "error": "天地图 API 未返回有效路线"}

        except Exception as e:
            print(f"天地图驾车 API 调用失败: {e}")
            return {"success": False, "error": str(e)}

    def _call_tianditu_transit_api(self, origin: str, destination: str) -> Dict[str, Any]:
        """调用天地图公交路线规划 API"""
        try:
            # 天地图公交规划 API
            transit_url = "http://api.tianditu.gov.cn/transit"
            postStr = {
                "orig": origin,
                "dest": destination,
                "style": "0"
            }

            params = {
                "postStr": json.dumps(postStr),
                "type": "search",
                "tk": self.api_key
            }

            response = requests.get(transit_url, params=params, timeout=10)
            data = response.json()

            if data.get("status") == "0" and data.get("data"):
                route_data = data["data"]
                routes = route_data.get("routes", [])

                if routes:
                    route = routes[0]
                    distance_m = route.get("distance", 0)
                    duration_s = route.get("duration", 0)

                    distance_km = distance_m / 1000
                    duration_min = duration_s / 60
                    cost = min(max(int(distance_km * 0.3), 3), 10)

                    # 提取公交换乘信息
                    segments = route.get("segments", [])
                    transit_info = []
                    for seg in segments:
                        if seg.get("vehicle"):
                            transit_info.append(seg["vehicle"].get("name", ""))

                    return {
                        "success": True,
                        "type": "公交/地铁",
                        "distance": f"{distance_km:.1f}公里",
                        "duration": f"{int(duration_min)}分钟",
                        "cost": f"{cost}元",
                        "transfers": " → ".join(transit_info) if transit_info else "换乘方案",
                        "mode": "transit",
                        "raw_data": route
                    }

            return {"success": False, "error": "天地图公交 API 未返回有效路线"}

        except Exception as e:
            print(f"天地图公交 API 调用失败: {e}")
            return {"success": False, "error": str(e)}

    def _calculate_route_fallback(
        self, origin: str, destination: str, mode: str,
        departure_hour: Optional[int] = None, departure_weekday: Optional[int] = None
    ) -> Dict[str, Any]:
        """备用方案：基于距离估算（当天地图 API 失败时使用）"""
        origin_coords = [float(x) for x in origin.split(",")]
        dest_coords = [float(x) for x in destination.split(",")]

        R = 6371
        lat1, lon1 = math.radians(origin_coords[1]), math.radians(origin_coords[0])
        lat2, lon2 = math.radians(dest_coords[1]), math.radians(dest_coords[0])
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
        c = 2 * math.asin(math.sqrt(a))
        distance_km = R * c * 1.3

        now = datetime.now()
        hour = departure_hour if departure_hour is not None else now.hour
        weekday = departure_weekday if departure_weekday is not None else now.weekday()
        traffic = self._traffic_factor(hour, weekday)

        if mode == "driving":
            duration_min = int(distance_km * 2.5 * traffic)
            fuel_cost = distance_km * 0.7
            toll_cost = distance_km * 0.3
            total_cost = fuel_cost + toll_cost
            traffic_note = "（估算）" if traffic > 1.2 else "（估算）"

            return {
                "success": True,
                "type": "驾车",
                "distance": f"{distance_km:.1f}公里",
                "duration": f"{duration_min}分钟{traffic_note}",
                "cost": f"{int(total_cost)}元（油费+过路费）",
                "mode": mode,
            }

        elif mode == "transit":
            duration_min = int(distance_km * 3.5 * (1.1 if traffic > 1.2 else 1.0))
            cost = min(max(int(distance_km * 0.3), 3), 10)

            return {
                "success": True,
                "type": "公交/地铁",
                "distance": f"{distance_km:.1f}公里",
                "duration": f"{duration_min}分钟（估算）",
                "cost": f"{cost}元",
                "transfers": "换乘方案（估算）",
                "mode": mode,
            }

        elif mode == "bicycling":
            duration_min = int(distance_km * 5)
            return {
                "success": True,
                "type": "骑行",
                "distance": f"{distance_km:.1f}公里",
                "duration": f"{duration_min}分钟",
                "cost": "共享单车约 2-3 元",
                "mode": mode,
            }

        elif mode == "walking":
            duration_min = int(distance_km * 15)
            return {
                "success": True,
                "type": "步行",
                "distance": f"{distance_km:.1f}公里",
                "duration": f"{duration_min}分钟",
                "cost": "0元",
                "mode": mode,
            }

    def get_driving_route(self, origin: str, destination: str) -> Dict[str, Any]:
        """查询驾车路线"""
        return self.calculate_route(origin, destination, "driving")

    def get_transit_route(self, origin: str, destination: str, city: str = "上海") -> Dict[str, Any]:
        """查询公交路线"""
        return self.calculate_route(origin, destination, "transit")

    def get_bicycling_route(self, origin: str, destination: str) -> Dict[str, Any]:
        """查询骑行路线"""
        return self.calculate_route(origin, destination, "bicycling")

    def get_walking_route(self, origin: str, destination: str) -> Dict[str, Any]:
        """查询步行路线"""
        return self.calculate_route(origin, destination, "walking")


# json 已在文件顶部导入
