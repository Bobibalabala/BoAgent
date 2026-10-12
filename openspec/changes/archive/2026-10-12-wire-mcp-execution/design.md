## Context

MCP→Agent 绑定层（`boagent_agents.mcp_bindings`、`boagent_mcps`、`MCPRuntime.aget_tools` 白名单筛选）已实现并归档于 `2026-10-12-mcp-management`。但执行层没接上：

- HTTP 入口 `_stream_response`（`router.py:157`）调用同步 `turn_service.assemble(spec)`；同步 `assemble` 第一行 `if spec.get('mcps') or spec.get('skills'): raise UnsupportedResourceError`，MCP 在此被拒。
- `AgentAssembler.aassemble`（`assembler.py:109`）已正确实现：逐 MCP 建 MCPRuntime、`aget_tools(allowed_tools)` 筛选、namespace 改名、`finally` 关连接。但它没有生产调用方——`TurnService.stream/invoke` 内部调了它，却没有任何 HTTP 入口调用这两个方法。
- `TurnService.stream/invoke` 是 `async def` 但命名不带 `a` 前缀，违反项目异步命名约定。
- publish 路由 `publish_agent`（`router.py:108`）缺 `@router.post` 装饰器，HTTP 不可达；与 `api.md` 文档及 `agent-publishing-versioning` 规约声明矛盾。
- `arollback`（`service.py:491`）字段白名单只含 8 个字段，不含 `mcp_bindings`/`mcp_ids`，回滚丢失 MCP 绑定。
- draft `spec.json` 的 `mcps` 项只写裸绑定 `{mcp_id, allowed_tools}`（`_payload` 用 `agent_mcp_bindings(agent)`），缺连接 config；published `spec.json` 已通过 `_mcp_snapshots` 写完整 config。两者不自包含标准不一致。
- 凭据：published spec 存加密直接凭据 + 可选顶层 `auth_ref` 引用名；执行期 `_mcp_auth` 对两者都 `decrypt`，而引用名非密文会抛错。靠"没人配 ref"绕过，是潜在 bug。

约束：FastAPI 全 async 栈；LangChain `MCPAdapter.list_tools()` 返回 LangChain `BaseTool`；spec.json 不含明文凭据（模型 api_key 已是密文，既有模式）；Fernet key 由 settings 持有。

## Goals / Non-Goals

**Goals:**
- 绑定 MCP 的 Agent 能真正在 debug（draft）和 stream（published）两条路径端到端运行。
- 严格按 `allowed_tools` 暴露工具：白名单外的工具 LLM 完全看不到。
- draft 与 published `spec.json` 的 `mcps` 项同为自包含完整连接配置，装配期不查 `boagent_mcps`。
- 凭据统一为加密直接密文一种形态，消除 auth_ref 死分支。
- 发布前真 discovery 校验，白名单工具缺失在发布时拦截，而非留到运行时 `turn.failed`。
- 修掉 publish 路由不可达与 rollback 丢绑定两个断点。

**Non-Goals:**
- 不重写 LangChain MCP 适配层；`MCPAdapter`/`list_tools`/`BaseTool` 转换沿用库代码。
- 不做进程级 MCP 工具缓存或连接池；每个 turn 建连→list_tools→关连，无状态。
- 不开发同步阻塞执行版 `stream`/`invoke`（FastAPI 事件循环内 `asyncio.run` 会 RuntimeError）。
- 不把工具目录（name/schema/description）冻结进 spec 以跳过 list_tools（解释B，本次不做；list_tools 是物化 LangChain Tool 对象的必要步骤）。
- 不改 MCP 管理侧（CRUD/discovery/SSRF）已实现的能力。
- 不改前端 MCP 选择器（已提交原始名、展示带前缀名）。

## Decisions

