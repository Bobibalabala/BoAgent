# BoAgent

从 BoAgents 重构而来的 AI Agent 管理平台。

目标不变：创建、配置、调试并运行定制化 Agent。架构尚未定稿，先以业务与耦合为准。

旧仓库 `/Users/yangbo/Desktop/BoAgents` 只作对照，本仓库是新实现。

## 产品一句话

让人配好一个 Agent，然后和它聊天。聊天过程中能调模型、工具、MCP、技能，并能记住一些东西。

## 三个生命周期

| 阶段 | 做什么 | 业务核 |
|------|--------|--------|
| 配置期 | 登记模型/工具/MCP/技能，绑定到 Agent，发布 | Agent 定义 |
| 对话期 | 开会话、跑一轮、流式输出 | 一轮执行 |
| 事后 | 提取记忆、写日志、级联清理 | 记忆提取 |

业务与耦合见 [docs/business.md](docs/business.md)。技术选型见 [docs/stack.md](docs/stack.md)。架构见 [docs/architecture.md](docs/architecture.md)。模块表与 API 见 `docs/modules/<模块名>/`。

AI 开发约定（Claude Code 与 Cursor 正文相同）：[CLAUDE.md](CLAUDE.md)、[AGENTS.md](AGENTS.md)、[`.cursor/rules/boagent.mdc`](.cursor/rules/boagent.mdc)。改一处须改三处。

## 状态

已梳理业务；架构文档已清空，待重设计。尚未迁代码。
