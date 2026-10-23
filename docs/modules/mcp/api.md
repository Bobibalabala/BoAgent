# MCP 管理 API

所有接口使用统一响应 envelope，并要求登录；写入和 STDIO 配置要求管理员角色。资源路径为 `/api/v1/mcps`。

MCP 工具目录不持久化。管理页面、Agent 编辑器、发布和执行边界按需实时 discovery；`latest_discovery`（如保存）只是脱敏展示摘要，不是授权依据。业务模块只保存可重建连接配置，不保存 FastMCP Client、MCPAdapter 或 LangChain 工具实例。

## CRUD 与生命周期

- `GET /api/v1/mcps?keyword=&page=1&page_size=50`：返回未删除 MCP 的安全列表。
- `POST /api/v1/mcps`：创建连接配置。`transport` 为 `sse`、`streamable_http` 或 `stdio`；远程使用 `url`，STDIO 使用 `command`/`args`/`env`/`cwd`。缺省 `tool_namespace` 自动生成 `code_<8位无中划线字符串>`。
- `GET /api/v1/mcps/{mcp_id}`：返回详情，凭据仅返回 `credential_configured` 和掩码值。
- `PATCH /api/v1/mcps/{mcp_id}`：部分更新并重新校验传输字段、namespace、SSRF 和 STDIO policy。
- `DELETE /api/v1/mcps/{mcp_id}`：软删除；后续详情、探测和绑定均按不存在处理。
- `POST /api/v1/mcps/{mcp_id}/enable`、`/disable`：启停。
- `POST /api/v1/mcps/{mcp_id}/discover`：连接当前启用 MCP 并实时发现工具。

创建/更新请求示例：

```json
{
  "name": "Docs MCP",
  "description": "documentation server",
  "transport": "streamable_http",
  "url": "https://mcp.example.com/mcp",
  "headers": {"Authorization": "[configured]"},
  "auth_config": {"type": "credential_ref", "ref": "cred_docs"},
  "timeout": 30,
  "enabled": true
}
```

远程传输只能填写 URL/headers，STDIO 只能填写 command/args/env/cwd；远程 URL 必须通过 SSRF 校验并默认校验证书，STDIO 命令受 allowlist 和管理员策略限制。认证值用加密字段或 reference 保存，API、日志和快照只返回配置状态，不能返回明文。

## Discovery 响应

成功的 `data` 包含 `mcp_id`、`tools`、`duration_ms` 和可选安全 `server_info`：

```json
{"mcp_id":"mcp.x","tools":[{"name":"search","description":"...","input_schema":{"type":"object"}}],"duration_ms":84}
```

`name` 始终是 MCP Server 原始名称，不能含 namespace 前缀。工具数量、描述和 schema 总大小受服务端上限限制。连接超时、下游错误、非法响应统一为稳定的 discovery 错误，不包含堆栈、认证头、密文或远程响应原文，也不写入工具目录表；最多更新 MCP 行上的脱敏 `latest_discovery` 摘要。

## Agent 绑定、发布与运行

Agent 绑定保存 `{mcp_id, allowed_tools}`，其中具体值是原始工具名；`["*"]` 表示当前 discovery 的全部工具，空列表表示不暴露工具，通配符不能和具体名称混用。编辑器只展示原始名称，不提交 namespace 前缀。发布前必须重新 discovery，校验 MCP 存在、启用、具体白名单仍存在和 namespace 后最终名称唯一；发布快照冻结可重建连接配置、namespace 和白名单语义，凭据只存加密直接密文（`config.auth_config`），不存明文凭据、`auth_ref` 引用名或运行时对象。draft 与 published `spec.json` 的 `mcps` 项同为自包含完整连接配置，装配期只读 spec、不查 `boagent_mcps`。

执行期只从 spec（debug 读 draft、stream 读 published）构造短生命周期 MCP Runtime，解密执行期凭据，通过 `langchain.mcp.MCPAdapter` 的 `list_tools` 物化 LangChain 工具并按 `allowed_tools` 严格筛选，向 Agent 暴露 `tool_namespace_original_name`。Runtime 必须覆盖工具物化、Agent 装配和调用，turn 结束由 execution 在 `finally` 中关闭所有 MCP 连接；白名单工具被 Server 下线时硬失败为 `turn.failed`，错误转为稳定业务错误/平台事件，禁止泄露下游凭据或堆栈。