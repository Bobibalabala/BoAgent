## Context

`AgentAssembler.aassemble()` 当前逐个创建 MCP runtime 并立即调用 `aget_tools()`。MCP 连接或工具发现异常会退出整个装配流程，关闭此前创建的 runtime 后把异常包装成 `RuntimeConfigurationError`，因此依赖于无关 MCP 的整个 Agent turn 失败。需求是让 MCP 作为可选工具源隔离故障，同时不掩盖无效 Agent 配置和模型初始化错误。

## Goals / Non-Goals

**Goals:**
- 单个 MCP 连接/发现失败时记录可诊断日志，跳过其工具并继续装配 Agent。
- 其他可用 MCP、内置/HTTP 工具和模型照常参与 Agent 构建。
- 只在本次执行的 MCP 工具不可用，不修改配置、不做跨请求缓存或自动重试。

**Non-Goals:**
- 改变 MCP 配置验证、鉴权解密错误或 Agent Creator 的异常语义。
- 增加 MCP 健康检查 API、重试策略、熔断器或前端状态展示。

## Decisions

- 将错误隔离边界放在 execution 的 `aassemble()`，即对每个 MCP 的 runtime 创建和工具发现分别处理；捕获 MCP 连接/发现异常后关闭该 runtime、写出带 MCP 标识的 warning，并继续循环。这样业务编排层负责决定资源可选性，AICore MCP runtime 仍保留严格的错误反馈。
- 捕获已知 MCP 运行期错误及适配器可能抛出的普通连接/协议异常，但不捕获 `BaseException`。MCP 配置解析和凭据解密在被隔离的连接/发现区间之外，仍保持失败。
- 成功发现的 runtime 继续附着到 `AgentAssembly` 并在 turn 结束时关闭；失败的 runtime 在装配阶段立即关闭。即使所有 MCP 均离线，也继续创建只带剩余工具的 Agent。
- 为每个 MCP 独立隔离，避免第一个离线 MCP 屏蔽后续健康 MCP。

## Risks / Trade-offs

- [MCP 故障时对应工具从本轮 Agent 工具集消失，模型可能无法完成依赖这些工具的任务] → 保留可用工具并记录 MCP ID 与异常的脱敏诊断信息；Agent 本身仍可正常对话。
- [捕获过宽会隐藏编程错误] → 将 try/except 限定在 MCP runtime 创建及工具发现路径，配置解析、认证解密及 Agent 创建仍使用现有失败路径。

## Migration Plan

无需数据或配置迁移。部署新代码后，离线 MCP 自动按可选能力跳过；回滚仅恢复原有全有或全无装配行为。

## Open Questions

无。
