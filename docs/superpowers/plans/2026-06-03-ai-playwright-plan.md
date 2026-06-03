# AI + Playwright 自然语言自动化测试工具 — 实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 构建一个 Python 工具，用户用自然语言描述浏览器操作，AI (DeepSeek) 自动生成并执行 Playwright 代码。

**Architecture:** 三层结构 — Agent 层负责与 DeepSeek 通信生成代码，Executor 层负责在浏览器中执行代码，Generator 层负责将代码保存为独立脚本。所有模块共享统一的 System Prompt 模板。

**Tech Stack:** Python 3.10+, Playwright (sync API), openai SDK (DeepSeek 兼容), deepseek-chat model

---

### Task 1: 项目骨架和依赖

**Files:**
- Create: `ai-playwright/requirements.txt`
- Create: `ai-playwright/ai_playwright/__init__.py`

- [ ] **Step 1: 创建 requirements.txt**

```txt
playwright>=1.40.0
openai>=1.0.0
python-dotenv>=1.0.0
```

- [ ] **Step 2: 创建 __init__.py**

```python
from .agent import AIPlaywrightAgent
from .executor import CodeExecutor
from .generator import ScriptGenerator

__all__ = ["AIPlaywrightAgent", "CodeExecutor", "ScriptGenerator"]
```

- [ ] **Step 3: 安装依赖验证**

Run: `pip install -r requirements.txt`
Expected: 所有包安装成功

- [ ] **Step 4: 安装 Playwright 浏览器**

Run: `python -m playwright install chromium`
Expected: Chromium 浏览器安装成功

---

### Task 2: System Prompt 模板

**Files:**
- Create: `ai-playwright/ai_playwright/prompts.py`

- [ ] **Step 1: 编写 prompts.py**

```python
SYSTEM_PROMPT = """你是一个 Playwright 自动化测试专家。用户会用自然语言描述浏览器操作，你需要生成对应的 Playwright Python 同步 API 代码。

## 规则
1. 只使用 Playwright 同步 API (from playwright.sync_api import sync_playwright)
2. 代码中不要创建新的 browser/playwright 实例——browser 和 page 已经由外部提供
3. 使用已存在的 `page` 变量来执行所有操作
4. 只输出 Python 代码块，代码块用 ```python 和 ``` 包裹
5. 代码要包含适当的等待 (page.wait_for_selector, page.wait_for_load_state 等)
6. 使用 page.locator() 和 page.get_by_role() 等现代 Playwright API
7. 在代码中适当添加注释说明每一步做什么
8. 不要使用 try-except 包裹整个代码块——让错误自然抛出以便调用者处理
9. 代码块之外可以包含简短的自然语言说明

## 常用 Playwright 操作示例
- 导航: page.goto("https://example.com")
- 点击: page.locator("button").click() 或 page.get_by_role("button", name="登录").click()
- 输入: page.locator("input[name='username']").fill("admin")
- 等待: page.wait_for_selector(".result"), page.wait_for_load_state("networkidle")
- 获取文本: page.locator(".title").inner_text()
- 截图: page.screenshot(path="screenshot.png")
- 断言: assert page.locator(".user-name").inner_text() == "admin"
"""

USER_PROMPT_TEMPLATE = """当前页面状态:
- URL: {current_url}
- 标题: {page_title}

用户指令: {user_input}

请生成对应的 Playwright 代码。"""
```

---

### Task 3: AI Agent (核心模块)

**Files:**
- Create: `ai-playwright/ai_playwright/agent.py`

- [ ] **Step 1: 编写 agent.py**

