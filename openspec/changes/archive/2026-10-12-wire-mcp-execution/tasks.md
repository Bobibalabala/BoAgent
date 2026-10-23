## 1. spec.json 自包含 MCP config（D1）

- [x] 1.1 `AgentSpecStorage.save` 签名加 `mcps: list[dict[str, Any]] | None = None` 入参，对齐已有的 `tools` 入参
- [x] 1.2 `AgentSpecStorage._payload` 用传入的 `mcps` 替换 `agent_mcp_bindings(agent)`（裸绑定）；`mcps` 为空或 None 时写 `[]`
- [x] 1.3 `AgentService.acreate` 在调 `save` 前生成 `mcps = await self._mcp_snapshots(normalized_bindings)` 并传入
- [x] 1.4 `AgentService.aupdate` 在调 `save` 前生成 `mcps = await self._mcp_snapshots(normalized_bindings)` 并传入
- [x] 1.5 `_mcp_snapshots` 移除顶层 `auth_ref` 产出分支（凭据统一，见 D6）；保留 `config.auth_config` 复制（入库时已加密）
- [x] 1.6 `AgentSpecStorage.save_all` 启动重建路径补传 mcps（按 `agent_mcp_bindings` 生成快照）
- [x] 1.7 验证 draft spec.json 的 `mcps` 项与 published 同结构（mcp_id + allowed_tools + config）

## 2. 凭据统一为加密直接密文（D6）

- [x] 2.1 `AgentAssembler._mcp_auth` 简化：只从 `config.auth_config` 读 `token/api_key/secret/password` 密文并 `decrypt`，删除 `auth`/`auth_ref`/`auth_config.token_ref` 等引用分支
- [x] 2.2 `_mcp_auth` 遇到只有 `token_ref`/`api_key_ref` 时抛稳定配置错误（不当作密文解密）
- [x] 2.3 `_payload_from_snapshot` 确认不从 snapshot 读取/写入 `auth_ref`（spec.mcps 直接用 snapshot['mcps']）
- [x] 2.4 新增测试：draft/published spec.json 不含明文凭据、不含 `auth_ref`

## 3. 执行层接异步装配（接线）

- [x] 3.1 `router._stream_response.events()` 中 `turn_service.assemble(spec)` → `await turn_service.aassemble(spec)`
- [x] 3.2 在 turn 执行的 `finally` 块补 `await assembly.aclose()`，覆盖正常完成、异常、取消路径
- [x] 3.3 确认 `AgentAssembly.aclose` 在 `mcp_runtimes=()` 时为 no-op，无 MCP 的 Agent 不受影响
- [x] 3.4 确认 `aassemble` 在 `mcps` 为空时走同步 `assemble` 快路径，行为不变
- [x] 3.5 移除/调整同步 `assemble` 中 `if spec.get('mcps') or spec.get('skills'): raise UnsupportedResourceError` 对 MCP 的拒绝（保留 skills 拒绝；MCP 改由 aassemble 处理，同步 assemble 不应再被 HTTP 路径直接调用处理 MCP）

## 4. TurnService 方法改名（D5）

- [x] 4.1 `TurnService.stream` → `astream`，更新内部实现调用点
- [x] 4.2 `TurnService.invoke` → `ainvoke`，更新内部实现调用点
- [x] 4.3 保留 `assemble`（同步、无 MCP 模型/工具构造），确认被 `aassemble` 复用
- [x] 4.4 全仓搜索调用 `.stream(`/`.invoke(` 的旧调用方，更新为 `astream`/`ainvoke`（确认无生产调用方，仅测试可能引用）

## 5. 发布时真 discovery 校验（D2）

