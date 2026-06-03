import os
import re
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI
from .prompts import SYSTEM_PROMPT, USER_PROMPT_TEMPLATE

# 自动加载项目根目录的 .env 文件
_env_path = Path(__file__).parent.parent / ".env"
if _env_path.exists():
    load_dotenv(_env_path)


class AIPlaywrightAgent:
    """AI Agent，负责与 DeepSeek 通信，将自然语言转换为 Playwright 代码。"""

    def __init__(self, api_key: str | None = None, model: str = "deepseek-chat"):
        api_key = api_key or os.environ.get("DEEPSEEK_API_KEY")
        if not api_key:
            raise ValueError("DEEPSEEK_API_KEY 环境变量未设置，或未传入 api_key 参数")

        self.client = OpenAI(
            api_key=api_key,
            base_url="https://api.deepseek.com",
        )
        self.model = model
        self.messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        self._current_url = ""
        self._page_title = ""

    def update_page_state(self, url: str = "", title: str = ""):
        """更新当前页面状态信息。"""
        self._current_url = url
        self._page_title = title

    def run(self, user_input: str, page_hints: str = "") -> dict:
        """发送自然语言指令，返回 AI 生成的代码和说明。

        Args:
            user_input: 自然语言指令
            page_hints: 页面结构信息，帮助 AI 选择正确的选择器

        Returns:
            dict: {"code": str, "explanation": str}
        """
        prompt = USER_PROMPT_TEMPLATE.format(
            current_url=self._current_url or "未知",
            page_title=self._page_title or "未知",
            page_hints=page_hints or "无",
            user_input=user_input,
        )

        self.messages.append({"role": "user", "content": prompt})

        response = self.client.chat.completions.create(
            model=self.model,
            messages=self.messages,
            temperature=0.3,
        )

        content = response.choices[0].message.content
        self.messages.append({"role": "assistant", "content": content})

        return self._parse_response(content)

    def _parse_response(self, content: str) -> dict:
        """从 AI 回复中提取代码块和说明文字。"""
        code = ""
        explanation = ""

        code_match = re.search(r"```python\s*\n(.*?)```", content, re.DOTALL)
        if code_match:
            code = code_match.group(1).strip()
            explanation = content[:code_match.start()].strip()
            if not explanation:
                explanation = content[code_match.end():].strip()
        else:
            explanation = content.strip()

        return {"code": code, "explanation": explanation}

    def reset(self):
        """重置对话历史。"""
        self.messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        self._current_url = ""
        self._page_title = ""
