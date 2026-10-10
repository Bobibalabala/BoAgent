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
| POST | `/{agent_id}/duplicate` | 复制编辑态配置为无发布版本的草稿（名称追加 `-复制版`；仅原 Agent 所有者或管理员） |
| POST | `/{agent_id}/archive` | 归档 Agent |
| POST | `/{agent_id}/enable` | 启用 Agent |
| POST | `/{agent_id}/disable` | 禁用 Agent |
| POST | `/{agent_id}/publish` | 发布当前草稿并创建新版本 |
| GET | `/{agent_id}/versions` | 按版本号倒序查询发布历史 |
| GET | `/{agent_id}/versions/{version_id}` | 查询单个发布版本及配置快照 |
| POST | `/{agent_id}/rollback` | 将请求体指定版本恢复到草稿，不切换线上版本 |

## 当前实现状态

Agent CRUD、发布版本、版本历史、回滚、启用/禁用、归档和复制路由已经实现。资源 ID 字段可以随编辑态保存，但工具、MCP、Skill 目录和运行时装配尚未实现；execution 当前只装配模型和 Agent Runtime。


发布前需要有启用且可用的 chat 模型。路线 A 快照固化 Agent 名称、描述、类型、`model_id`、模型参数、Agent 参数和 Prompt，不保存密钥或解析后的模型配置。Agent 的 `tool_ids`、`mcp_ids`、`skill_ids` 作为编辑态资源引用保存；发布时会校验每个工具存在、已启用且实现可用，并将工具元数据和配置固化到该版本的不可变 snapshot。工具目录后续编辑或禁用不会改变历史发布快照，但会阻止新的发布使用不可用工具。

发布记录写入 `boagent_agent_published` 后，从该记录的 snapshot 查询模型并生成 `AI_DIR/agents/{agent_id}/published/spec.json`。该文件与 `draft/spec.json` 具有相同运行时结构。只有文件原子写入成功后，`boagent_agents.published_version` 才切换到新记录 ID。失败时旧指针和旧 published spec 继续有效，新记录保留为未激活历史记录。

回滚请求：

```json
{
  "version_id": "agent_version.example"
}
```

回滚只恢复指定 snapshot 到 `boagent_agents` 并重建 `draft/spec.json`，将 `status` 置为 `draft`；不修改 `published_version` 或 `published/spec.json`。之后重新发布会创建下一个版本号。

版本响应形状：

```json
{
  "version_id": "agent_version.example",
  "agent_id": "agent.example",
  "version": 3,
  "snapshot": {
    "name": "我的 Agent",
    "agent_type": "react",
    "model_id": "model.example",
    "model_config": {},
    "agent_config": {},
    "prompt": {"system": "你是一个可靠的助手。", "developer": null}
  },
  "published_by": "user.example",
  "published_at": 1720000000000
}
```

响应 snapshot 不包含模型凭证。版本 ID 必须属于路径中的 Agent，否则返回 not found。

## 运行时 spec 文件

- Debug：`POST /api/v1/agents/{agent_id}/turn/debug` 固定读取 `draft/spec.json`，不受 `enabled` 或 `published_version` 影响。
- Stream：`POST /api/v1/agents/{agent_id}/turn/stream` 固定读取 `published/spec.json`，要求 `enabled = true` 且 `published_version` 非空；不检查 `status`，所以有未发布草稿的 Agent 仍使用最后成功发布版本。
- Stream 不接受选择 draft spec 的 `version` 参数。
- `published/spec.json` 由不可变 snapshot 和其 `model_id` 解析生成；`api_key` 仍是模型记录中的加密密文，仅供可信运行时使用，不得通过 API 或日志返回。

Draft spec 由当前编辑记录生成；编辑只重建 draft spec，不覆盖线上发布文件。归档/软删除沿用 Agent 生命周期约定。

## 创建和更新

创建/更新 body 包括 `name`、`description`、`agent_type`、`model_id`、`model_config`、`agent_config`、`prompt` 和资源 ID 列表。服务端管理 `status`、`enabled`、`published_version`、owner 与时间字段。
