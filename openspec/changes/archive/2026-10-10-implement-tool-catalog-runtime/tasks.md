## 1. 工具目录模块与数据库

- [x] 1.1 创建 `modules/tools` 模块骨架、`docs/modules/tools/tables.md` 和 `docs/modules/tools/api.md`，明确 `builtin`/`http` 类型、字段和接口契约。
- [x] 1.2 新增 `boagent_tools` ORM、异步 Repository、领域/应用错误和工具目录读写模型，使用 `tool_id` 主键、`name` 唯一约束及 `tool_type` 数据库约束。
- [x] 1.3 编写 Alembic 迁移创建工具表、索引、约束和时间字段，并补充迁移回滚测试或校验。
- [x] 1.4 实现工具目录 `PublicToolsCapability`，提供按 ID 批量读取、发布校验所需的只读能力，不返回 ORM 对象。

## 2. 内置工具注册与同步

- [x] 2.1 在 `BaseAgentTool` 增加内置工具固定 `tool_id` 契约并更新定义校验、类型注解和相关测试。
- [x] 2.2 为现有时间工具补充 `tool.time.get_current_time`，创建显式 `builtin_tools/registry.py` 注册入口，并为注册表增加重复 ID、重复 name 和非法定义测试。
- [x] 2.3 实现内置工具注册表构建器，生成 `tool_id -> ToolClass` 映射，成功后支持原子替换，禁止运行时目录扫描和任意动态导入。
- [x] 2.4 实现启动同步 Service：按 `tool_id` 插入或增量更新 `name`、`description`、`input_schema`、版本和实现可用状态，规范化 JSON 比较并保留已消失的历史记录。
- [x] 2.5 将数据库初始化后的内置工具同步接入应用 lifespan，处理类型冲突、名称冲突和同步失败，并增加启动同步测试。

## 3. 动态 HTTP Agent 工具

- [ ] 3.1 定义 HTTP 工具配置模型、参数定义模型、方法/参数位置/响应策略白名单和配置校验错误。
- [ ] 3.2 使用受限参数定义实现动态 Pydantic `create_model()` 构建器，校验 Python 标识符、关键字、类型、默认值、字段描述和 `additionalProperties`，并生成规范化 `input_schema`。
- [ ] 3.3 实现 `HttpApiTool` 空白工具模板和 AICore HTTP 构造入口，使数据库名称、描述和动态 Schema 成为实例元数据，复用 `AsyncHttpClient` 执行请求。
- [ ] 3.4 实现请求参数映射到 query、path、headers、form 和 JSON 的逻辑，以及响应解析、错误转换、超时和响应大小限制。
- [ ] 3.5 实现 URL 协议、私网/回环/元数据地址、重定向、请求体和凭据脱敏策略，并为 SSRF、认证和失败响应补充测试。
- [ ] 3.6 增加自定义 HTTP 工具创建、更新、查询、启用/禁用接口；生成不可变 `tool_id`，持久化参数定义和配置引用，不保存明文秘密。

## 4. AICore 与 Agent 装配

- [ ] 4.1 增加区分 builtin 类和 HTTP 配置的 AICore 工具创建路径，并确保两者最终复用 `validate_tool()` 与 `to_langchain_tool()`。
- [ ] 4.2 更新 Agent 发布服务和快照提取逻辑，按 `tool_ids` 查询目录并校验工具状态、类型、版本和实现，生成包含非秘密运行配置的 `snapshot.tools`。
- [ ] 4.3 更新 Agent runtime spec 生成与校验逻辑，保留发布快照工具信息，不再固定写入空 `tools` 数组。
- [ ] 4.4 更新 Execution `AgentAssembler`，按 `tool_type` 从内存 builtin registry 或 HTTP 快照配置构建工具，再传给 Agent Creator；未知类型或无效工具必须阻止装配。
- [ ] 4.5 明确并测试请求/执行生命周期，确保工具实例、动态配置和解析后的凭据不跨会话共享，并保持 MCP 路径不变。

## 5. API、文档与测试验证

- [ ] 5.1 增加工具模块路由、请求/响应 Schema、统一错误码和鉴权/所有权校验测试。
- [ ] 5.2 增加内置同步、HTTP 动态模型、HTTP 请求映射、Agent 发布快照和运行时装配的单元测试及非集成集成测试。
- [ ] 5.3 同步 AICore 工具设计文档、模块表/API 文档、架构说明和变更规格中的实现边界。
- [ ] 5.4 运行 `backend/.venv/bin/python scripts/check_imports.py`，修复导入检查问题。
- [ ] 5.5 运行 `backend/.venv/bin/python -m pytest tests/ -m "not integration" -v --tb=short`，确认全部非集成测试通过。
