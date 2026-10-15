## Why

BoAgent 已经在 Agent 配置中预留 `skill_ids`，但缺少 Skill 资源的创建、上传、文件管理和权限边界，导致 Skill 无法形成从存储到使用的管理闭环。现在先建立不含版本管理的单版本 Skill 管理能力，为后续 Agent 绑定和运行时装配提供可靠的文件与元数据来源。

## What Changes

- 新增 Skill 管理能力，支持从模板创建 Skill，以及上传 ZIP 压缩包创建 Skill。
- 后端负责生成/解压 Skill 文件、校验 Agent Skills 格式，并将文件逐一保存到 S3/MinIO。
- 新增单一 `skills` 表，主键字段命名为 `skill_id`；文件清单保存相对路径和对象 `object_key`，不保存 bucket。
- Skill 支持私有和公有属性，默认私有；公有 Skill 可被其他用户的 Agent 使用，但只有所有者可以管理。
- Skill 文件支持查询、创建、编辑和删除，并同步维护对象存储和数据库文件清单。
- 任意 Agent 引用 Skill 时，禁止将其改为私有或删除。
- 固定枚举字段采用稳定数字编码存储，遵守数据库字段设计规则。

## Capabilities

### New Capabilities
- `skill-management`: Skill 的创建、ZIP 上传、格式校验、文件管理、对象存储映射和公有/私有权限规则。

### Modified Capabilities
- 无

## Impact

- 新增 `skills` 业务模块、数据库模型、迁移、仓储、应用服务和 HTTP API。
- 使用现有 S3/MinIO 基础设施；由 `skills` domain 统一定义默认 bucket `boagent` 和对象 Key 前缀。
- 需要读取 Agent 的 `skill_ids` 以执行引用检查，可能涉及 Agent 模块的公开能力或查询端口。
- 后续 Agent 发布和执行时应使用 Skill 的文件清单，但本变更不实现 Skill Runtime 装配和版本管理。
- 前端将需要 Skill 列表、详情及文件树管理接口；本提案主要定义后端能力和数据契约。
