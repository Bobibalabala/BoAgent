## Why

当前运行时 `spec.json` 仍使用扁平字段、保存数据库内部 `model_id`，并把 `system_prompt` 作为字符串导出，不能直接表达规范化的 Agent 配置。现在需要让 spec 始终由数据库 Agent 记录及其关联模型记录生成，提供稳定的运行时结构，同时保留现有文件生命周期行为。

## What Changes

- **BREAKING** 将运行时 spec 顶层结构规范化为 `agent_info`、`model`、`prompt`、`agent_config`、`tools`、`mcps` 和 `skills`。
- 将 `agent_info` 中的版本字段命名为 `version`，映射 Agent 数据库状态 `draft` 或 `published`；归档 Agent 仍按现有生命周期删除 spec。
- 将 Agent 数据库的 `system_prompt` 字段改为 JSON 对象 `prompt`，至少支持 `system` 和 `developer` 字段。
- 生成 spec 时通过 Agent 记录的 `model_id` 查询模型记录，写入模型名称及当前已有的模型信息和配置；spec 不保存 `model_id` 或敏感凭据。
- `description` 继续保留在数据库和管理 API 中，但不写入运行时 spec。
- 将数据库中的 `agent_config` 直接写入 spec 的 `agent_config` 字段，不凭空添加当前项目没有的执行参数。
- 保留 `tools`、`mcps`、`skills` 为独立顶层字段；当前没有对应数据时输出空数组。
- 不增加 `schema_version`、fallback model、tool-call model 或 prompt instruction blocks。
- 保持当前 spec 路径、原子写入、启动同步、关闭清理、归档删除和软删除删除等生命周期行为不变。

## Capabilities

### New Capabilities

### Modified Capabilities

- `agent-runtime-spec`: 修改运行时 spec 的结构、字段来源及模型关联生成规则，同时保持现有生命周期和安全写入要求。
- `agent-management`: 将 Agent 的 Prompt 存储从字符串 `system_prompt` 改为 JSON `prompt`，并继续保留数据库中的管理描述字段。

## Impact

- 影响 Agent ORM、数据库迁移、Agent 创建/更新/复制服务及管理 API schema。
- 影响 Agent spec builder/storage、启动同步逻辑及其单元测试。
- 需要在生成 spec 的应用层查询 `ModelORM`，使用 `model_name` 等非敏感模型信息填充 `model`。
- 需要同步更新 Agent 模块表结构、API 文档、OpenSpec capability 文档及现有测试。
- 不引入新的外部依赖，不改变 Agent spec 文件路径或生命周期。