### D1：draft spec.json 自包含完整 MCP config
draft 与 published 对齐：`mcps` 每项是完整可重建连接配置。
- `AgentSpecStorage.save(agent, model, tools, mcps)` 加 `mcps` 入参（对齐已有的 `tools` 入参）。
- `_payload` 用传入的 mcps 替换 `agent_mcp_bindings(agent)`（裸绑定）。
- `acreate/aupdate` 调 `save` 前 `mcps = await self._mcp_snapshots(normalized_bindings)`——与 `apublish` 里那句一字不差，直接复用。
- published 路径 `_payload_from_snapshot` 不变（已用 `snapshot['mcps']`）。
- **为什么不在装配期按 mcp_id 查库**：spec.json 是自包含运行时单元；装配期查库会引入执行对业务 ORM 的耦合、且 draft 是可变态（连接改了要重新保存才反映，这是 draft 语义，可接受）。draft spec 改连接后需 Agent 重新保存刷新——与工具快照行为一致。

替代方案（装配期查 `boagent_mcps`）被否决：违反 spec.json 自包含原则，且让 `AgentAssembler` 依赖业务模块。

### D2：发布时真 discovery 校验
`apublish` 在 `_mcp_snapshots` 后、写发布记录前，对每个 MCP binding：
1. 用快照 config 建 `MCPRuntime`（`MCPFactory.create` + 执行期 auth 解密）。
2. `aget_tool_catalog()` 拿原始工具名集合。
3. 若 `allowed_tools` 是具体名：校验每个名 ∈ catalog，缺失则 `ConflictError`。
4. 收集所有 `{tool_namespace}_{原名}` 暴露名，跨 MCP 检测重复 → `ConflictError`（码 40934，复用 `_validate_mcp_bindings` 既有 namespace 重复码）。
5. `finally` 关闭所有建连的 runtime。
- 校验失败不改 `published_version`、不改 published spec（发布记录未写）。与既有"发布失败保留旧版本"语义一致。
- **为什么 turn 时不再重复校验**：发布已固化白名单有效性；turn 物化时 `aget_tools` 若遇工具下线会自然抛 `MCPToolSelectionError`（D3），无需重复探测。

### D3：执行期工具下线硬失败
白名单工具被 Server 下线 → `aget_tools` 内 `MCPToolSelectionError`（unknown tools）→ `aassemble` 转 `RuntimeConfigurationError` → turn 编码为 `turn.failed`，错误码稳定、脱敏（不泄 headers/凭据/堆栈）。不静默降级（白名单是契约）。

### D4：turn 物化时 list_tools，不额外做校验性探测
装配流程即 `aassemble` 现状：
```
for mcp in spec.mcps:
    config = _mcp_config(mcp)              # 从 spec config 构造 MCPConfig
    auth  = _mcp_auth(mcp)                 # 从 config.auth_config 解密
    runtime = MCPFactory().create(config, auth=auth)
    tools = await runtime.aget_tools(allowed_tools)   # list_tools + 筛选 + namespace
    mcp_tools.extend(tools)
assembly = assemble(plain_spec, extra_tools=mcp_tools)   # 复用同步 assemble 建模型/Agent
return AgentAssembly(..., mcp_runtimes=tuple(runtimes))
```
`list_tools` 由 `langchain.mcp.MCPAdapter` 提供（库代码），返回 `BaseTool`。`MCPRuntime` 只做三件平台策略：白名单筛选、`namespace_原名` 改名防跨 MCP 冲突、连接生命周期。不重写。
- `mcps` 为空时 `aassemble` 走 `assemble(spec)` 同步快路径，无 MCP 的 Agent 行为零变化。

### D5：TurnService 方法改名
- `stream` → `astream`、`invoke` → `ainvoke`，对齐 `aassemble`。
- 不开发同步阻塞版。
- `assemble`（同步、纯模型/工具构造、无 MCP）保留，被 `aassemble` 内部复用。
- 路由 `_stream_response` 不直接调 `astream/ainvoke`（它内联了 SSE 编码编排），改为调 `turn_service.aassemble(spec)` 拿 assembly，再自行 `assembly.runtime.astream(messages)`。

