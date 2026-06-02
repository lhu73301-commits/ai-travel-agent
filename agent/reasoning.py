"""ReAct 自主推理引擎"""
import json
import re
from typing import Any, Callable, Dict, Generator, List, Optional, Tuple

from config import config
from .prompts import REACT_SYSTEM_PROMPT, SYNTHESIS_PROMPT
from .tools_registry import ToolExecutor
from .context import SessionContext


def extract_json(text: str) -> Optional[Dict[str, Any]]:
    """从 LLM 输出中提取 JSON 对象"""
    text = (text or "").strip()
    if not text:
        return None

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    code_block = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if code_block:
        try:
            return json.loads(code_block.group(1))
        except json.JSONDecodeError:
            pass

    brace = re.search(r"\{.*\}", text, re.DOTALL)
    if brace:
        try:
            return json.loads(brace.group(0))
        except json.JSONDecodeError:
            pass

    return None


ACTION_STATUS_MAP = {
    "geocode": lambda p: f"确认「{p.get('address', '地点')}」的位置...",
    "search_places": lambda p: f"搜索「{p.get('keyword', '地点')}」...",
    "get_routes": lambda p: f"查一下{p.get('origin', '?')}到{p.get('destination', '?')}的路线...",
    "compare_routes": lambda p: f"对比{p.get('origin', '?')}到{p.get('destination', '?')}的方案...",
    "get_time_context": lambda p: "分析出发时段和路况...",
    "get_weather": lambda p: f"看看{p.get('city', config.DEFAULT_CITY)}天气...",
    "get_forecast": lambda p: f"查{p.get('city', config.DEFAULT_CITY)}未来天气...",
    "set_city": lambda p: f"切换到{p.get('city', '城市')}...",
    "save_favorite": lambda p: "保存常用路线...",
    "list_favorites": lambda p: "查看收藏路线...",
    "load_favorite": lambda p: "加载收藏路线...",
    "finish": lambda p: "信息齐了，整理建议...",
}


class ReActEngine:
    """让 LLM 自主决定调用哪些工具、何时结束推理"""

    MAX_STEPS = 8

    def __init__(self, call_llm: Callable[..., str], map_tool, weather_tool, session_context: SessionContext, favorites=None):
        self._call_llm = call_llm
        self.session_context = session_context
        self.executor = ToolExecutor(map_tool, weather_tool, session_context, favorites)

    def react(
        self,
        user_input: str,
        chat_history: List[Dict[str, str]],
    ) -> Generator[Dict[str, str], None, Tuple[List[Dict[str, str]], str]]:
        """ReAct 推理循环"""
        self.executor.reset()
        self.session_context.update_from_user_input(user_input)

        reasoning_steps: List[Dict[str, str]] = []
        messages = self._build_react_messages(user_input, chat_history)

        yield {"type": "status", "content": "分析你的需求..."}

        for step in range(self.MAX_STEPS):
            raw = self._call_llm(messages, temperature=0.3)
            decision = extract_json(raw)
            if not decision:
                decision = {"thought": "无法解析推理结果", "action": "finish", "params": {}}

            thought = decision.get("thought", "")
            action = (decision.get("action") or "finish").strip().lower()
            params = decision.get("params") or {}

            reasoning_steps.append({
                "thought": thought,
                "action": action,
                "params": params,
            })

            if action == "finish":
                yield {"type": "status", "content": "信息齐了，整理建议..."}
                self.session_context.update_from_steps(reasoning_steps)
                return reasoning_steps, self.executor.get_summary()

            status_fn = ACTION_STATUS_MAP.get(action)
            if status_fn:
                yield {"type": "status", "content": status_fn(params)}

            observation = self.executor.execute(action, params)

            if "失败" in observation or "未找到" in observation or "缺少" in observation:
                step_text = (
                    f"步骤{step + 1} 思考：{thought}\n"
                    f"行动：{action}({json.dumps(params, ensure_ascii=False)})\n"
                    f"观察：{observation}\n"
                    f"提示：结果不理想，请换参数重试（如 search_places）或 finish 后让用户补充信息。"
                )
            else:
                step_text = (
                    f"步骤{step + 1} 思考：{thought}\n"
                    f"行动：{action}({json.dumps(params, ensure_ascii=False)})\n"
                    f"观察：{observation}"
                )

            messages.append({"role": "assistant", "content": raw})
            messages.append({"role": "user", "content": step_text})

        self.session_context.update_from_steps(reasoning_steps)
        return reasoning_steps, self.executor.get_summary()

    def build_synthesis_messages(
        self,
        user_input: str,
        chat_history: List[Dict[str, str]],
        reasoning_steps: List[Dict[str, str]],
        observations: str,
    ) -> List[Dict[str, str]]:
        """构建最终回答合成的消息列表"""
        from datetime import datetime
        from .prompts import SYSTEM_PROMPT

        system = SYSTEM_PROMPT.format(
            current_time=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            default_city=config.DEFAULT_CITY,
        )
        messages = [{"role": "system", "content": system}]

        for msg in chat_history[-6:]:
            messages.append(msg)

        reasoning_text = "\n".join(
            f"- 思考：{s['thought']} → 行动：{s['action']}"
            for s in reasoning_steps
        ) or "（未调用工具，基于常识与对话上下文回答）"

        context_hint = self.session_context.to_prompt()
        synthesis = SYNTHESIS_PROMPT.format(
            user_input=user_input,
            reasoning=reasoning_text,
            observations=observations,
            context=context_hint or "（无额外上下文）",
        )
        messages.append({"role": "user", "content": synthesis})
        return messages

    def _build_react_messages(self, user_input: str, chat_history: List[Dict[str, str]]) -> List[Dict[str, str]]:
        from datetime import datetime

        system = REACT_SYSTEM_PROMPT.format(
            current_time=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            default_city=config.DEFAULT_CITY,
            max_steps=self.MAX_STEPS,
        )
        messages = [{"role": "system", "content": system}]

        context = self.session_context.to_prompt()
        if context:
            messages.append({"role": "system", "content": context})

        for msg in chat_history[-4:]:
            messages.append(msg)

        messages.append({"role": "user", "content": f"用户问题：{user_input}\n\n请开始推理，输出 JSON。"})
        return messages
