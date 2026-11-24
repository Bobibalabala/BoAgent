# agents API

前缀：`/api/v1/agents`。所有路由需要登录；普通用户只能操作自己的 Agent，管理员可操作所有未删除 Agent。

## 路由

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/` | 分页查询 Agent |
| GET | `/stats` | 总览页聚合统计，按当前用户权限范围计算全量口径 |
| POST | `/` | 创建编辑态 Agent，状态固定为 `draft` |
| GET | `/{agent_id}` | 查询 Agent 详情，含 `published_version` |
| PATCH | `/{agent_id}` | 更新可编辑字段，状态重置为 `draft`，保留线上发布版本 |
| DELETE | `/{agent_id}` | 软删除 Agent |
| POST | `/{agent_id}/duplicate` | 复制编辑态配置为无发布版本的草稿 |
| POST | `/{agent_id}/archive` | 归档 Agent |
| POST | `/{agent_id}/enable` | 启用 Agent |
| POST | `/{agent_id}/disable` | 禁用 Agent |
| POST | `/{agent_id}/publish` | 发布当前 `draft` 并创建新版本；仅 `draft` 状态允许发布，支持可选发布备注 |
| GET | `/{agent_id}/versions` | 按版本号倒序查询发布历史 |
| GET | `/{agent_id}/versions/{version_id}` | 查询单个发布版本及配置快照 |
| POST | `/{agent_id}/rollback` | 将请求体指定版本恢复到草稿，不切换线上版本 |
| POST | `/{agent_id}/mcps/{mcp_id}/discover` | 校验 Agent 权限后实时发现 MCP 原始工具 |

## 总览统计

`GET /stats` 返回总览页使用的聚合数据。路由必须注册在 `/{agent_id}` 之前，否则会被详情路由吞掉。所有数字都是当前用户可见范围内的全量值，不依赖列表分页。

```json
{
  "agent_total": 12,
  "agent_running": 5,
  "agent_enabled": 8,
  "enabled_percent": 67,
  "turn_total": 1234,
  "status_counts": {"draft": 4, "published": 5, "archived": 0},
  "recent_agents": [
    {
      "agent_id": "agent_xxx",
      "name": "客服助手",
      "description": "处理常见问题",
      "status": "draft",
      "enabled": true,
      "published_version": "version_xxx",
      "updated_at": 1791547200000,
      "turn_count": 42
    }
  ]
}
```

口径定义：

| 字段 | 定义 |
|------|------|
| `agent_total` | 未软删除且 `status != 'archived'` 的 Agent 数，与列表接口一致 |
| `agent_running` | `enabled = 1` 且 `published_version` 非空，且未软删除、未归档。**不看编辑态 `status`**，编辑后仍可 stream 的 Agent 计入 |
| `agent_enabled` | `enabled = 1`，且未软删除、未归档 |
| `enabled_percent` | `round(agent_enabled / agent_total * 100)`，`agent_total = 0` 时为 `0` |
| `turn_total` | 当前用户可见 Agent 的 Turn 总数，经 `PublicSessionsCapability` 统计，不直接查 `boagent_turns` |
| `status_counts` | 按 `status` 分组计数，固定包含 `draft` / `published` / `archived` 三个键，含归档记录 |
| `recent_agents` | 未软删除、未归档，按 `updated_at` 倒序、`agent_id` 升序取 5 条，每条带该 Agent 的 `turn_count` |

普通用户只统计自己的 Agent；管理员统计全部未删除 Agent。没有可见 Agent 时不执行 Turn 统计查询。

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

`allowed_tools` 的名称始终是 MCP Server 返回的原始工具名；`["*"]` 表示该 MCP 在本次 discovery 中的全部工具，`[]` 表示不向 Agent 暴露工具，通配符不能和具体名称混用。前端选择器展示原始名称，不提交带 `tool_namespace` 的名称。保存格式统一使用 `mcp_bindings`。

MCP 工具目录不落库。编辑时可实时 discovery；发布前必须再次 discovery 并校验 MCP 未删除、已启用、具体白名单仍存在以及加 namespace 后的最终工具名不冲突。发布快照保存可重建的 transport、连接地址/参数、`tool_namespace` 和原始白名单，不保存 `FastMCP Client`、`MCPAdapter`、LangChain 工具实例或凭据明文；Server 后续工具变化不改历史 published spec。

MCP 凭据统一为加密直接密文一种形态。spec.json 的 `mcps` 项每项含 `mcp_id`、`allowed_tools` 和 `config`（transport、`tool_namespace`、连接字段、headers、`auth_config`、timeout）；`config.auth_config` 只存 Fernet 加密的直接凭据（token/api_key/secret/password 之一），不存 `auth_ref` 引用名，装配期由 execution 解密使用。

draft 与 published `spec.json` 的 `mcps` 项同为自包含完整连接配置，装配期只读 spec、不查 `boagent_mcps`。draft 保存时由服务端按当前 `mcp_bindings` 读取 MCP 目录生成完整 config；MCP 连接后续变化不会自动反映到已保存的 draft spec，需重新保存 Agent 才刷新（draft 为可变态，与工具快照语义一致）。published 从不可变发布快照取 `mcps`。

执行只读取 spec（debug 读 draft、stream 读 published），在 execution 内解密执行期凭据，创建短生命周期 MCP Runtime，通过 `langchain.mcp.MCPAdapter` 的 `list_tools` 物化 LangChain 工具，按 `allowed_tools` 严格筛选并以 `tool_namespace_original_name` 暴露给 Agent。Runtime 必须覆盖工具物化、Agent 构造和调用，turn 结束在 `finally` 中关闭所有 MCP 连接；连接、白名单筛选和下游错误返回稳定业务错误，不泄露 headers、凭据或堆栈。白名单工具被 Server 下线时硬失败为 `turn.failed`，不静默降级。


Agent 创建和更新请求中的 `tool_ids` 是编辑态绑定事实来源，只包含工具 ID，不接受客户端传入的工具运行配置。保存前服务端按 ID 顺序查询工具目录并校验 ID 不重复、存在、未删除、已启用且实现可用；无效绑定返回 `40920`。成功保存后，draft `spec.json` 的 `tools` 数组由服务端目录记录生成，包含执行器实例化所需的 builtin / HTTP 工具字段。敏感认证 header 的值不会复制进 spec；认证 `*_ref` 只在安全引用形式下保留。

```json
{
  "tool_ids": ["tool.time.get_current_time", "tool_http_123"]
}
```

## 发布与回滚

发布请求体为可选 JSON：

```json
{
  "release_note": "更新工具绑定和系统提示词"
}
```

`release_note` 最多 500 个字符；省略、`null` 或仅包含空白时按 `null` 保存。发布响应、版本列表和版本详情均返回 `release_note`，历史记录没有备注时返回 `null`。只有 Agent 当前 `status` 为 `draft` 时允许发布；`published` 或 `archived` 状态返回冲突错误，不创建新版本。发布备注属于版本元数据，不写入 snapshot 或运行时 spec。

发布前需要有启用且可用的 chat 模型。Agent 可以在 `model_config.models` 中额外配置独立的 `image_generation` 模型角色：该模型必须是 `model_kind=image_generation`、已启用、未软删除，并已确认 `image_generation` 能力；否则发布返回 `40910`。发布快照固化 Agent 配置、`tool_ids`、按 ID 读取的不可变工具配置快照，以及自包含的 MCP 连接快照。工具与 MCP 目录之后变化不会改变历史 published spec；发布时再次校验工具与 MCP 可用、MCP 白名单工具仍存在、namespace 后暴露名跨 MCP 不冲突。回滚恢复 Agent 配置、工具 ID 与 `mcp_bindings`，并使用该发布快照中的工具与 MCP 定义重建 draft spec。

发布记录写入 `boagent_agent_published` 后，从该记录的 snapshot 查询模型并生成 `AI_DIR/agents/{agent_id}/published/spec.json`。该文件与 `draft/spec.json` 使用相同运行时顶层结构。成功物化后才更新 `published_version` 指针。

## 运行时 spec 文件

- Debug：`POST /api/v1/agents/{agent_id}/turn/debug` 固定读取 `draft/spec.json`。
- Stream：`POST /api/v1/agents/{agent_id}/turn/stream` 固定读取 `published/spec.json`，要求 Agent 已启用且有 `published_version`。
- Draft spec 从当前 Agent 编辑记录、当前工具目录和当前 MCP 目录构建（`mcps` 为自包含完整连接配置）；published spec 从不可变发布快照构建。
- 模型密钥在 spec 中仍为加密密文；MCP 凭据以加密直接密文存入 `config.auth_config`，不存明文或 `auth_ref`。工具凭据明文不得写入 spec、API 响应或日志。

创建和更新 body 包括 `name`、`description`、`agent_type`、`workspace_enabled`、`model_config`、`agent_config`、`prompt` 和资源 ID 列表。`model_config` 必须使用角色化结构，并且必须提供 chat 模型：

```json
{
  "models": {
    "chat": {"model_id": "model.chat", "config": {"temperature": 0.7}},
    "image_generation": {"model_id": "model.image", "config": {"size": "1024x1024"}}
  }
}
```

创建时 chat 模型参数默认包含 `timeout=30` 秒、`retry_policy.max_retries=2`，用户显式配置会覆盖相应默认值。`temperature`、`top_p`、`max_tokens` 和 Thinking 保持未设置，避免默认值与具体模型不兼容。