- [x] 5.1 `AgentService.apublish` 在 `_mcp_snapshots` 后、写发布记录前加 MCP discovery 校验
- [x] 5.2 逐 MCP：用快照 config + 解密 auth 建 `MCPRuntime`（`MCPFactory.create`）
- [x] 5.3 `aget_tool_catalog()` 拿原始工具名集合
- [x] 5.4 若 `allowed_tools` 是具体名：校验每个名 ∈ catalog，缺失抛 `ConflictError`
- [x] 5.5 收集所有 `{tool_namespace}_{原名}` 暴露名，跨 MCP 检测重复，重复抛 `ConflictError`（码 40934）
- [x] 5.6 校验 `finally` 关闭所有建连的 runtime
- [x] 5.7 校验失败确认不写发布记录、不改 `published_version`、不改 published spec
- [x] 5.8 复用 `_validate_mcp_bindings` 既有 namespace 重复检测逻辑，避免重复实现

## 6. publish 路由补装饰器

- [x] 6.1 `agents/presentation/router.py` 的 `publish_agent` 补 `@router.post('/{agent_id}/publish')` 装饰器
- [x] 6.2 确认 `POST /api/v1/agents/{agent_id}/publish` HTTP 可达
- [x] 6.3 对齐 `docs/modules/agents/api.md` 已声明的路由表

## 7. 回滚恢复 MCP 绑定

- [x] 7.1 `AgentService.arollback` 字段白名单加入 `mcp_bindings`、`mcp_ids`
- [x] 7.2 从 `snapshot.get('mcp_bindings')` 恢复 `mcp_bindings`，`mcp_ids` 由 bindings 派生
- [x] 7.3 恢复后重写 draft spec 时按恢复的 bindings 生成完整 mcps config（调 `save` 传 mcps）
- [x] 7.4 测试：回滚到绑定 MCP 的历史版本后，草稿 mcp_bindings 与 draft spec.mcps 均正确恢复

## 8. 测试

- [x] 8.1 执行层：spec.mcps 非空时 `aassemble` 物化工具、按 allowed_tools 筛选、namespace 改名（用 FakeAdapter，对齐 `test_mcp.py` 风格）
- [x] 8.2 执行层：白名单工具被下线 → `MCPToolSelectionError` → turn.failed，错误脱敏（D3）
- [x] 8.3 执行层：turn 正常完成/异常时 `assembly.aclose` 被调用（用 FakeAdapter 计数 closed）
- [x] 8.4 draft spec：保存 Agent 后 spec.json.mcps 含完整 config、不含 mcp_id-only 裸绑定
- [x] 8.5 draft/published spec.mcps 同结构（D1 一致性）
- [x] 8.6 发布校验：具体白名单工具缺失 → 发布失败，不改 published_version
- [x] 8.7 发布校验：namespace 后暴露名跨 MCP 重复 → 发布失败
- [x] 8.8 发布校验：`token_ref`/`api_key_ref` 引用形态 → 发布失败（D6）
- [x] 8.9 publish 路由：`POST /agents/{id}/publish` 可达并返回版本详情
- [x] 8.10 回滚：恢复 mcp_bindings 后 draft spec.mcps 含完整 config
- [x] 8.11 改名：`TurnService.astream`/`ainvoke` 存在且 `stream`/`invoke` 旧名不再被引用
- [x] 8.12 无 MCP 的 Agent：debug/stream 两条路径行为不变（回归）

## 9. 文档与检查

- [x] 9.1 `docs/modules/agents/api.md`：确认 publish 路由、MCP 绑定/发布/运行边界描述与实现对齐
- [x] 9.2 `docs/modules/agents/tables.md`：确认 `mcp_bindings` 字段说明与 spec.mcps 自包含语义
- [x] 9.3 `docs/modules/mcp/api.md`：确认"执行期只从 published spec 构造短生命周期 MCP Runtime"与 draft 同标准表述
- [x] 9.4 运行 `python3 scripts/check_imports.py`（预期退出码 0）
- [x] 9.5 运行 `python -m pytest tests/ -m "not integration" -v --tb=short`，确认通过
