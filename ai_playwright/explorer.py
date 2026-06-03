"""
AI 浏览器探索器 — 让 AI 实际操作浏览器，找到正确元素后再生成脚本。

流程:
1. AI 根据自然语言分析需要做什么
2. AI 通过 Playwright 操作浏览器，获取页面真实 DOM 结构
3. AI 尝试执行操作，失败则根据页面反馈自动修正
4. 全部成功后，输出经过验证的最优代码
"""
import traceback
from playwright.sync_api import sync_playwright, Page, Browser


class PageExplorer:
    """浏览器页面探索器 — 收集页面 DOM 信息供 AI 分析。"""

    def __init__(self, headless: bool = False, slow_mo: int = 200):
        self._headless = headless
        self._slow_mo = slow_mo
        self.playwright = None
        self.browser: Browser | None = None
        self.page: Page | None = None

    def start(self):
        self.playwright = sync_playwright().start()
        self.browser = self.playwright.chromium.launch(
            headless=self._headless,
            slow_mo=self._slow_mo,
        )
        self.page = self.browser.new_page()

    def stop(self):
        if self.page:
            self.page.close()
        if self.browser:
            self.browser.close()
        if self.playwright:
            self.playwright.stop()

    def snapshot(self) -> str:
        """获取页面的文本快照 — 关键元素信息供 AI 分析。"""
        if not self.page:
            return "浏览器未启动"

        lines = []
        lines.append(f"URL: {self.page.url}")
        lines.append(f"标题: {self.page.title()}")

        # 按钮
        try:
            buttons = self.page.locator("button:visible").all()
            if buttons:
                lines.append("--- 可见按钮 ---")
                for i, b in enumerate(buttons[:15]):
                    text = b.inner_text().strip()[:50]
                    cls = (b.get_attribute("class") or "")[:40]
                    lines.append(f"  [{i}] text='{text}' class='{cls}'")
        except Exception:
            pass

        # 输入框
        try:
            inputs = self.page.locator("input:visible").all()
            if inputs:
                lines.append("--- 可见输入框 ---")
                for i, inp in enumerate(inputs[:10]):
                    name = inp.get_attribute("name") or ""
                    placeholder = inp.get_attribute("placeholder") or ""
                    id_ = inp.get_attribute("id") or ""
                    type_ = inp.get_attribute("type") or "text"
                    lines.append(f"  [{i}] type={type_} name='{name}' id='{id_}' placeholder='{placeholder}'")
        except Exception:
            pass

        # 标题
        try:
            headings = self.page.locator("h1:visible,h2:visible,h3:visible,h4:visible,h5:visible").all()
            if headings:
                lines.append("--- 可见标题 ---")
                for h in headings[:8]:
                    lines.append(f"  tag={h.evaluate('el => el.tagName')} text='{h.inner_text().strip()[:60]}'")
        except Exception:
            pass

        # 链接
        try:
            links = self.page.locator("a:visible").all()
            if links:
                lines.append("--- 可见链接 ---")
                for a in links[:10]:
                    text = a.inner_text().strip()[:50]
                    href = (a.get_attribute("href") or "")[:60]
                    if text:
                        lines.append(f"  text='{text}' href='{href}'")
        except Exception:
            pass

        # 弹窗/模态框
        try:
            modals = self.page.locator("[role=dialog]:visible, .modal:visible, .modal-dialog:visible").all()
            if modals:
                lines.append("--- 弹窗/对话框 ---")
                for m in modals[:3]:
                    text = m.inner_text().strip()[:200]
                    lines.append(f"  内容: {text}")
        except Exception:
            pass

        return "\n".join(lines)


class AIExplorer:
    """AI 驱动的浏览器探索器 — 让 AI 实际操作浏览器来发现正确元素。

    工作方式:
    1. 打开浏览器，获取页面快照
    2. 将快照发给 AI，AI 决定下一步操作
    3. 执行操作，收集结果，继续下一步
    4. 全部完成后，AI 输出经过验证的最优代码
    """

    def __init__(self, agent, headless: bool = False):
        self.agent = agent
        self.explorer = PageExplorer(headless=headless)
        self._verified_code: list[str] = []

    def start(self):
        self.explorer.start()

    def stop(self):
        self.explorer.stop()

    def run_task(self, task: str) -> str:
        """执行一个自然语言任务，AI 探索页面并找出正确操作。

        Returns:
            经过验证的 Playwright 代码
        """
        if not self.explorer.page:
            raise RuntimeError("浏览器未启动")

        snapshot = self.explorer.snapshot()
        self.agent.update_page_state(
            url=self.explorer.page.url,
            title=self.explorer.page.title(),
        )

        # 让 AI 根据真实页面结构生成代码
        prompt = f"""请根据当前页面的真实 DOM 结构，为以下任务生成 Playwright 代码。

任务: {task}

当前页面结构:
{snapshot}

重要规则:
- 只使用页面中实际存在的元素
- 按钮用文本匹配: page.locator("button:has-text('xxx')").first
- 输入框用索引: container.locator("input").nth(0)
- 弹窗用标题定位: page.locator("h4:has-text('xxx')").locator("..").locator("..")
- 不要猜测 CSS class"""

        response = self.agent.run(prompt, page_hints="")

        if response["code"]:
            print(f"    AI 生成: {response['code'][:120]}...")
            # 验证代码能否执行
            result = self._execute(response["code"])
            if result["success"]:
                self._verified_code.append(response["code"])
                return response["code"]
            else:
                print(f"    执行失败: {result['error'][:150]}")
                # 失败时让 AI 根据错误修正
                return self._retry_with_error(task, response["code"], result["error"])
        else:
            print(f"    AI 未生成代码: {response['explanation'][:100]}")
        return ""

    def _retry_with_error(self, task: str, failed_code: str, error: str) -> str:
        """代码执行失败后，让 AI 根据错误信息和最新页面状态修正。"""
        snapshot = self.explorer.snapshot()

        prompt = f"""代码执行失败了，请根据错误信息和当前页面状态修正代码。

原始任务: {task}

失败的代码:
```python
{failed_code}
```

错误信息:
{error}

当前页面状态:
{snapshot}

请修正代码。"""

        response = self.agent.run(prompt, page_hints="")
        if response["code"]:
            result = self._execute(response["code"])
            if result["success"]:
                self._verified_code.append(response["code"])
                return response["code"]
        return ""

    def _execute(self, code: str) -> dict:
        """执行代码，返回结果。"""
        if not self.explorer.page:
            return {"success": False, "error": "浏览器未启动"}

        local_vars = {"page": self.explorer.page, "browser": self.explorer.browser}
        try:
            exec(code, {"__builtins__": __builtins__}, local_vars)
            return {"success": True, "error": ""}
        except Exception as e:
            return {"success": False, "error": f"{e}\n{traceback.format_exc()}"}

    def get_verified_code(self) -> str:
        """获取经过验证的完整代码。"""
        return "\n\n".join(self._verified_code)
