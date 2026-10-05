# agents API

前缀：`/api/v1/agents`。所有路由需要登录；普通用户只能操作自己的 Agent，管理员可操作所有未删除 Agent。

## 路由

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/` | 分页查询当前用户可管理的 Agent；支持 `keyword`、`page`、`page_size` |
| POST | `/` | 创建编辑态 Agent，状态固定为 `draft` |
| GET | `/{agent_id}` | 查询 Agent 详情 |
| PATCH | `/{agent_id}` | 更新可编辑字段，状态重置为 `draft` |
| DELETE | `/{agent_id}` | 软删除 Agent |
| POST | `/{agent_id}/duplicate` | 复制编辑态配置，名称追加 `-复制版` |
| POST | `/{agent_id}/archive` | 归档 Agent |
| POST | `/{agent_id}/enable` | 启用 Agent |
| POST | `/{agent_id}/disable` | 禁用 Agent |

## 运行时 spec 文件

Agent 的运行时配置会同步保存到 `AI_DIR/agents/{agent_id}/draft/spec.json`。`AI_DIR` 默认值为 `.data`，相对路径相对于进程当前工作目录解析。spec 由数据库 Agent 记录及其 `model_id` 关联的模型记录生成，顶层结构为 `agent_info`、`model`、`prompt`、`agent_config`、`tools`、`mcps` 和 `skills`。

`agent_info` 包含 `agent_id`、`name`、`version` 和 `agent_type`；其中 `agent_type` 用于未来选择 AICore Agent Creator。`model` 包含 `primary_model`、`provider`、`model_kind`、`base_url`、`config` 和 `api_key`。`api_key` 字段保存的是模型记录中的 Fernet 加密密文，不是明文 API Key；spec 生成过程不会解密或重复加密。只有受信任的运行时消费者才能使用配置的加密密钥解密它。包含该字段的 spec 文件属于敏感配置，不得通过接口、日志或错误消息返回完整密文或明文。

除上述运行时配置外，spec 不包含 `description`、`model_id`、所有者、启用状态、时间戳、删除时间或其它管理元数据。没有关联模型时，模型身份、`base_url` 和 `api_key` 字段为 `null`，`config` 为空对象。

创建、修改和复制 Agent 时会生成或覆盖 spec；启用和禁用 Agent 不影响 spec；软删除 Agent 时会删除 spec；归档 Agent 时保持 spec 不变。后端服务启动时会为所有未软删除的 Agent（包括禁用和归档 Agent）生成或覆盖 spec，服务停止时会清理所有 Agent 的 draft spec。


### 列表查询参数

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `keyword` | string | null | 对名称或描述执行大小写不敏感模糊搜索 |
| `page` | integer | 1 | 从 1 开始 |
| `page_size` | integer | 20 | 1–100 |

默认排序为 `name ASC, agent_id ASC`；默认排除 `archived` 和软删除记录。

## 请求体

### 创建

```json
{
  "name": "我的 Agent",
  "description": "用于日常问答",
  "agent_type": "react",
  "model_id": "model.example",
  "model_config": {
    "temperature": 0.7,
    "top_k": 40
  },
  "agent_config": {
    "max_iterations": 10
  },
  "prompt": {
    "system": "你是一个可靠的助手。",
    "developer": null
  },
  "tool_ids": [],
  "mcp_ids": [],
  "skill_ids": []
}
```

`model_id` 可以为空；`prompt` 是包含 `system` 与 `developer` 的对象，缺省时系统填充 null 值；`status`、`enabled`、`owner_id`、时间戳不接受客户端设置。配置字段必须是对象，资源绑定字段必须是字符串 ID 列表。

### 更新

```json
{
  "name": "更新后的 Agent",
  "model_config": {
    "temperature": 0.5
  },
  "agent_config": {
    "max_iterations": 20
  }
}
```

PATCH 只更新提交的字段，不能更新 `agent_id`、`owner_id`、`status`、`enabled`、`created_at`、`updated_at` 或 `deleted_at`。

启用和禁用使用资源动作接口，成功后返回完整 Agent：

- `POST /api/v1/agents/{agent_id}/enable`：设置 `enabled` 为 `true`。
- `POST /api/v1/agents/{agent_id}/disable`：设置 `enabled` 为 `false`。

启用状态与 `status` 独立；软删除会自动禁用 Agent。

## 响应体

统一包装见 `docs/stack.md`。Agent 详情的 `data` 形状：

```json
{
  "agent_id": "agent.example",
  "owner_id": "user.example",
  "name": "我的 Agent",
  "description": "用于日常问答",
  "status": "draft",
  "enabled": true,
  "agent_type": "react",
  "model_id": "model.example",
  "model_config": {
    "temperature": 0.7,
    "top_k": 40
  },
  "agent_config": {
    "max_iterations": 10
  },
  "prompt": {
    "system": "你是一个可靠的助手。",
    "developer": null
  },
  "tool_ids": [],
  "mcp_ids": [],
  "skill_ids": [],
  "created_at": 1720000000000,
  "updated_at": 1720000000000
}
```

列表使用统一分页结构：

```json
{
  "items": [],
  "total": 0
}
```
