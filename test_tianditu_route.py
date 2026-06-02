"""测试天地图路线规划 API"""
import json
import requests
from dotenv import load_dotenv
import os

load_dotenv()

TIANDITU_API_KEY = os.getenv('TIANDITU_API_KEY')

def test_driving_route():
    """测试驾车路线规划"""
    print("测试天地图驾车路线规划 API...")

    # 上海：陆家嘴 -> 虹桥火车站
    origin = "121.499809,31.245105"  # 陆家嘴
    destination = "121.320589,31.197623"  # 虹桥火车站

    url = "http://api.tianditu.gov.cn/drive"
    postStr = {
        "orig": origin,
        "dest": destination,
        "style": "0"  # 0=推荐路线
    }

    params = {
        "postStr": json.dumps(postStr),
        "type": "search",
        "tk": TIANDITU_API_KEY
    }

    try:
        print(f"请求 URL: {url}")
        print(f"参数: {params}")

        response = requests.get(url, params=params, timeout=10)
        print(f"\n响应状态码: {response.status_code}")

        data = response.json()
        print(f"\n响应数据:")
        print(json.dumps(data, indent=2, ensure_ascii=False))

        if data.get("status") == "0":
            print("\n✓ API 调用成功！")
            routes = data.get("data", {}).get("routes", [])
            if routes:
                route = routes[0]
                distance = route.get("distance", 0) / 1000
                duration = route.get("duration", 0) / 60
                print(f"距离: {distance:.1f} 公里")
                print(f"时长: {duration:.0f} 分钟")

                # 检查路径点
                steps = route.get("steps", [])
                total_path_points = 0
                for step in steps:
                    if "path" in step:
                        points = step["path"].split(";")
                        total_path_points += len(points)

                print(f"路径点数量: {total_path_points}")
                if total_path_points > 0:
                    print("✓ 获取到真实路径数据！")
                else:
                    print("✗ 未获取到路径数据")
        else:
            print(f"\n✗ API 返回错误: {data.get('msg', '未知错误')}")

    except Exception as e:
        print(f"\n✗ 请求失败: {e}")

def test_transit_route():
    """测试公交路线规划"""
    print("\n\n测试天地图公交路线规划 API...")

    origin = "121.499809,31.245105"  # 陆家嘴
    destination = "121.320589,31.197623"  # 虹桥火车站

    url = "http://api.tianditu.gov.cn/transit"
    postStr = {
        "orig": origin,
        "dest": destination,
        "style": "0"
    }

    params = {
        "postStr": json.dumps(postStr),
        "type": "search",
        "tk": TIANDITU_API_KEY
    }

    try:
        response = requests.get(url, params=params, timeout=10)
        print(f"响应状态码: {response.status_code}")

        data = response.json()

        if data.get("status") == "0":
            print("✓ 公交 API 调用成功！")
            routes = data.get("data", {}).get("routes", [])
            if routes:
                route = routes[0]
                distance = route.get("distance", 0) / 1000
                duration = route.get("duration", 0) / 60
                print(f"距离: {distance:.1f} 公里")
                print(f"时长: {duration:.0f} 分钟")
        else:
            print(f"✗ 公交 API 返回错误: {data.get('msg', '未知错误')}")

    except Exception as e:
        print(f"✗ 请求失败: {e}")

if __name__ == "__main__":
    if not TIANDITU_API_KEY:
        print("错误：未找到 TIANDITU_API_KEY")
        exit(1)

    print(f"使用 API Key: {TIANDITU_API_KEY[:10]}...")
    test_driving_route()
    test_transit_route()
