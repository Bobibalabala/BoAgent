## 1. 依赖与模块骨架

- [x] 1.1 确认并增加当前 LangChain 官方 MCP 集成所需的后端依赖和版本约束，保持现有模型与工具依赖兼容
- [x] 1.2 创建 `boagent.core.aicore.mcp` 最小模块结构、公共导出和设计文档，定义绝对导入路径

## 2. 配置与错误契约

- [x] 2.1 实现 `MCPConfig`，覆盖 MCP 标识、transport 判别、HTTP/stdio 连接参数和可选稳定 `tool_namespace`，并校验传输字段
- [x] 2.2 实现稳定的 MCP 配置、连接/发现、工具选择、工具转换和资源释放错误类型

## 3. MCP Runtime 与工具目录

- [x] 3.1 实现 MCP Runtime 创建逻辑，使用官方 `MCPAdapter` 建立连接并管理异步生命周期
- [x] 3.2 实现 `aget_tool_catalog()`，返回 MCP Server 全部工具的原始名称、描述和输入 Schema，并处理发现失败
- [x] 3.3 实现 Runtime 内部目录复用策略，使同一 Runtime 的目录查询和可执行工具装配不重复进行不必要的发现

## 4. 工具筛选与 LangChain 适配

- [x] 4.1 实现 `aget_tools(allowed_tools)`，支持 `None` 全部暴露、空集合不暴露和按原始工具名精确筛选
- [x] 4.2 对白名单中不存在的工具严格报错，并保证筛选发生在命名空间处理之前
- [x] 4.3 应用 `tool_namespace` 生成最终 LangChain 工具名，校验名称并保留原始工具的调用、描述和参数 Schema
- [x] 4.4 确认返回的工具可通过 `ainvoke()` 调用对应 MCP Server，并正确传递 MCP 执行错误

## 5. 工厂与资源释放

- [x] 5.1 实现 `MCPFactory.create()`，将初始化失败转换为稳定 AICore MCP 错误
- [x] 5.2 实现 `aclose()` 和异常清理路径，释放 Session、Transport、HTTP 资源或本地进程且不覆盖原始异常
- [x] 5.3 明确 Runtime 生命周期覆盖工具发现、Agent 构造和 Agent 执行，补充使用示例说明 Agent Builder 只消费 `list[BaseTool]`

## 6. 测试与检查

- [x] 6.1 为配置校验、命名空间和错误类型编写单元测试
- [x] 6.2 使用 MCP Client/Adapter 替身测试完整工具目录、默认全量、空白名单、精确白名单和未知工具错误
- [x] 6.3 测试工具重命名、输入 Schema/描述保留、异步调用和 MCP 执行错误传播
- [x] 6.4 测试 Runtime 关闭和失败清理路径，真实 MCP Server 测试标记为集成测试或不纳入非集成测试
- [x] 6.5 运行后端非集成测试、导入检查和项目代码规范检查，确保现有 AICore Tool/Model 测试不回归

## 7. 显式连接配置重构

- [x] 7.1 将 `MCPConfig.target` 重构为 transport 判别和 URL/stdio 等显式连接字段，校验互斥配置并保持 `tool_namespace` 稳定
- [x] 7.2 让 `MCPFactory` 根据配置在 AICore 内部创建 FastMCP Transport/Client/Adapter，并支持执行期 `auth` 注入
- [x] 7.3 更新 MCP 文档、规格和测试，覆盖 SSE、Streamable HTTP、stdio 配置及认证不泄露
- [x] 7.4 使用显式 SSE 配置验证现有 JetBrains MCP Server 的工具发现、白名单筛选和只读工具调用
