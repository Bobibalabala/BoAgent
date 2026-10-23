## 1. 模块与数据基础

- [x] 1.1 创建 `skills` 模块目录、模块公开端口和测试目录，接入主路由与模块依赖装配
- [x] 1.2 在 `docs/modules/skills/tables.md` 和 `docs/modules/skills/api.md` 中记录表结构与 API 契约
- [x] 1.3 设计并创建 `skills` 表迁移，使用 `skill_id` 主键、`owner_id`、`name`、`description`、`is_public`、数值编码 `status`、JSON 文件清单和时间戳
- [x] 1.4 实现 Skill ORM、单表 Repository、状态数值枚举和领域 DTO，确保固定枚举编码稳定且不复用

## 2. 对象存储与格式校验

- [x] 2.1 在 Skills domain 集中定义默认 bucket `boagent`、Skill 对象 Key 前缀和安全路径规范化方法
- [x] 2.2 实现 Agent Skills 目录和 `SKILL.md` frontmatter 校验器，覆盖缺失文件、缺失 `name`/`description`、非法路径和不安全归档条目
- [x] 2.3 增加 ZIP 大小、解压总大小、文件数量、目录深度、符号链接和加密归档限制
- [x] 2.4 为模板创建生成最小合法 Skill 文件，并将通用文件清单转换为可持久化结构

## 3. Skill 应用服务

- [x] 3.1 实现模板创建用例：生成模板、校验、上传全部对象、写入单表记录，失败时清理对象
- [x] 3.2 实现 ZIP 导入用例：临时解压、校验、逐文件上传、写入文件清单，失败时清理临时文件和对象
- [x] 3.3 实现 Skill 列表、详情和文件内容读取，并按 owner/公有规则授权
- [x] 3.4 实现 owner 文件创建、编辑和删除，保证对象存储操作与 JSON 文件清单同步，并禁止删除 `SKILL.md`
- [x] 3.5 通过 `modules.shared` 增加 Agent 引用查询能力，在删除和 `public → private` 前检查任意 Agent 的 `skill_ids`
- [x] 3.6 实现 Skill 可见性更新和删除，处理未引用成功路径、被引用冲突、S3 清理失败及 `DELETING` 状态

## 4. HTTP API 与权限

- [x] 4.1 编写请求/响应 Schema 和 REST 路由，覆盖模板创建、ZIP 上传、列表、详情、文件读写、可见性更新和删除
- [x] 4.2 增加私有 Skill、公共 Skill、owner 管理权限和跨用户绑定使用的鉴权测试
- [x] 4.3 增加被 Agent 引用时禁止改私有和删除的冲突响应测试
- [x] 4.4 增加对象上传失败、数据库提交失败、非法 ZIP 和格式校验失败的清理测试

## 5. 文档、检查与验证

- [x] 5.1 补充 Skill 管理 API、表结构、对象 Key 和权限规则文档
- [x] 5.2 编写单元测试覆盖模板、ZIP、校验器、文件清单、数字状态和路径安全边界
- [x] 5.3 运行后端导入检查和非集成测试，修复失败项
- [x] 5.4 检查实现是否保持当前不含版本管理、不保存 bucket 且主键为 `skill_id` 的约束
