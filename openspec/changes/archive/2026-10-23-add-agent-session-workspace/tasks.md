# Context

当前 `add-agent-session-workspace` 已完成原定 19 项任务，但 workspace 集成令 Agent 创建逻辑分散到了 `core/aicore/agent/factory.py` 与 `core/aicore/workspace`。此前 workspace adapter 曾调用底层 Agent factory，造成多个创建入口；本次已删除该无用 adapter 并将 LocalWorkspace 归入 AICore workspace capability。

本追加范围要求 Agent runtime 只能由 `boagent.core.aicore.agent` 创建。Workspace 仅提供 framework capability（React tools、Planning filesystem middleware/backend），execution 负责创建每轮 workspace 并把能力交给 Agent Creator。Planning 的受限 filesystem 工具必须同时适用于主 Agent 和 DeepAgents 默认 `general-purpose` subagent，且不能暴露 `delete` / `execute`。

# Changes

- [x] 6.1 将 `workspace/adapters.py` 改为只构造/返回 React tools 与 Planning middleware/backend，不调用 LangChain 或 DeepAgents Agent factory；移除 `create_react_runtime` 与 `create_planning_runtime`。
- [x] 6.2 收敛 `factory.py`：React/Planning Creator 无论有无 workspace，都直接在 `core/aicore/agent` 调用各自底层 factory；workspace 能力只在此处被合入创建参数。Planning 通过同名 `FilesystemMiddleware` 替换 DeepAgents 默认 middleware，默认 general-purpose subagent 使用同一受限能力；无法约束的预编译 subagent 在 workspace 启用时 fail closed，声明式 subagent 必须得到同一 allowlist。
- [x] 6.3 增加回归测试，证明 workspace adapter 不创建 Agent，AgentFactory 是唯一框架创建调用点；验证 React 工具合并、Planning 主 Agent/默认 subagent（以及支持的声明式 subagent）只暴露 `ls/read_file/write_file/edit_file/glob/grep`，不存在 `delete` / `execute`，并验证无 workspace 时原有透传语义不变。
- [x] 6.4 更新 `core/aicore/aicore.md` 与 workspace 设计文档，明确唯一 Agent 创建边界及 Planning middleware 覆盖行为。
- [x] 6.5 运行 Agent factory、workspace、execution targeted tests、完整非 integration suite 和 backend import check；修复回归。

# Verification

- 静态搜索确认 `create_agent` / `create_deep_agent` 的 BoAgent 调用只出现在 `backend/boagent/core/aicore/agent/factory.py`；workspace package 中不存在 Agent runtime factory。
- 运行 `backend/.venv/bin/python -m pytest backend/tests/core/aicore/agent backend/tests/modules/execution/test_workspace.py backend/tests/modules/execution/test_assembler.py backend/tests/modules/execution/test_sse_router.py -q`。
- 运行 `backend/.venv/bin/python -m pytest backend/tests/ -m "not integration" -q`。
- 运行 `backend/.venv/bin/python scripts/check_imports.py`。
