## Why

BoAgent 的 AI Core 已有模型与工具适配能力，但 Agent 模块目前只返回没有实际创建行为的类型标识对象，无法在后续装配时用于构造 Agent。产品需要按 `react`、`planning` 等行为类型返回真正可调用的 Agent 工厂，由装配层传入模型、工具等参数创建对应 Agent。

## What Changes

- 将 Agent 创建入口改为按 `agent_type` 返回可调用的 Agent Creator。
- `react` 类型调用当前推荐的 `langchain.agents.create_agent` 工厂。
- `planning` 类型调用 DeepAgents 的 `create_deep_agent` 工厂，并加入/锁定 DeepAgents 依赖。
- 明确调用 Creator 时才创建 Agent 实例；Registry 不缓存实例，也不创建空壳类型对象。
- AICore 只负责类型到工厂映射和参数委托，不承担本次对话的执行、上下文、权限或持久化。
- 为 Creator 映射、参数透传、工厂错误、未知类型及实例隔离编写测试。

## Capabilities

### New Capabilities
- `aicore-agent`: 根据 Agent 行为类型返回真实可调用的 Agent 创建工厂，并在调用时构造对应框架 Agent。

### Modified Capabilities
- None.

## Impact

- 更新 `backend/boagent/core/aicore/agent/` API 与单元测试。
- 更新 `backend/boagent/core/aicore/__init__.py` 和 `backend/boagent/core/aicore/aicore.md`。
- `backend/pyproject.toml` 与 `backend/uv.lock` 增加兼容当前 LangChain/LangGraph 的 DeepAgents 直接依赖。
- 不改变业务 HTTP API、数据库结构、会话或执行模块。