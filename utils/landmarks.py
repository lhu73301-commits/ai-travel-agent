"""地标与城市自动识别"""
from typing import Any, Dict, List, Optional

# 地标 → 城市 + 坐标（lon,lat）
LANDMARKS: Dict[str, Dict[str, Any]] = {
    # 上海
    "陆家嘴": {"city": "上海", "location": "121.499763,31.245943", "formatted": "上海市浦东新区陆家嘴"},
    "迪士尼": {"city": "上海", "location": "121.655433,31.145917", "formatted": "上海迪士尼度假区"},
    "浦东机场": {"city": "上海", "location": "121.805214,31.143378", "formatted": "上海浦东国际机场"},
    "虹桥火车站": {"city": "上海", "location": "121.320733,31.194788", "formatted": "上海虹桥火车站"},
    "虹桥机场": {"city": "上海", "location": "121.336319,31.197875", "formatted": "上海虹桥国际机场"},
    "人民广场": {"city": "上海", "location": "121.475239,31.228699", "formatted": "上海市人民广场"},
    "外滩": {"city": "上海", "location": "121.490317,31.240087", "formatted": "上海外滩"},
    "南京路": {"city": "上海", "location": "121.474923,31.234479", "formatted": "上海南京路步行街"},
    "东方明珠": {"city": "上海", "location": "121.499809,31.239666", "formatted": "东方明珠广播电视塔"},
    # 北京
    "天安门": {"city": "北京", "location": "116.397128,39.916527", "formatted": "北京天安门"},
    "颐和园": {"city": "北京", "location": "116.275267,39.992216", "formatted": "北京颐和园"},
    "北京西站": {"city": "北京", "location": "116.322056,39.893410", "formatted": "北京西站"},
    "故宫": {"city": "北京", "location": "116.397026,39.918058", "formatted": "北京故宫"},
    "鸟巢": {"city": "北京", "location": "116.396875,39.993015", "formatted": "国家体育场（鸟巢）"},
    # 南京
    "玄武湖": {"city": "南京", "location": "118.797,32.074", "formatted": "南京玄武湖"},
    "夫子庙": {"city": "南京", "location": "118.789,32.022", "formatted": "南京夫子庙"},
    "中山陵": {"city": "南京", "location": "118.848,32.055", "formatted": "南京中山陵"},
    "新街口": {"city": "南京", "location": "118.778,32.045", "formatted": "南京新街口"},
    "南京南站": {"city": "南京", "location": "118.796,31.969", "formatted": "南京南站"},
    # 广州
    "广州塔": {"city": "广州", "location": "113.324,23.106", "formatted": "广州塔"},
    "珠江新城": {"city": "广州", "location": "113.321,23.119", "formatted": "广州珠江新城"},
    "北京路": {"city": "广州", "location": "113.264,23.125", "formatted": "广州北京路步行街"},
    # 深圳
    "深圳北站": {"city": "深圳", "location": "114.030,22.609", "formatted": "深圳北站"},
    "世界之窗": {"city": "深圳", "location": "113.973,22.536", "formatted": "深圳世界之窗"},
    "华强北": {"city": "深圳", "location": "114.088,22.544", "formatted": "深圳华强北"},
    # 杭州
    "西湖": {"city": "杭州", "location": "120.148,30.242", "formatted": "杭州西湖"},
    "灵隐寺": {"city": "杭州", "location": "120.101,30.242", "formatted": "杭州灵隐寺"},
    "杭州东站": {"city": "杭州", "location": "120.213,30.291", "formatted": "杭州东站"},
    # 成都
    "春熙路": {"city": "成都", "location": "104.081,30.657", "formatted": "成都春熙路"},
    "宽窄巷子": {"city": "成都", "location": "104.055,30.663", "formatted": "成都宽窄巷子"},
    "大熊猫基地": {"city": "成都", "location": "104.141,30.739", "formatted": "成都大熊猫繁育研究基地"},
    # 武汉
    "黄鹤楼": {"city": "武汉", "location": "114.309,30.544", "formatted": "武汉黄鹤楼"},
    "东湖": {"city": "武汉", "location": "114.375,30.555", "formatted": "武汉东湖"},
    "汉口站": {"city": "武汉", "location": "114.254,30.619", "formatted": "武汉汉口站"},
}


def lookup_landmark(address: str, city: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """根据地址关键词匹配地标"""
    if not address:
        return None
    best = None
    best_len = 0
    for name, info in LANDMARKS.items():
        if name in address and len(name) > best_len:
            if city and info["city"] != city:
                continue
            best = info
            best_len = len(name)
    return best


def detect_city_from_text(text: str) -> Optional[str]:
    """从文本中的地标或城市名推断城市"""
    from config import config

    for city in config.SUPPORTED_CITIES:
        if city in text:
            return city

    cities_found: List[str] = []
    for name, info in LANDMARKS.items():
        if name in text:
            cities_found.append(info["city"])

    if cities_found:
        return cities_found[0] if len(set(cities_found)) == 1 else cities_found[0]
    return None


def extract_route_places(text: str) -> Dict[str, Optional[str]]:
    """从「从A到B」提取起终点"""
    import re
    origin, destination = None, None

    patterns = [
        r"从(.+?)到(.+?)(?:怎么|怎样|如何|走|去|，|,|？|\?|$)",
        r"(.+?)到(.+?)(?:怎么|怎样|如何|走|去|，|,|？|\?|$)",
        r"(.+?)去(.+?)(?:怎么|怎样|如何|走|，|,|？|\?|$)",
    ]
    for pattern in patterns:
        m = re.search(pattern, text)
        if m:
            origin = m.group(1).strip()
            destination = m.group(2).strip()
            for suffix in ("怎么走", "怎么走快", "怎么走最快", "需要多久", "有多远"):
                destination = destination.replace(suffix, "").strip()
            break

    return {"origin": origin, "destination": destination}
