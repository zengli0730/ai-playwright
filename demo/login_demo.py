"""
Demo: AI + Playwright 自然语言自动化登录验证

流程: 打开页面 → 登录 → 验证登录成功

两种模式:
  - AI 模式: 用自然语言描述步骤，DeepSeek 自动生成代码并执行
  - 直接模式: 使用预写的 Playwright 代码直接执行 (无需 API Key)

用法:
  # AI 模式 (需设置 DEEPSEEK_API_KEY)
  python demo/login_demo.py

  # 直接模式 (无需 API Key)
  python demo/login_demo.py --direct
"""
import sys
import os
import argparse

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ai_playwright import AIPlaywrightAgent, CodeExecutor, ScriptGenerator

TARGET_URL = "http://192.168.92.12:8082/"
USERNAME = "admin"
PASSWORD = "111111"


def get_page_hints(page) -> str:
    """收集页面关键元素信息，帮助 AI 写出准确的选择器。"""
    hints = []
    try:
        buttons = page.locator("button:visible").all()
        texts = [f"'{b.inner_text()}'" for b in buttons[:8]]
        hints.append(f"按钮: [{', '.join(texts)}]")
    except Exception:
        pass
    try:
        inputs = page.locator("input:visible").all()
        info = []
        for inp in inputs[:5]:
            name = inp.get_attribute("name") or ""
            placeholder = inp.get_attribute("placeholder") or ""
            id_ = inp.get_attribute("id") or ""
            info.append(f"name='{name}' id='{id_}' placeholder='{placeholder}'")
        hints.append(f"输入框: [{', '.join(info)}]")
    except Exception:
        pass
    try:
        headings = page.locator("h1:visible,h2:visible,h3:visible,h4:visible,h5:visible").all()
        h_texts = [f"'{h.inner_text()}'" for h in headings[:5]]
        hints.append(f"标题: [{', '.join(h_texts)}]")
    except Exception:
        pass
    return "\n".join(hints) if hints else "未能获取页面结构信息"


def run_ai_mode(executor: CodeExecutor):
    """AI 驱动模式：纯自然语言 → AI 一次生成最优代码 → 执行"""
    print("\n[AI 模式] DeepSeek 根据自然语言 + 页面结构一次性生成最优代码\n")

    try:
        agent = AIPlaywrightAgent()
    except ValueError as e:
        print(f"  错误: {e}")
        print("  提示: 设置环境变量 DEEPSEEK_API_KEY 或使用 --direct 模式")
        return False

    tasks = [
        f"打开网页 {TARGET_URL}，等待页面加载完成",
        f"点击页面上文字为'登录'的按钮，在弹出的对话框中找到两个输入框，分别输入 {USERNAME} 和 {PASSWORD}，然后点击对话框中的'登录'按钮",
        "验证登录成功：检查页面上是否出现了文字为 'admin' 的按钮",
    ]

    for i, task in enumerate(tasks):
        print(f"\n{'─' * 50}")
        print(f"[步骤 {i+1}/{len(tasks)}] {task}")

        state = executor.get_page_state()
        page_hints = get_page_hints(executor.page)
        agent.update_page_state(url=state["url"], title=state["title"])

        response = agent.run(task, page_hints=page_hints)

        if not response["code"]:
            print(f"  失败: AI 未生成代码")
            return False

        print(f"  生成代码:")
        for line in response["code"].strip().split("\n"):
            print(f"    {line}")

        result = executor.execute(response["code"])
        if result["success"]:
            print(f"  [OK] 执行成功")
        else:
            print(f"  [FAIL] 执行失败: {result['error'][:200]}")
            executor.screenshot("demo_error_screenshot.png")
            return False

    return True


