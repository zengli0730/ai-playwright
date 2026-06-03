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
