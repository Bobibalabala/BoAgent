# 模型模块表结构

## `boagent_models`

模型目录使用单表保存基础信息、加密凭据、最近一次探测结果和管理员确认能力。

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| `model_id` | VARCHAR(32) | PK | 服务端使用 `new_id('model')` 生成 |
| `provider` | VARCHAR(50) | NOT NULL | `openai`、`openai_compatible`、`google` 或其它已注册 provider |
| `model_kind` | VARCHAR(20) | NOT NULL DEFAULT `chat` | `chat`、`embedding` 或 `image`；旧图片 kind 兼容读取 |
| `base_url` | VARCHAR(1024) | NOT NULL | 模型服务地址；官方 OpenAI/Google 可为空并使用 SDK 默认地址 |
| `model_name` | VARCHAR(255) | NOT NULL | 请求时使用的真实模型名称 |
| `model_alias` | VARCHAR(100) | NOT NULL | 前端展示名称 |
| `description` | VARCHAR(500) | NULL | 管理员描述 |
| `api_key_ciphertext` | TEXT | NULL | Fernet 加密后的 API Key |
| `enabled` | SMALLINT | NOT NULL DEFAULT 0 | 是否对普通用户开放 |
| `tags` | JSON | NOT NULL | 字符串数组 |
| `probe_status` | VARCHAR(20) | NOT NULL DEFAULT `unknown` | `unknown`、`running`、`succeeded`、`partial`、`failed` |
| `probe_result` | JSON | NULL | 最近一次文本、视觉或生图探测结果 |
| `confirmed_capabilities` | JSON | NOT NULL | 管理员确认的最终能力及确认信息 |
| `last_probe_at` | BIGINT | NULL | 最近探测时间，Unix 毫秒 |
| `last_probe_error` | VARCHAR(1000) | NULL | 脱敏错误摘要 |
| `created_at` | BIGINT | NOT NULL | 创建时间 |
| `updated_at` | BIGINT | NOT NULL | 更新时间 |
| `deleted_at` | BIGINT | NULL | 软删除时间 |

## 图像模型目标语义

图像模型统一使用 `model_kind=image`；生图和编辑属于 `confirmed_capabilities.operations` 内独立的 `image_generation`、`image_editing` operation。模型记录保存 provider、model name、加密 API Key 和可选 `base_url`，作为图片探测和 runtime adapter 创建的唯一连接配置来源。Agent 只保存绑定的 `model_id` 与角色级参数。

旧 `image_generation` / `image_editing` `model_kind` 在兼容期按 `image` 处理；新写入使用 `image`。现有数据库迁移策略由 `add-agent-image-editing` change 定义，完成实现前此节描述目标合同，不表示当前 schema 已迁移。


当前模型表与 ORM、迁移一致。API Key 使用加密密文保存，探测结果只保留最近一次；供应商、标签和探测历史没有拆分为独立表。


`probe_result` 中每项的 `status` 为 `supported`、`unsupported`、`error` 或 `skipped`。明确不支持时 `supported=false`，异常导致无法判断时 `supported=null`。

```json
{
  "text": {"status": "supported", "supported": true, "latency_ms": 420, "error": null},
  "vision": {"status": "unsupported", "supported": false, "latency_ms": 300, "error": "image input is not supported"},
  "image_generation": {"status": "supported", "supported": true, "latency_ms": 1200, "error": null}
}
```

`confirmed_capabilities` 只保存管理员确认后的能力：

```json
{
  "operations": [
    {"name": "image_generation", "input_modalities": ["text"], "output_modalities": ["image"]}
  ],
  "confirmed_by": "user.admin001",
  "confirmed_at": 1780000000000,
  "confirmation_note": "文本探测通过"
}
```

### 索引与规则

- 主键：`pk_boagent_models`。
- 普通用户查询使用 `enabled`、`deleted_at`；建立 `idx_boagent_models_visible(enabled, deleted_at)`。
- 管理列表按 `provider`、`probe_status` 筛选；建立对应组合索引。
- API Key 只存密文，响应不得返回明文。
- 新模型默认禁用；探测不会自动启用或确认能力。
- 禁用和软删除不解除未来 Agent 的绑定；发布和执行时必须重新校验。
- 本版本不保留探测历史，不建立供应商、标签或能力子表。
