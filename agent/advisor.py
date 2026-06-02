"""出行方案分析与评分"""
import re
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from utils.parser import TimeParser


def parse_minutes(duration_str: str) -> int:
    """从「45分钟」「1小时20分钟」解析分钟数"""
    if not duration_str:
        return 999
    total = 0
    hour_match = re.search(r"(\d+)\s*小时", duration_str)
    min_match = re.search(r"(\d+)\s*分钟", duration_str)
    if hour_match:
        total += int(hour_match.group(1)) * 60
    if min_match:
        total += int(min_match.group(1))
    if total == 0:
        nums = re.findall(r"\d+", duration_str)
        if nums:
            total = int(nums[0])
    return total


def parse_cost(cost_str: str) -> float:
    """从费用字符串提取数字"""
    if not cost_str:
        return 0
    nums = re.findall(r"(\d+(?:\.\d+)?)", cost_str)
    return float(nums[0]) if nums else 0


def get_time_context(time_expression: str = "") -> str:
    """分析出发时间的时段特征"""
    now = datetime.now()
    dt = TimeParser.parse_time_expression(time_expression) if time_expression else now

    if not dt:
        dt = now

    hour = dt.hour
    weekday = dt.weekday()
    is_weekend = weekday >= 5
    day_label = TimeParser.format_datetime(dt)

    period = "平峰"
    traffic = "正常"
    if not is_weekend and ((7 <= hour < 9) or (17 <= hour < 19)):
        period = "早晚高峰"
        traffic = "较拥堵，驾车可能多耗 30%～50% 时间"
    elif 9 <= hour < 17:
        period = "日间平峰"
        traffic = "正常"
    elif hour >= 22 or hour < 6:
        period = "夜间"
        traffic = "路况较好，但公交地铁班次减少"

    tips = []
    if period == "早晚高峰":
        tips.append("建议地铁出行或提前 15～20 分钟出发")
    if is_weekend:
        tips.append("周末景区/商圈周边可能较堵")

    lines = [
        f"出发时间：{day_label}",
        f"时段：{period}（{'周末' if is_weekend else '工作日'}）",
        f"路况预期：{traffic}",
    ]
    if tips:
        lines.append("建议：" + "；".join(tips))
    return "\n".join(lines)


def score_routes(
    routes: List[Dict[str, Any]],
    priority: str = "balanced",
    weather_text: str = "",
) -> List[Dict[str, Any]]:
    """
    对多种交通方式评分排序

    priority: fast / cheap / comfort / balanced
    """
    if not routes:
        return []

    bad_weather = any(w in weather_text for w in ("雨", "雪", "暴", "雾", "霾"))
    scored = []

    for route in routes:
        mode = route.get("type", route.get("mode", ""))
        minutes = parse_minutes(route.get("duration", ""))
        cost = parse_cost(route.get("cost", ""))

        time_score = 100 - min(minutes, 120)
        cost_score = 100 - min(cost * 5, 80)
        comfort_score = 70

        if "地铁" in mode or "公交" in mode:
            comfort_score = 65 if bad_weather else 75
        elif "驾车" in mode:
            comfort_score = 80 if not bad_weather else 70
        elif "骑行" in mode:
            comfort_score = 85 if not bad_weather else 20
        elif "步行" in mode:
            comfort_score = 90 if minutes <= 20 and not bad_weather else 30

        weights = {
            "fast": (0.6, 0.15, 0.25),
            "cheap": (0.2, 0.6, 0.2),
            "comfort": (0.2, 0.2, 0.6),
            "balanced": (0.4, 0.3, 0.3),
        }
        w_t, w_c, w_f = weights.get(priority, weights["balanced"])
        total = time_score * w_t + cost_score * w_c + comfort_score * w_f

        scored.append({
            **route,
            "score": round(total, 1),
            "minutes": minutes,
            "cost_value": cost,
        })

    scored.sort(key=lambda x: x["score"], reverse=True)
    return scored


def format_comparison(scored: List[Dict[str, Any]], priority: str) -> str:
    """格式化对比结果"""
    if not scored:
        return "暂无可用路线数据进行对比"

    pref_label = {"fast": "最快", "cheap": "最省钱", "comfort": "最舒适", "balanced": "综合最优"}.get(
        priority, "综合"
    )
    lines = [f"方案对比（按{pref_label}排序）："]
    for i, r in enumerate(scored, 1):
        tag = "⭐ 推荐" if i == 1 else f"  备选{i - 1}"
        lines.append(
            f"{tag} {r.get('type', r.get('mode', ''))}："
            f"{r.get('duration', '?')}，{r.get('cost', '?')}，评分 {r['score']}"
        )
    best = scored[0]
    lines.append(f"\n推荐：{best.get('type', '')}（{best.get('duration', '')}，{best.get('cost', '')}）")
    return "\n".join(lines)