```python
import os
import re
from openai import OpenAI
from .prompts import SYSTEM_PROMPT, USER_PROMPT_TEMPLATE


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

    def run(self, user_input: str) -> dict:
        """发送自然语言指令，返回 AI 生成的代码和说明。

        Returns:
            dict: {"code": str, "explanation": str}
        """
        prompt = USER_PROMPT_TEMPLATE.format(
            current_url=self._current_url or "未知",
            page_title=self._page_title or "未知",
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

        # 提取 ```python ... ``` 代码块
        code_match = re.search(r"```python\s*\n(.*?)```", content, re.DOTALL)
        if code_match:
            code = code_match.group(1).strip()
            explanation = content[:code_match.start()].strip()
            if not explanation:
                explanation = content[code_match.end():].strip()
        else:
            # 没有代码块，整个作为说明
            explanation = content.strip()

        return {"code": code, "explanation": explanation}

    def reset(self):
        """重置对话历史。"""
        self.messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        self._current_url = ""
        self._page_title = ""
```

- [ ] **Step 2: 验证模块可导入**

Run: `python -c "from ai_playwright.agent import AIPlaywrightAgent; print('OK')"`
Expected: OK

---

### Task 4: Code Executor (直接执行模式)

**Files:**
- Create: `ai-playwright/ai_playwright/executor.py`

- [ ] **Step 1: 编写 executor.py**

```python
import traceback
from playwright.sync_api import sync_playwright, Page, Browser


class CodeExecutor:
    """在 Playwright 浏览器中执行 AI 生成的代码。"""

    def __init__(self, headless: bool = False, slow_mo: int = 300):
        self._headless = headless
        self._slow_mo = slow_mo
        self.playwright = None
        self.browser: Browser | None = None
        self.page: Page | None = None

    def start(self):
        """启动浏览器。"""
        self.playwright = sync_playwright().start()
        self.browser = self.playwright.chromium.launch(
            headless=self._headless,
            slow_mo=self._slow_mo,
        )
        self.page = self.browser.new_page()

    def execute(self, code: str) -> dict:
        """执行 Playwright 代码并返回结果。

        Returns:
            dict: {"success": bool, "result": any, "error": str}
        """
        if not self.page:
            raise RuntimeError("浏览器未启动，请先调用 start()")

        local_vars = {"page": self.page, "browser": self.browser}

        try:
            exec(code, {"__builtins__": __builtins__}, local_vars)
            return {"success": True, "result": None, "error": ""}
        except Exception as e:
            return {"success": False, "result": None, "error": f"{e}\n{traceback.format_exc()}"}

    def get_page_state(self) -> dict:
        """获取当前页面状态。"""
        if not self.page:
            return {"url": "", "title": ""}
        try:
            return {"url": self.page.url, "title": self.page.title()}
        except Exception:
            return {"url": "", "title": ""}

    def screenshot(self, path: str = "screenshot.png"):
        """截取当前页面截图。"""
        if self.page:
            self.page.screenshot(path=path)

    def stop(self):
        """关闭浏览器。"""
        if self.page:
            self.page.close()
        if self.browser:
            self.browser.close()
        if self.playwright:
            self.playwright.stop()
```

- [ ] **Step 2: 验证模块可导入**

Run: `python -c "from ai_playwright.executor import CodeExecutor; print('OK')"`
Expected: OK

---

### Task 5: Script Generator (代码生成模式)

**Files:**
- Create: `ai-playwright/ai_playwright/generator.py`

- [ ] **Step 1: 编写 generator.py**

```python
import os
from datetime import datetime


SCRIPT_TEMPLATE = '''"""
自动生成的 Playwright 测试脚本
生成时间: {timestamp}
原始指令: {instruction}
"""
from playwright.sync_api import sync_playwright


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, slow_mo=300)
        page = browser.new_page()

        try:
{code_body}
        finally:
            page.close()
            browser.close()


if __name__ == "__main__":
    main()
'''


class ScriptGenerator:
    """将 AI 生成的代码保存为独立的 Playwright 脚本。"""

    @staticmethod
    def generate(code: str, instruction: str = "", output_dir: str = "generated_scripts") -> str:
        """生成独立可执行的 Playwright 脚本。

        Args:
            code: AI 生成的代码片段
            instruction: 原始自然语言指令
            output_dir: 输出目录

        Returns:
            str: 生成的脚本文件路径
        """
        os.makedirs(output_dir, exist_ok=True)

        indented_code = "\n".join(f"            {line}" for line in code.strip().split("\n"))

        script_content = SCRIPT_TEMPLATE.format(
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            instruction=instruction or "自然语言指令",
            code_body=indented_code,
        )

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"playwright_script_{timestamp}.py"
        filepath = os.path.join(output_dir, filename)

        with open(filepath, "w", encoding="utf-8") as f:
            f.write(script_content)

        return filepath
```

