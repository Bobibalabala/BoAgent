## 1. MCP 模块文档与数据迁移

- [x] 1.1 创建 `docs/modules/mcp/tables.md`，记录单表 `boagent_mcps` 字段、传输约束、敏感字段和实时探测语义
- [x] 1.2 创建 `docs/modules/mcp/api.md`，记录 MCP CRUD、启停和实时 discovery 请求/响应及脱敏规则
- [x] 1.3 新增 `boagent_mcps` ORM、仓储和 Alembic 迁移；实现唯一 `tool_namespace`、软删除和 `mcp_bindings` 迁移所需字段变更
- [x] 1.4 为默认 namespace 实现 `code_<8位无中划线字符串>` 生成器，并覆盖唯一性、格式和传输字段约束测试

## 2. MCP 管理模块

- [x] 2.1 创建 `modules/mcp` 的 presentation、application、infrastructure 结构和模块注册入口
- [x] 2.2 实现 MCP CRUD、启用/停用、软删除和权限校验，复用 AsyncSession、BaseRepository 与 UnitOfWork
- [x] 2.3 实现认证配置加密/引用解析、详情响应掩码、日志安全表示和远程 URL SSRF 校验
- [x] 2.4 实现 MCP 实时 discovery action：调用 AICore 获取原始工具名、描述和 input schema，限制响应大小并返回稳定脱敏错误
- [x] 2.5 为 MCP 管理服务编写正常、校验失败、凭据脱敏、SSRF、探测失败和 STDIO 策略测试

## 3. AICore MCP 运行时

- [x] 3.1 扩展 MCP runtime 的 allowlist 语义：`['*']` 表示全部、空列表表示无工具、具体列表按原始名称精确筛选，拒绝混合 wildcard
- [x] 3.2 保持 `tool_namespace` 前缀逻辑，校验最终工具名并提供稳定的选择/转换错误
- [x] 3.3 将 `MCPConfig.timeout` 传递至 FastMCP Client 或 transport，并补充超时配置测试
- [x] 3.4 核对 MCPAdapter/FastMCP 生命周期，确保 discovery、Agent 工具调用和 `aclose()` 的资源范围正确
- [x] 3.5 更新 AICore MCP 规格与单元测试，覆盖 wildcard、空集合、未知工具、namespace 冲突和超时

## 4. Agent 编辑态与绑定

- [x] 4.1 将 Agent 编辑态 MCP 配置从 `mcp_ids` 迁移为 `mcp_bindings` JSON，兼容旧数据并将旧 ID 转换为 `allowed_tools: ['*']`
- [x] 4.2 更新 Agent 请求/响应 Schema、服务、ORM 和文档校验 MCP 绑定结构及 wildcard 规则
- [x] 4.3 实现 MCP 绑定实时 discovery 查询，并在保存前校验 MCP 存在、启用状态和 namespace
- [x] 4.4 更新 Agent 编辑态、复制、删除和权限相关测试，覆盖 wildcard、子集、空集合和旧数据兼容

## 5. 发布快照与执行装配

- [x] 5.1 更新 Agent draft/published snapshot 结构，保存安全可重建的 MCP 连接配置、`tool_namespace` 和原始工具白名单，不保存明文凭据或运行时对象
- [x] 5.2 在发布前实时发现 MCP 工具，校验 disabled/deleted MCP、具体工具缺失、wildcard 语义和所有最终工具名唯一性
- [x] 5.3 在 execution assembler 中从发布快照构造 `MCPConfig`，解析执行期凭据，创建 MCPRuntime，按绑定获取工具并在 finally 中关闭
- [x] 5.4 处理 MCP 发现/装配/调用错误为稳定业务错误和平台事件，禁止泄露下游凭据或堆栈
- [x] 5.5 为发布、快照不可变性、运行时装配、工具冲突和资源释放编写测试，并补充必要的集成测试标记

## 6. 前端 Agent 与 MCP 管理

- [x] 6.1 增加 MCP 管理 API 客户端、列表/编辑表单、启停和实时 discovery 交互；展示原始工具名并掩码凭据
- [x] 6.2 更新 Agent 编辑器的 MCP 绑定结构，选择 MCP 后仅在打开工具选择器时实时拉取工具
- [x] 6.3 实现全选映射为 `allowed_tools: ['*']`、部分选择保存原始名称、空选择保存空列表，并显示加载/失败状态
- [x] 6.4 更新前端类型、API mock/测试和 Agent 编辑器回归测试，确保不向后端提交 namespace-prefixed 工具名

## 7. 文档、检查与兼容验证

- [x] 7.1 同步 `docs/business.md`、`docs/architecture.md`、Agent/MCP 模块文档中的配置、发布和运行边界
- [x] 7.2 运行后端导入检查：`backend/.venv/bin/python scripts/check_imports.py`
- [x] 7.3 运行非集成后端测试：`backend/.venv/bin/python -m pytest tests/ -m "not integration" -v --tb=short`
- [x] 7.4 运行前端类型检查、构建和相关测试，确认 MCP 编辑与 Agent 绑定流程可用
- [x] 7.5 复核依赖锁定的 LangChain/FastMCP 版本及 MCPAdapter beta API，记录升级回归要求
