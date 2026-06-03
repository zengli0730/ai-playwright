# AI + Playwright — 自然语言驱动的浏览器自动化

用自然语言描述操作，AI 自动打开浏览器探索页面、找到真实元素、生成并验证最优 Playwright 脚本。

## 工作流程

```
自然语言任务 → AI 拆解步骤 → 打开浏览器探索页面 → 找到真实 DOM 元素
→ 生成代码并验证执行 → 输出经过验证的最优脚本
```

AI 不会"盲猜"选择器 — 它实际操作浏览器，从页面快照中看到真实的按钮、输入框、弹窗，然后用可靠的选择器生成代码。

## 安装

```bash
# 1. 克隆项目
git clone <repo-url>
cd ai-playwright

# 2. 创建虚拟环境
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# .venv\Scripts\activate   # Windows

# 3. 安装依赖
pip install -r requirements.txt

# 4. 安装 Chromium 浏览器
python -m playwright install chromium

# 5. 配置 API Key
cp .env.example .env
# 编辑 .env，填入你的 DeepSeek API Key
```

## 快速开始

### CLI 模式 (推荐)

```bash
# 一条命令：自然语言 → 浏览器探索 → 最优脚本
python -m ai_playwright "打开 https://example.com 点击登录 输入admin和123456 验证登录成功" -o ./my_scripts

# 从文件读取
python -m ai_playwright -f task.txt -o ./output

# 无头模式
python -m ai_playwright "搜索Python" --headless
```

### Python API

```python
from ai_playwright import AIPlaywrightAgent, CodeExecutor, ScriptGenerator

# 模式 1: AI 生成并执行 (有浏览器上下文)
agent = AIPlaywrightAgent()
executor = CodeExecutor()
executor.start()

response = agent.run("点击登录按钮")
executor.execute(response["code"])
executor.stop()

# 模式 2: AI 生成独立脚本
agent = AIPlaywrightAgent()
response = agent.run("打开百度，搜索Python，验证有搜索结果")
ScriptGenerator.generate(response["code"], instruction="搜索Python")
# → 生成 generated_scripts/playwright_script_*.py
```

### Demo

```bash
# AI 模式 (需要 API Key)
python demo/login_demo.py

# 直接模式 (不需要 AI)
python demo/login_demo.py --direct
```

使用前请修改 `demo/login_demo.py` 中的 `TARGET_URL`、`USERNAME`、`PASSWORD` 和页面选择器。

## 项目结构

```
ai-playwright/
├── ai_playwright/
│   ├── __init__.py          # 包入口
│   ├── __main__.py          # python -m ai_playwright 入口
│   ├── cli.py               # 命令行工具
│   ├── agent.py             # DeepSeek AI Agent
│   ├── executor.py          # 代码执行器 (在浏览器中运行)
│   ├── explorer.py          # AI 浏览器探索器 (页面快照 + 元素发现)
│   ├── generator.py         # 脚本生成器 (输出独立 .py)
│   └── prompts.py           # AI System Prompt
├── demo/
│   └── login_demo.py        # 登录自动化 Demo
├── requirements.txt
├── .env.example             # API Key 配置模板
└── .gitignore
```

## 模块说明

| 模块 | 职责 |
|------|------|
| `agent.py` | 封装 DeepSeek API，将自然语言 + 页面信息转换为 Playwright 代码 |
| `executor.py` | 在 Playwright 浏览器中执行代码，返回执行结果和页面状态 |
| `explorer.py` | AI 浏览器探索器 — 获取页面 DOM 快照，让 AI 看到真实元素后再生成代码 |
| `generator.py` | 将代码片段保存为完整的独立 `.py` 脚本，可直接运行 |
| `cli.py` | 命令行入口 — 一条命令从自然语言到最优脚本 |

## AI 代码生成原则

AI 通过 System Prompt 被训练为生成最优代码：

- 文本选择器优先 (`button:has-text('登录')`) 而非猜测 CSS class
- 弹窗通过标题文本定位容器 (`h4:has-text('标题')`)
- 同一容器内的输入框用索引而非 name 属性
- 不写 try-except，让错误自然暴露
- 不写多余等待，不猜测框架类名

## 依赖

- Python >= 3.10
- [Playwright](https://playwright.dev/) — 浏览器自动化
- [DeepSeek API](https://platform.deepseek.com/) — AI 代码生成
- [python-dotenv](https://github.com/theskumar/python-dotenv) — 环境变量加载

## License

MIT
