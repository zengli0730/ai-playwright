"""
AI + Playwright 命令行工具

AI 先打开浏览器探索页面，找到真实元素后再生成最优脚本。

用法:
  python -m ai_playwright "登录 http://192.168.92.12:8082/ 使用admin/111111" -o ./my-scripts
  python -m ai_playwright "打开百度搜索Python" -o ./output
"""
import argparse
import sys
import os
from .agent import AIPlaywrightAgent
from .explorer import AIExplorer
from .generator import ScriptGenerator


def _split_task(task: str) -> list[str]:
    """将自然语言任务按关键词拆分为顺序步骤。"""
    import re
    keywords = ["打开", "跳转", "输入", "填写", "点击", "选择", "等待", "验证", "检查", "断言"]

    # 用关键词分割
    pattern = "|".join(keywords)
    parts = re.split(f"(?=(?:{pattern}))", task)
    steps = [p.strip() for p in parts if p.strip()]

    if len(steps) <= 1:
        # 尝试按逗号、然后、之后分割
        steps = [s.strip() for s in re.split(r"[，,;；然后之后]", task) if s.strip()]

    return steps if steps else [task]


def main():
    parser = argparse.ArgumentParser(
        description="AI + Playwright: 先打开浏览器探索页面找元素 → 再生成最优脚本",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python -m ai_playwright "打开 http://192.168.92.12:8082/ 点击登录 输入admin/111111 验证登录"
  python -m ai_playwright "打开百度 搜索Python 验证有结果"
  python -m ai_playwright -f task.txt -o ./scripts/
        """,
    )
    parser.add_argument("task", nargs="?", help="自然语言描述的任务")
    parser.add_argument("-f", "--file", help="从文件读取任务描述")
    parser.add_argument("-o", "--output", default="generated_scripts", help="脚本输出目录")
    parser.add_argument("--headless", action="store_true", help="无头模式")

    args = parser.parse_args()

    task = args.task
    if args.file:
        with open(args.file, "r", encoding="utf-8") as f:
            task = f.read().strip()
    if not task:
        print("错误: 请提供自然语言任务描述，或使用 -f 指定文件")
        sys.exit(1)

    print(f"任务: {task}")
    print("=" * 55)

    try:
        agent = AIPlaywrightAgent()
    except ValueError as e:
        print(f"错误: {e}")
        sys.exit(1)

    # 按关键词拆分步骤
    steps = _split_task(task)
    print(f"\n拆解为 {len(steps)} 个步骤:")
    for i, s in enumerate(steps):
        print(f"  {i+1}. {s}")

    # 启动 AI 探索器
    print(f"\n启动浏览器，AI 开始探索页面...")
    explorer = AIExplorer(agent, headless=args.headless)
    explorer.start()

    try:
        all_code = []

        for i, step in enumerate(steps):
            print(f"\n{'─' * 45}")
            print(f"步骤 {i+1}/{len(steps)}: {step[:80]}")

            # 获取快照
            snapshot = explorer.explorer.snapshot()
            print(f"  页面快照 ({len(snapshot)} 字符)")

            code = explorer.run_task(step)
            if code:
                all_code.append(code)
            else:
                print(f"  [失败] AI 无法完成此步骤")
                break

        if all_code:
            final_code = "\n".join(all_code)
            print(f"\n{'=' * 55}")
            print(f"最终生成的最优脚本:")
            print(final_code)
            print("=" * 55)

            script_path = ScriptGenerator.generate(
                code=final_code,
                instruction=task,
                output_dir=args.output,
            )
            print(f"\n脚本已保存: {os.path.abspath(script_path)}")
            print(f"运行: python {script_path}")
        else:
            print("\n未能生成有效脚本")

    finally:
        explorer.stop()


if __name__ == "__main__":
    main()
