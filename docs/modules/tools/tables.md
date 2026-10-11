# tools 表结构

工具模块维护平台内置工具和管理员配置的 HTTP 工具目录。`tool_id` 是 Agent 绑定使用的稳定标识，`name` 是模型调用工具名并且全局唯一。

## `boagent_tools`

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| `tool_id` | VARCHAR(64) | PK, NOT NULL | 内置代码固定 ID 或平台生成的 HTTP 工具 ID |
| `tool_type` | VARCHAR(20) | NOT NULL, CHECK | 仅 `builtin`、`http` |
| `name` | VARCHAR(64) | NOT NULL, UNIQUE | 模型调用名称 |
| `description` | VARCHAR(1000) | NOT NULL | 工具用途描述 |
| `input_schema` | JSON | NOT NULL | Pydantic 生成的模型输入 JSON Schema |
| `config` | JSON | NOT NULL | HTTP URL、请求方法、参数定义和映射等配置；内置工具为空对象 |
| `enabled` | SMALLINT | NOT NULL | 是否允许普通用户绑定和新版本发布 |
| `implementation_available` | SMALLINT | NOT NULL | 当前代码或配置是否可实例化 |
| `version` | SMALLINT | NOT NULL | 元数据版本，变化时递增 |
| `created_by` | VARCHAR(32) | NULL | 内置工具为空；HTTP 工具为创建管理员 |
| `created_at` | BIGINT | NOT NULL | UTC 毫秒时间戳 |
| `updated_at` | BIGINT | NOT NULL | UTC 毫秒时间戳 |
| `deleted_at` | BIGINT | NULL | 软删除时间 |

内置工具由显式代码注册表按固定 `tool_id` 同步元数据，不修改 `tool_id`、`tool_type` 和创建者。HTTP 工具配置中的认证只能保存凭据引用，不能保存明文秘密。Agent 绑定目录过滤 `enabled=1` 和 `deleted_at IS NULL`，但仍返回 `implementation_available=0` 的记录用于展示；只有 `implementation_available=1` 的工具允许新绑定。管理员目录可查看所有未删除状态。

工具测试不新增持久化表。测试只读取已保存配置并执行一次运行时调用，不把测试参数或响应写回工具目录；响应只能返回受限、非秘密的诊断结果。
