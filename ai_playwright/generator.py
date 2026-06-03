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
