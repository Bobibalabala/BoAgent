# agents API

前缀：`/api/v1/agents`。所有路由需要登录；普通用户只能操作自己的 Agent，管理员可操作所有未删除 Agent。

## 路由

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/` | 分页查询 Agent |
| POST | `/` | 创建编辑态 Agent，状态固定为 `draft` |
| GET | `/{agent_id}` | 查询 Agent 详情，含 `published_version` |
| PATCH | `/{agent_id}` | 更新可编辑字段，状态重置为 `draft`，保留线上发布版本 |
| DELETE | `/{agent_id}` | 软删除 Agent |
| POST | `/{agent_id}/duplicate` | 复制编辑态配置为无发布版本的草稿 |
| POST | `/{agent_id}/archive` | 归档 Agent |
| POST | `/{agent_id}/enable` | 启用 Agent |
| POST | `/{agent_id}/disable` | 禁用 Agent |
| POST | `/{agent_id}/publish` | 发布当前草稿并创建新版本 |
| GET | `/{agent_id}/versions` | 按版本号倒序查询发布历史 |
| GET | `/{agent_id}/versions/{version_id}` | 查询单个发布版本及配置快照 |
| POST | `/{agent_id}/rollback` | 将请求体指定版本恢复到草稿，不切换线上版本 |
| POST | `/{agent_id}/mcps/{mcp_id}/discover` | 校验 Agent 权限后实时发现 MCP 原始工具 |

## MCP 绑定、发布与运行边界

Agent 编辑态的 MCP 绑定使用对象数组，而不是只保存 MCP ID：

```json
{
  "mcp_bindings": [
    {"mcp_id": "mcp_docs", "allowed_tools": ["search", "fetch"]},
    {"mcp_id": "mcp_calendar", "allowed_tools": ["*"]}
  ]
}
```

`allowed_tools` 的名称始终是 MCP Server 返回的原始工具名；`["*"]` 表示该 MCP 在本次 discovery 中的全部工具，`[]` 表示不向 Agent 暴露工具，通配符不能和具体名称混用。前端选择器展示原始名称，不提交带 `tool_namespace` 的名称。旧 `mcp_ids` 数据兼容转换为每项 `allowed_tools: ["*"]`，新的保存格式统一使用 `mcp_bindings`。

MCP 工具目录不落库。编辑时可实时 discovery；发布前必须再次 discovery 并校验 MCP 未删除、已启用、具体白名单仍存在以及加 namespace 后的最终工具名不冲突。发布快照保存可重建的 transport、连接地址/参数、`tool_namespace` 和原始白名单，不保存 `FastMCP Client`、`MCPAdapter`、LangChain 工具实例或凭据明文；Server 后续工具变化不改历史 published spec。

执行只读取 published spec，在 execution 内解析执行期凭据，创建短生命周期 MCP Runtime，重新 discovery 后筛选工具，并以 `tool_namespace_original_name` 暴露给 Agent。Runtime 必须覆盖工具发现、Agent 构造和调用，执行结束在 `finally` 中关闭；连接、探测、白名单、转换和下游错误返回稳定业务错误，不泄露 headers、凭据或堆栈。Debug 仍只读取 draft spec，且不因此绕过 MCP 的发布/权限边界。


Agent 创建和更新请求中的 `tool_ids` 是编辑态绑定事实来源，只包含工具 ID，不接受客户端传入的工具运行配置。保存前服务端按 ID 顺序查询工具目录并校验 ID 不重复、存在、未删除、已启用且实现可用；无效绑定返回 `40920`。成功保存后，draft `spec.json` 的 `tools` 数组由服务端目录记录生成，包含执行器实例化所需的 builtin / HTTP 工具字段。敏感认证 header 的值不会复制进 spec；认证 `*_ref` 只在安全引用形式下保留。

```json
{
  "tool_ids": ["tool.time.get_current_time", "tool_http_123"]
}
```

## 发布与回滚

发布前需要有启用且可用的 chat 模型。发布快照固化 Agent 配置、`tool_ids` 和按 ID 读取的不可变工具配置快照。工具目录之后变化不会改变历史 published spec；发布时再次校验工具仍可使用。回滚恢复 Agent 配置与工具 ID，并使用该发布快照中的工具定义重建 draft spec。

发布记录写入 `boagent_agent_published` 后，从该记录的 snapshot 查询模型并生成 `AI_DIR/agents/{agent_id}/published/spec.json`。该文件与 `draft/spec.json` 使用相同运行时顶层结构。成功物化后才更新 `published_version` 指针。

## 运行时 spec 文件

- Debug：`POST /api/v1/agents/{agent_id}/turn/debug` 固定读取 `draft/spec.json`。
- Stream：`POST /api/v1/agents/{agent_id}/turn/stream` 固定读取 `published/spec.json`，要求 Agent 已启用且有 `published_version`。
- Draft spec 从当前 Agent 编辑记录和当前工具目录构建；published spec 从不可变发布快照构建。
- 模型密钥在 spec 中仍为加密密文；工具凭据明文不得写入 spec、API 响应或日志。

创建和更新 body 包括 `name`、`description`、`agent_type`、`workspace_enabled`、`model_id`、`model_config`、`agent_config`、`prompt` 和资源 ID 列表。`workspace_enabled` 默认 `true`，关闭后发布执行不创建或暴露 Session workspace。服务端管理 status、enabled、published_version、owner 与时间字段。发布 snapshot 固定 workspace 配置；旧 snapshot 缺少该字段时按 `true` 兼容。
