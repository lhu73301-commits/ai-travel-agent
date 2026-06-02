"""
测试工具功能
运行此脚本来测试各个工具是否正常工作
"""
import sys
import os

# 设置环境变量强制使用 UTF-8 编码
os.environ['PYTHONIOENCODING'] = 'utf-8'

from config import config

# 测试配置
print("=" * 60)
print("测试 1: 检查配置")
print("=" * 60)

try:
    config.validate()
    print("[OK] 配置验证通过")
    print(f"  - 智谱 API Key: {config.ZHIPUAI_API_KEY[:10]}...")
    print(f"  - 天地图 API Key: {config.TIANDITU_API_KEY[:10]}...")
    print(f"  - 心知天气 API Key: {config.SENIVERSE_API_KEY[:10]}...")
except Exception as e:
    print(f"[ERROR] 配置验证失败: {e}")
    sys.exit(1)

# 测试天地图工具
print("\n" + "=" * 60)
print("测试 2: 天地图 - 地理编码")
print("=" * 60)

from tools.tianditu_tool import TiandituTool

tianditu = TiandituTool(config.TIANDITU_API_KEY)

# 测试地理编码
result = tianditu.geocode("陆家嘴", "上海")
print(f"查询地点: 陆家嘴")
if result.get("success"):
    print(f"[OK] 查询成功")
    print(f"  - 地址: {result['formatted_address']}")
    print(f"  - 坐标: {result['location']}")
else:
    print(f"[ERROR] 查询失败: {result.get('error')}")

# 测试路线规划
print("\n" + "=" * 60)
print("测试 3: 天地图 - 驾车路线")
print("=" * 60)

origin = "121.499763,31.245943"  # 陆家嘴
destination = "121.655433,31.145917"  # 迪士尼

result = tianditu.get_driving_route(origin, destination)
print(f"路线: 陆家嘴 -> 迪士尼")
if result.get("success"):
    print(f"[OK] 查询成功")
    print(f"  - 距离: {result['distance']}")
    print(f"  - 时间: {result['duration']}")
    print(f"  - 费用: {result['cost']}")
else:
    print(f"[ERROR] 查询失败: {result.get('error')}")

# 测试天气查询
print("\n" + "=" * 60)
print("测试 4: 和风天气 - 实时天气")
print("=" * 60)

from tools.weather_tool import WeatherTool

weather = WeatherTool()

result = weather.get_weather("上海")
print(f"查询城市: 上海")
if result.get("success"):
    print(f"[OK] 查询成功")
    print(f"  - 天气: {result['description']}")
else:
    print(f"[ERROR] 查询失败: {result.get('error')}")

# 测试 Agent 初始化
print("\n" + "=" * 60)
print("测试 5: Agent 初始化")
print("=" * 60)

try:
    from agent import TravelAgent
    agent = TravelAgent()
    print("[OK] Agent 初始化成功")
    print("  - 已集成工具:")
    print("    * 天地图 API (geocode, 路线规划)")
    print("    * 心知天气 API")
    print("    * 智谱 AI GLM-4")
except Exception as e:
    print(f"[ERROR] Agent 初始化失败: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 60)
print("测试完成！")
print("=" * 60)
print("\n如果所有测试都通过，你可以运行: python main.py")