- [ ] **Step 2: 验证模块可导入**

Run: `python -c "from ai_playwright.generator import ScriptGenerator; print('OK')"`
Expected: OK

---

### Task 6: Demo 脚本

**Files:**
- Create: `ai-playwright/demo/login_demo.py`

- [ ] **Step 1: 编写 demo 脚本**

```python
"""
Demo: 使用 AI + Playwright 进行登录验证
流程: 打开页面 → 登录 → 验证登录成功
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ai_playwright import AIPlaywrightAgent, CodeExecutor, ScriptGenerator


def main():
    TARGET_URL = "http://192.168.92.12:8082/"

    print("=" * 60)
    print("AI + Playwright 自然语言自动化测试 Demo")
    print("=" * 60)

    # 1. 初始化 Agent
    print("\n[1/5] 初始化 AI Agent...")
    agent = AIPlaywrightAgent()

    # 2. 启动浏览器
    print("[2/5] 启动浏览器...")
    executor = CodeExecutor(headless=False, slow_mo=500)
    executor.start()

    # 3. 自然语言描述任务，AI 自动生成并执行
    tasks = [
        f"打开网页 {TARGET_URL}，等待页面加载完成",
        "在用户名输入框中输入 admin，在密码输入框中输入 111111，然后点击登录按钮",
        "验证登录成功：检查页面上是否存在文本 'admin' 的元素（比如右上角的用户名显示），如果存在则登录成功",
    ]

    for i, task in enumerate(tasks):
        print(f"\n[3.{i+1}/5] 执行任务: {task}")

        # 更新页面状态给 AI
        state = executor.get_page_state()
        agent.update_page_state(url=state["url"], title=state["title"])

        # AI 生成代码
        response = agent.run(task)
        print(f"   AI 说明: {response['explanation'][:100]}...")
        print(f"   生成代码:\n{response['code'][:300]}...")

        if response["code"]:
            # 执行代码
            result = executor.execute(response["code"])
            if result["success"]:
                print(f"   执行成功")
            else:
                print(f"   执行失败: {result['error'][:200]}")
                executor.screenshot("error_screenshot.png")
                break
        else:
            print("   AI 未生成可执行代码")
            break

    # 4. 生成独立脚本文件
    print("\n[4/5] 生成独立脚本文件...")
    full_code = f"""
# 打开页面
page.goto("{TARGET_URL}")
page.wait_for_load_state("networkidle")

# 登录
page.locator("input[name='username']").fill("admin")
page.locator("input[name='password']").fill("111111")
page.locator("button[type='submit']").click()
page.wait_for_load_state("networkidle")

# 验证登录成功
assert page.locator("text=admin").first.is_visible()
print("登录成功!")
"""
    script_path = ScriptGenerator.generate(
        code=full_code,
        instruction="登录 http://192.168.92.12:8082/ 并验证登录成功",
    )
    print(f"   脚本已保存: {script_path}")

    # 5. 清理
    print("\n[5/5] 完成! 浏览器保持打开 5 秒后关闭...")
    import time
    time.sleep(5)
    executor.stop()
    print("Demo 结束.")


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: 验证 demo 可以导入**

Run: `python -c "import sys; sys.path.insert(0, 'ai-playwright'); from demo.login_demo import main; print('OK')"`
Expected: OK

---

### Task 7: 环境变量配置

**Files:**
- Create: `ai-playwright/.env.example`

- [ ] **Step 1: 创建 .env.example**

```
DEEPSEEK_API_KEY=your_deepseek_api_key_here
```

- [ ] **Step 2: 确认项目完整可导入**

Run: `cd ai-playwright && python -c "from ai_playwright import AIPlaywrightAgent, CodeExecutor, ScriptGenerator; print('All imports OK')"`
Expected: All imports OK
```
