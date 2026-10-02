## 1. 文档与数据库

- [x] 1.1 编写 `docs/modules/models/tables.md`，明确单表字段、JSON 结构、状态值、索引和 enabled/软删除规则
- [x] 1.2 编写 `docs/modules/models/api.md`，明确管理员与普通用户路由、请求体、响应体和错误语义
- [x] 1.3 创建 Alembic migration，新增 `boagent_models` 单表及默认值、索引和约束
- [x] 1.4 在 `backend/boagent/modules/models/infrastructure/orm.py` 实现模型 ORM 映射，并确认 Alembic 能加载元数据

## 2. 后端模型模块

- [x] 2.1 创建 `modules/models` 模块结构、路由注册和模块依赖装配，遵循管理员角色依赖
- [x] 2.2 实现模型领域/应用数据结构，校验 provider、URL、model_name、alias、tags、probe_result 和 confirmed_capabilities JSON
- [x] 2.3 实现 Repository，支持管理员管理查询、普通用户可用模型查询、按 provider/tag/能力筛选和软删除；Repository 不执行 commit
- [x] 2.4 实现 API Key 加密保存、替换保留语义、掩码/配置状态响应，并覆盖日志和异常脱敏
- [x] 2.5 实现同步文本探测，使用现有 HTTP 客户端和有限超时，保存 supported/unsupported/error/skipped 结果
- [x] 2.6 实现同步视觉输入探测，使用内置非敏感测试图片与提示词，区分明确不支持和探测异常
- [x] 2.7 实现创建、更新、重新探测、能力确认、启用/禁用、软删除和管理员列表 API
- [x] 2.8 实现普通用户只读模型目录 API，后端强制过滤 enabled=1 且 deleted_at IS NULL
- [x] 2.9 实现 `PublicModelsCapability`，通过 `modules.shared` 暴露模型摘要、状态和能力校验
- [x] 2.10 增加 base_url 协议、危险地址、重定向、响应大小和超时限制，防止模型探测形成 SSRF

## 3. 后端测试

- [x] 3.1 编写 ORM、Repository 和事务测试，覆盖默认值、唯一标识、软删除和筛选条件
- [x] 3.2 编写 Service 测试，覆盖管理员权限、API Key 加密、更新保留密钥、启用条件和能力确认
- [x] 3.3 编写探测测试，覆盖文本成功、视觉成功、明确不支持、超时、部分失败和错误脱敏
- [x] 3.4 编写 Router 测试，覆盖管理员与普通用户的数据范围、敏感字段不泄露和启用/禁用行为
- [x] 3.5 编写 `PublicModelsCapability` 测试，覆盖发布前/执行前状态与能力校验

## 4. 前端模型管理

- [x] 4.1 读取前端配置规范，创建 `features/models` 的类型、服务、状态和路由页面结构
- [x] 4.2 实现管理员模型列表，支持 provider、enabled、probe_status、tag 筛选和脱敏状态展示
- [x] 4.3 实现管理员创建/编辑表单，包含 base URL、模型名称、别名、provider、API Key、标签、描述和启用开关
- [x] 4.4 实现同步探测交互，防止重复提交并展示文本/视觉分项结果、错误摘要和能力确认入口
- [x] 4.5 实现能力确认交互，明确区分自动探测结果和管理员最终确认能力
- [x] 4.6 实现普通用户只读模型目录，支持 provider、标签和能力筛选，并展示空状态与清除筛选操作
- [x] 4.7 增加模型管理与目录页面的路由、权限可见性和响应式布局，不在浏览器持久化 API Key

## 5. 前端测试与验证

- [x] 5.1 编写模型 API 服务和状态测试，覆盖查询参数、错误处理和敏感字段处理
- [x] 5.2 编写管理员列表、表单、探测结果和能力确认组件测试
- [x] 5.3 编写普通用户目录筛选、空状态和不可见字段测试
- [x] 5.4 运行后端导入检查和非集成测试，修复失败项
- [x] 5.5 运行前端类型检查、构建和测试，确认管理员与普通用户页面可用