def run_direct_mode(executor: CodeExecutor):
    """直接模式：使用预写的 Playwright 代码，无需 AI"""
    print("\n[直接模式] 使用预写 Playwright 代码执行\n")

    page = executor.page

    # 步骤 1: 打开页面
    print(f"[步骤 1/4] 打开 {TARGET_URL}")
    page.goto(TARGET_URL)
    page.wait_for_load_state("networkidle")
    print(f"  当前页面: {page.title()}")
    executor.screenshot("demo_step1_page_loaded.png")

    # 步骤 2: 点击登录按钮，打开登录对话框
    print(f"\n[步骤 2/4] 点击登录按钮，弹出登录对话框")
    page.locator("button:has-text('登录')").first.click()
    page.wait_for_selector("h4:has-text('用户登录')", timeout=3000)
    modal = page.locator("h4:has-text('用户登录')").locator("..").locator("..")
    print(f"  对话框已打开")

    # 步骤 3: 在对话框中填写用户名密码并登录
    print(f"\n[步骤 3/4] 输入 {USERNAME}/{PASSWORD} 并登录")
    textboxes = modal.locator("input")
    textboxes.nth(0).fill(USERNAME)
    textboxes.nth(1).fill(PASSWORD)
    modal.locator("button:has-text('登录')").click()
    page.wait_for_timeout(1000)
    executor.screenshot("demo_step3_after_login.png")

    # 步骤 4: 验证登录成功 — 按钮从 "登录" 变成 "admin"
    print(f"\n[步骤 4/4] 验证登录成功")
    try:
        admin_btn = page.locator("button:has-text('admin')")
        admin_btn.wait_for(state="visible", timeout=5000)
        print(f"  登录成功! 登录按钮已变为 '{admin_btn.inner_text()}'")
        return True
    except Exception:
        print(f"  验证失败: 未找到 'admin' 按钮")
        executor.screenshot("demo_step4_verify_failed.png")
        return False


def generate_standalone_script():
    """生成独立的 Playwright 测试脚本"""
    code = f"""# 打开页面
page.goto("{TARGET_URL}")
page.wait_for_load_state("networkidle")

# 点击登录按钮，弹出登录对话框
page.locator("button:has-text('登录')").first.click()
page.wait_for_selector("h4:has-text('用户登录')", timeout=3000)
modal = page.locator("h4:has-text('用户登录')").locator("..").locator("..")

# 在对话框中填写用户名和密码
textboxes = modal.locator("input")
textboxes.nth(0).fill("{USERNAME}")
textboxes.nth(1).fill("{PASSWORD}")
modal.locator("button:has-text('登录')").click()
page.wait_for_timeout(1000)

# 验证登录成功: 按钮从 "登录" 变成 "admin"
admin_btn = page.locator("button:has-text('admin')")
admin_btn.wait_for(state="visible", timeout=5000)
print(f"登录成功! 登录按钮已变为 '{{admin_btn.inner_text()}}'")
"""
    script_path = ScriptGenerator.generate(
        code=code,
        instruction=f"登录 {TARGET_URL} 并验证登录成功",
    )
    print(f"\n独立脚本已保存: {script_path}")


def main():
    parser = argparse.ArgumentParser(description="AI + Playwright 登录验证 Demo")
    parser.add_argument(
        "--direct",
        action="store_true",
        help="使用直接模式 (预写代码，无需 AI API Key)",
    )
    args = parser.parse_args()

    print("=" * 60)
    print("AI + Playwright 自然语言自动化测试 Demo")
    print("=" * 60)

    executor = CodeExecutor(headless=False, slow_mo=500)
    executor.start()

    try:
        if args.direct:
            success = run_direct_mode(executor)
        else:
            success = run_ai_mode(executor)

        if success:
            print("\n" + "=" * 60)
            print("Demo 执行成功!")
            print("=" * 60)
            generate_standalone_script()
        else:
            print("\nDemo 执行失败，请检查错误信息。")
    finally:
        import time
        print("\n浏览器将在 5 秒后关闭...")
        time.sleep(5)
        executor.stop()
        print("Demo 结束.")


if __name__ == "__main__":
    main()
