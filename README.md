# BoAgent

从 BoAgents 重构而来的 AI Agent 管理平台。

目标：创建、配置、调试并运行定制化 Agent。当前采用模块化单体架构，后端和前端的基础闭环已经落地，后续能力按 [docs/roadmap.md](docs/roadmap.md) 逐步扩展。

旧仓库 `/Users/yangbo/Desktop/BoAgents` 只作对照，本仓库是新实现。

## 产品一句话

让人配好一个 Agent，然后和它聊天。聊天过程中能调模型、工具、MCP、技能，并能记住一些东西。

## 三个生命周期

| 阶段 | 做什么 | 业务核 |
|------|--------|--------|
| 配置期 | 登记模型/工具/MCP/技能，绑定到 Agent，发布 | Agent 定义 |
| 对话期 | 开会话、跑一轮、流式输出 | 一轮执行 |
| 事后 | 提取记忆、写日志、级联清理 | 记忆提取 |

业务与耦合见 [docs/business.md](docs/business.md)。技术选型见 [docs/stack.md](docs/stack.md)。架构见 [docs/architecture.md](docs/architecture.md)。后续功能顺序见 [docs/roadmap.md](docs/roadmap.md)。模块表与 API 见 `docs/modules/<模块名>/`。

AI 开发约定（Claude Code 与 Cursor 正文相同）：[CLAUDE.md](CLAUDE.md)、[AGENTS.md](AGENTS.md)、[`.cursor/rules/boagent.mdc`](.cursor/rules/boagent.mdc)。改一处须改三处。

## 当前状态

已完成的主要能力：

- 用户注册、登录、JWT 鉴权和基础角色；
- 模型目录管理、模型探测、启用/禁用和复制；
- Agent 创建、编辑、调试、启用/禁用和归档；
- Agent 发布版本、版本历史和回滚；
- Agent turn 的 SSE 流式执行；
- 已发布 Agent 的 H5 对话和 API 调用示例。

当前仍在后续路线中的能力：

- 会话与消息持久化；
- 工具、MCP 和技能目录及运行时装配；
- 工作区、长期记忆和记忆检索；
- 完整运行记录、可观测性和平台运维；
- 分享链接、API Key 和嵌入式调用。
