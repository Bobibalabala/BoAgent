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

## 工具绑定与保存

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

创建和更新 body 包括 `name`、`description`、`agent_type`、`model_id`、`model_config`、`agent_config`、`prompt` 和资源 ID 列表。服务端管理 status、enabled、published_version、owner 与时间字段。
