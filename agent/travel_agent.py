"""智能出行助手 Agent 核心"""
from typing import Dict, List, Optional
import requests
import json

from config import config
from tools.tianditu_tool import TiandituTool
from tools.weather_tool import WeatherTool
from .reasoning import ReActEngine
from .context import SessionContext
from .favorites import FavoriteRoutes


class TravelAgent:
    """智能出行助手 Agent"""

    def __init__(self):
        """初始化 Agent"""
        self.api_key = config.ZHIPUAI_API_KEY
        self.map_tool = TiandituTool(config.TIANDITU_API_KEY)
        self.weather_tool = WeatherTool()
        self.chat_history = []
        self.session_context = SessionContext()
        self.favorites = FavoriteRoutes()
        self.react_engine = ReActEngine(
            self._call_llm, self.map_tool, self.weather_tool,
            self.session_context, self.favorites,
        )

    def _call_llm(self, messages: List[Dict[str, str]], temperature: Optional[float] = None) -> str:
        """调用智谱 AI API"""
        url = "https://open.bigmodel.cn/api/paas/v4/chat/completions"

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        data = {
            "model": config.LLM_MODEL,
            "messages": messages,
            "temperature": temperature if temperature is not None else config.LLM_TEMPERATURE,
        }

        # 重试最多3次
        max_retries = 3
        for attempt in range(max_retries):
            try:
                session = requests.Session()
                session.trust_env = False

                response = session.post(
                    url, headers=headers, json=data, timeout=60,
                    proxies={'http': None, 'https': None}
                )
                response.raise_for_status()
                result = response.json()
                return result["choices"][0]["message"]["content"]
            except requests.exceptions.ConnectionError as e:
                if attempt < max_retries - 1:
                    print(f"连接失败，重试 {attempt + 1}/{max_retries}...")
                    continue
                return f"网络连接失败，请检查网络设置。错误: {str(e)}"
            except requests.exceptions.Timeout:
                if attempt < max_retries - 1:
                    continue
                return "请求超时，请稍后重试"
            except Exception as e:
                return f"调用 LLM 出错: {str(e)}"

        return "请求失败，请稍后重试"

    def _call_llm_stream(self, messages: List[Dict[str, str]], temperature: Optional[float] = None):
        """流式调用智谱 AI API，逐块返回文本"""
        url = "https://open.bigmodel.cn/api/paas/v4/chat/completions"

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        data = {
            "model": config.LLM_MODEL,
            "messages": messages,
            "temperature": temperature if temperature is not None else config.LLM_TEMPERATURE,
            "stream": True,
        }

        max_retries = 3
        for attempt in range(max_retries):
            try:
                session = requests.Session()
                session.trust_env = False

                response = session.post(
                    url, headers=headers, json=data, timeout=60,
                    stream=True, proxies={'http': None, 'https': None}
                )
                response.raise_for_status()

                for line in response.iter_lines():
                    if not line:
                        continue
                    line = line.decode('utf-8')
                    if not line.startswith('data: '):
                        continue
                    payload = line[6:]
                    if payload == '[DONE]':
                        break
                    chunk = json.loads(payload)
                    content = chunk.get("choices", [{}])[0].get("delta", {}).get("content", "")
                    if content:
                        yield content
                return  # 成功完成，退出重试循环
            except requests.exceptions.ConnectionError as e:
                if attempt < max_retries - 1:
                    print(f"流式连接失败，重试 {attempt + 1}/{max_retries}...")
                    continue
                yield f"[网络连接失败: {str(e)}]"
                return
            except Exception as e:
                yield f"[请求错误: {str(e)}]"
                return

    def chat_stream(self, user_input: str):
        """流式处理用户输入，yield SSE 事件字典"""
        try:
            yield {"type": "start"}

            react = self.react_engine.react(user_input, self.chat_history)
            reasoning_steps = []
            observations = ""

            # 若已从输入识别城市/起终点，提前告知前端（可选）
            if self.session_context.city:
                yield {"type": "city", "city": self.session_context.city}

            while True:
                try:
                    event = next(react)
                    yield event
                except StopIteration as stop:
                    reasoning_steps, observations = stop.value
                    break

            messages = self.react_engine.build_synthesis_messages(
                user_input, self.chat_history, reasoning_steps, observations
            )

            full_answer = ""
            for chunk in self._call_llm_stream(messages):
                full_answer += chunk
                yield {"type": "content", "content": chunk}

            self.chat_history.append({"role": "user", "content": user_input})
            self.chat_history.append({"role": "assistant", "content": full_answer})

            map_data = self.react_engine.executor.last_map_data
            if map_data:
                yield {"type": "map", "data": map_data}

            yield {"type": "done"}

        except Exception as e:
            yield {"type": "error", "content": f"处理请求时出现错误: {str(e)}"}

    def chat(self, user_input: str) -> str:
        """处理用户输入（非流式）"""
        try:
            react = self.react_engine.react(user_input, self.chat_history)
            while True:
                try:
                    event = next(react)
                    if event.get("type") == "status":
                        print(event["content"])
                except StopIteration as stop:
                    reasoning_steps, observations = stop.value
                    break

            messages = self.react_engine.build_synthesis_messages(
                user_input, self.chat_history, reasoning_steps, observations
            )

            answer = self._call_llm(messages)

            self.chat_history.append({"role": "user", "content": user_input})
            self.chat_history.append({"role": "assistant", "content": answer})

            return answer

        except Exception as e:
            return f"处理请求时出现错误: {str(e)}\n\n请检查 API 配置和网络连接。"

    def reset_memory(self):
        """重置对话记忆"""
        self.chat_history.clear()
        self.session_context.clear()

    def set_city(self, city: str) -> str:
        return self.session_context.set_city(city)

    def get_settings(self) -> dict:
        return {
            "city": self.session_context.city,
            "cities": list(config.SUPPORTED_CITIES.keys()),
            "favorites": self.favorites.list_all(),
            "origin": self.session_context.origin,
            "destination": self.session_context.destination,
        }
