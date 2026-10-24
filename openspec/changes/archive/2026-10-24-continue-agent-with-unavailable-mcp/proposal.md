## Why

当前 Agent 装配会同步发现所有已绑定 MCP 的工具；任意一个远程 MCP 暂时不可达都会使整次装配失败，导致本可使用模型、内置工具和其它 MCP 的 Agent 完全无法运行。MCP 属于可选能力，其单点故障不应中断 Agent 的核心对话。

## What Changes

- 将远程 MCP 工具发现失败视为该 MCP 的可选能力不可用：记录诊断日志、跳过该 MCP，并继续装配 Agent。
- 保持配置错误、凭据解密错误以及 Agent/模型自身初始化错误的既有失败语义，不把所有装配异常一概吞掉。
- 为 MCP 离线、多个 MCP 中部分离线及无可用 MCP 工具时的 Agent 执行添加回归测试。

## Capabilities

### New Capabilities

无。

### Modified Capabilities

- `agent-execution`: Agent 绑定的 MCP 服务不可用时，Agent 仍须使用其余可用能力继续运行。

## Impact

- 影响 `backend/boagent/modules/execution/application/assembler.py` 中异步 MCP 装配及相邻测试。
- 更新 `openspec/specs/agent-execution/spec.md` 对应需求。
- 不改变 API、持久化格式或 MCP 服务配置方式。
