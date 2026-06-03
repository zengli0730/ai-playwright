"""
Demo: AI + Playwright 自然语言自动化测试

演示两种使用模式:
  - AI 模式: 自然语言描述 → DeepSeek 自动生成代码并执行
  - 直接模式: 使用预写的 Playwright 代码直接执行 (无需 API Key)

用法:
  python demo/login_demo.py          # AI 模式 (需设置 DEEPSEEK_API_KEY)
  python demo/login_demo.py --direct # 直接模式

使用前请修改下方的 TARGET_URL / USERNAME / PASSWORD 以及页面选择器。
"""
import sys
import os
import argparse

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ai_playwright import AIPlaywrightAgent, CodeExecutor, ScriptGenerator

# ============================================================
# 配置区 — 根据你的实际页面修改
# ============================================================
TARGET_URL = "https://example.com/login"
USERNAME = "your_username"
PASSWORD = "your_password"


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
    """AI 模式: 自然语言 → AI 探索页面 → 生成最优代码 → 执行"""
    print("\n[AI 模式] DeepSeek 根据自然语言 + 页面结构一次性生成最优代码\n")

    try:
        agent = AIPlaywrightAgent()
    except ValueError as e:
        print(f"  错误: {e}")
        print("  提示: 设置环境变量 DEEPSEEK_API_KEY 或使用 --direct 模式")
        return False

    # 用自然语言描述你的测试场景
    tasks = [
        f"打开网页 {TARGET_URL}，等待页面加载完成",
        f"点击登录按钮，在表单中输入用户名 {USERNAME} 和密码 {PASSWORD}，提交登录",
        "验证登录成功：检查页面上是否出现了用户名或退出按钮",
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
    """直接模式: 使用预写的 Playwright 代码，不依赖 AI"""
    print("\n[直接模式] 使用预写 Playwright 代码执行\n")

    page = executor.page

    print(f"[步骤 1/3] 打开 {TARGET_URL}")
    page.goto(TARGET_URL)
    page.wait_for_load_state("networkidle")
    print(f"  当前页面: {page.title()}")

    print(f"\n[步骤 2/3] 填写表单并登录")
    # 根据你的实际页面修改以下选择器
    page.locator("input[name='username']").fill(USERNAME)
    page.locator("input[name='password']").fill(PASSWORD)
    page.locator("button[type='submit']").click()
    page.wait_for_load_state("networkidle")

    print(f"\n[步骤 3/3] 验证登录成功")
    # 根据你的实际页面修改验证逻辑
    try:
        page.wait_for_selector("text=Welcome", timeout=5000)
        print(f"  登录成功!")
        return True
    except Exception:
        print(f"  验证失败: 未找到登录成功标志")
        executor.screenshot("demo_verify_failed.png")
        return False


def generate_standalone_script():
    """生成独立可执行的 Playwright 脚本。"""
    code = f"""# 打开页面
page.goto("{TARGET_URL}")
page.wait_for_load_state("networkidle")

# 填写登录表单 (根据实际页面修改选择器)
page.locator("input[name='username']").fill("{USERNAME}")
page.locator("input[name='password']").fill("{PASSWORD}")
page.locator("button[type='submit']").click()
page.wait_for_load_state("networkidle")

# 验证登录成功
page.wait_for_selector("text=Welcome", timeout=5000)
print("登录成功!")
"""
    script_path = ScriptGenerator.generate(
        code=code,
        instruction=f"登录 {TARGET_URL} 并验证登录成功",
    )
    print(f"\n独立脚本已保存: {script_path}")


def main():
    parser = argparse.ArgumentParser(description="AI + Playwright 自动化测试 Demo")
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
        print("\n浏览器将在 3 秒后关闭...")
        time.sleep(3)
        executor.stop()
        print("Demo 结束.")


if __name__ == "__main__":
    main()