### D6：凭据统一为加密直接密文
- spec.json 的 `config.auth_config` 只存 Fernet 加密的 `{token,api_key,secret,password}` 之一（密文）。
- 删除顶层 `auth_ref` 引用名分支：`_mcp_snapshots` 不再产出 `snapshot['auth_ref']`；`_payload_from_snapshot`/`_payload` 不处理 auth_ref。
- `_mcp_auth` 简化：只从 `config.auth_config` 读密文并 `decrypt`，删 `auth_ref`/`auth_config.token_ref` 等引用分支。
- `_mcp_snapshots` 仍只复制 `auth_config`（入库时已加密），不产出明文。
- 加密前提：Fernet key 由 settings 持有、不随 spec 流转；密文落 `AI_DIR/agents/{id}/spec.json`，离 key 不可解。draft 与 published 同一套（模型 api_key 既有模式）。

### 接线：_stream_response 接 aassemble + finally 关闭
```python
# router.py _stream_response.events()
assembly = await turn_service.aassemble(spec)   # 原为 turn_service.assemble(spec)
try:
    yield ... turn.started ...
    async for event in assembly.runtime.astream(messages):
        yield ... 编码 ...
finally:
    await assembly.aclose()    # 关闭所有 MCPRuntime，覆盖异常路径
```
`aclose` 在 `AgentAssembly`（`runtime.py:22`）已实现，遍历 `mcp_runtimes` 反向关闭。无 MCP 时 `mcp_runtimes=()`，`aclose` 是 no-op。

### publish 路由补装饰器
`publish_agent`（`router.py:108`）补 `@router.post('/{agent_id}/publish')`，使其 HTTP 可达，对齐 `api.md` 与 `agent-publishing-versioning` 规约。

### rollback 恢复 mcp_bindings
`arollback`（`service.py:491`）字段白名单加入 `mcp_bindings`、`mcp_ids`。从历史 snapshot 恢复后，`mcp_bindings` 取 `snapshot.get('mcp_bindings')`，`mcp_ids` 由 bindings 派生。恢复后重置 status='draft' 并按当前 mcp_bindings 重写 draft spec（含完整 config）。

## Risks / Trade-offs

- **[draft spec MCP config 与 boagent_mcps 漂移]** draft spec 冻结保存时刻的连接配置；之后改 MCP 连接，draft 不自动跟，需 Agent 重新保存。→ 接受（draft 本就是可变态，工具快照同此语义）；文档写明。
- **[每个 turn 建连+list_tools 开销]** stdio MCP 每次启动子进程，远程 MCP 每次 HTTP 握手。高并发或 stdio MCP 多时 latency 明显。→ 本次接受无状态简单性；预留进程级缓存（解释B/连接池）作为后续优化，不在本次范围。
- **[发布 discovery 对 MCP Server 可用性敏感]** 发布时 Server 不可达 → 发布失败。→ 符合预期（发布前校验是契约）；错误脱敏，提示用户检查 MCP 连接。
- **[publish 路由从不可达变可达]** 历史上无任何调用能成功发布。→ 修复后需确认发布链路（快照、spec 写入、版本号）整体可用；已有 `test_service.py` 覆盖 `apublish` 逻辑。
- **[auth_ref 分支删除]** 若存量数据用了 auth_ref 形态的 MCP，删除分支后执行期会 `RuntimeConfigurationError`。→ 当前无人配 ref（现状靠此绕过）；迁移时若有 ref 数据需转成加密直接凭据。在 `_mcp_snapshots` 阶段若发现 `token_ref`/`api_key_ref` 存在则明确报错，引导用户重配。

## Migration Plan

1. 后端代码改动（装配接线、spec 自包含、凭据统一、发布校验、路由装饰器、回滚字段、改名）。
2. 存量 draft spec：下次 Agent 保存（create/update）时自动写为新结构（完整 mcps config）。无需批量迁移脚本——draft 是可重建态，启动时 `save_all` 重建。
3. 存量 published spec：已是完整 config 结构，无需迁移；auth_ref 若历史存在，下次重新发布会清除。
4. 数据库：无 schema 变更（`mcp_bindings` 列已存在）。
5. 回滚策略：改动均为应用层代码，回滚即还原代码；spec 文件可由 `save_all`/发布重建。
6. 文档同步：`docs/modules/agents/api.md`、`tables.md`、`docs/modules/mcp/api.md`。

## Open Questions

无。所有设计决策已在 explore 阶段与用户确认（D1–D6 + 凭据 + 接线 + 路由 + 回滚）。
