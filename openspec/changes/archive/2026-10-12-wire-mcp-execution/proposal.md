## Why

MCP→Agent 的配置绑定层已完成，但执行层跑不通：HTTP 入口 `_stream_response` 调用同步 `assemble`，而同步装配第一件事就是拒绝 MCP 资源（`UnsupportedResourceError`）；正确实现的异步 `aassemble` 没有任何生产调用方，是死代码。结果是绑定 MCP 的 Agent 一发起 turn 立刻失败。此外 publish 路由未注册装饰器、arollback 不恢复 mcp_bindings，链路还有两处断裂。本次让"绑定 MCP 的 Agent 按白名单严格暴露工具"真正端到端跑通。

## What Changes

- **执行层接异步装配**：`_stream_response` 由同步 `assemble` 改为 `await aassemble`，并在 turn 结束的 `finally` 中调用 `assembly.aclose()` 关闭所有 MCP Runtime（覆盖正常与异常路径）。
- **turn 物化时做 discovery**：装配期用 `langchain.mcp.MCPAdapter` 的 `list_tools()` 把 Server 实时返回的工具物化为 LangChain `BaseTool`，再按 `allowed_tools` 白名单筛选并加 `tool_namespace_` 前缀。不额外做校验性探测，白名单有效性信任发布校验。
- **draft spec.json 自包含完整 MCP config**：draft 与 published 对齐——`mcps` 每项含完整可重建连接配置（transport/url/command/args/env/cwd/headers/timeout + `allowed_tools` + `tool_namespace`），不再是只有 `mcp_id` 的裸绑定。保存 Agent 时服务端读 `boagent_mcps` 生成，装配期只读 spec、不查库。
- **凭据统一为加密直接密文**：spec.json 的 `config.auth_config` 只存 Fernet 加密的直接凭据，删除 `auth_ref` 引用名分支；`_mcp_snapshots` 不再产出顶层 `auth_ref`；装配期 `_mcp_auth` 从 `config.auth_config` 解密。Fernet key 由 settings 持有、不随 spec 流转。
- **发布时真 discovery 校验**：`apublish` 逐 MCP 建连→`aget_tool_catalog`→校验具体白名单工具都存在→校验 `tool_namespace_原名` 跨 MCP 暴露名唯一；失败给稳定业务错误，不改当前 published 版本。
- **执行期工具下线硬失败**：白名单工具被 Server 下线时抛 `MCPToolSelectionError`→`turn.failed`，错误脱敏，不静默降级。
- **TurnService 方法改名**：`stream`→`astream`、`invoke`→`ainvoke`，对齐 `aassemble` 异步命名约定；不开发同步阻塞执行版；`assemble`（同步、无 MCP 的模型/工具构造）保留。
- **publish 路由补装饰器**：`publish_agent` 补 `@router.post('/{agent_id}/publish')`，使 `POST /api/v1/agents/{agent_id}/publish` 真正可达。
- **回滚恢复 MCP 绑定**：`arollback` 字段白名单加入 `mcp_bindings`/`mcp_ids`，回滚到绑定 MCP 的历史版本后草稿不丢绑定。
- 不绑 MCP 的 Agent 行为不变：`aassemble` 在 `mcps` 为空时走同步 `assemble` 快路径。

## Capabilities

### New Capabilities

无。本次改动全部落在已有 capability 上。

### Modified Capabilities

- `agent-execution`：执行层从"拒绝非空 mcps"改为"装配 MCP 工具并按 allowed_tools 暴露"；TurnService 异步方法改名；turn 结束关闭 MCP Runtime。
- `agent-runtime-spec`：`mcps` 项必须是自包含完整可重建连接配置（draft 与 published 同一标准），不再是只有 `mcp_id` 的裸绑定；MCP 凭据以加密密文存入 spec、不含明文。
- `agent-publishing-versioning`：publish 路由可达；rollback 恢复 mcp_bindings；移除"MCP 绑定 out of scope / 资源数组留空"的措辞。
- `aicore-mcp-runtime`：执行期凭据只接受 `config.auth_config` 加密密文并在建连前解密，不接受 `auth_ref` 引用名。
- `agent-tool-binding`：draft spec 存完整 MCP 连接快照（对齐 published）；发布时真 discovery 校验实现对齐既有规约声明。

## Impact

- **代码**：
  - `boagent/modules/execution/presentation/router.py`（`_stream_response` 接 `aassemble` + `finally` 关闭）
  - `boagent/modules/execution/application/turn_service.py`（`stream`/`invoke` 改名 `astream`/`ainvoke`）
  - `boagent/modules/execution/application/assembler.py`（`_mcp_auth` 简化、删 auth_ref 分支）
  - `boagent/modules/agents/infrastructure/spec_storage.py`（`save` 加 `mcps` 入参、`_payload` 用完整 mcps、`_payload_from_snapshot` 去 auth_ref）
  - `boagent/modules/agents/application/service.py`（`acreate/aupdate` 生成 mcp 快照传 `save`；`apublish` 加 discovery 校验；`arollback` 补 mcp_bindings）
  - `boagent/modules/agents/presentation/router.py`（补 publish 装饰器）
- **API**：`POST /api/v1/agents/{agent_id}/publish` 从不可达变为可达（与文档一致）；其余路由行为不变。
- **spec.json 文件**：draft `spec.json` 的 `mcps` 项结构变化（裸绑定→完整 config），published 不变。存量 draft spec 在下次保存时自动迁移为新结构。
- **文档**：`docs/modules/agents/api.md`、`docs/modules/agents/tables.md`、`docs/modules/mcp/api.md` 同步更新。
- **测试**：执行层 MCP 装配/筛选/关闭、draft spec 自包含、发布 discovery 校验、回滚恢复绑定、publish 路由可达。
