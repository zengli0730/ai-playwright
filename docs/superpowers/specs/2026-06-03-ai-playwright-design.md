# AI + Playwright 自然语言自动化测试工具 — 设计文档

**Date:** 2026-06-03
**Status:** Approved

## 概述

一个 Python 项目，用户用自然语言描述浏览器操作，AI (DeepSeek) 自动生成 Playwright 代码并执行或保存。支持两种模式：直接执行模式和代码生成模式。

## 架构

```
用户自然语言 → AI Agent (DeepSeek) → Playwright Python 代码 → 直接执行 / 保存文件
```

## 项目结构

```
ai-playwright/
├── ai_playwright/
│   ├── __init__.py
│   ├── agent.py          # AI Agent，与 DeepSeek 对话
│   ├── executor.py       # 直接执行生成的代码
│   ├── generator.py      # 生成 Playwright 脚本文件
│   └── prompts.py        # System Prompt 模板
├── demo/
│   └── login_demo.py     # Demo：登录验证
├── requirements.txt
└── README.md
```

## 模块设计

### agent.py — AI Agent
- 封装 DeepSeek API 调用（兼容 OpenAI SDK）
- 维护多轮对话上下文
- System prompt 指示 AI 生成 Playwright sync API 代码
- 每次调用返回代码块 + 自然语言解释

### executor.py — 直接执行模式
- 启动 Playwright Chromium 浏览器
- 将 AI 生成的代码在 browser/page 上下文中 exec
- 执行后收集页面状态（URL、标题）反馈给 AI

### generator.py — 代码生成模式
- 将 AI 生成的代码保存为独立 .py 脚本
- 自动添加 import、browser 生命周期管理

### prompts.py — Prompt 模板
- System prompt：定义 AI 为 Playwright 专家
- 规则：只使用同步 API、不重复启动浏览器等

## API 配置

- DeepSeek API endpoint: `https://api.deepseek.com`
- 使用 OpenAI Python SDK 兼容模式
- API Key 通过环境变量 `DEEPSEEK_API_KEY` 配置

## Demo

登录验证流程：
1. 打开 `http://192.168.92.12:8082/`
2. 填写用户名 `admin`，密码 `111111`
3. 点击登录
4. 验证登录成功（登录按钮文字变为 "admin"）
