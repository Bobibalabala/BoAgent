## Context

当前 `backend/boagent/core/aicore/` 已实现模型和消息适配，但没有工具适配层。仓库架构要求 AICore 负责运行时对象构造，不依赖 `boagent.modules.*`；具体工具来源和业务实现由外部提供，Agent 创建阶段需要接收 LangChain 工具对象。

本设计将 `BaseAgentTool` 作为 BoAgent 自有的工具模板。外部工具提供方负责构造并注入该对象，`aicore.tool` 负责完整性校验，并将它转换为 LangChain `StructuredTool`。第一阶段同时提供一个放在 `boagent/builtin_tools/time/` 的平台级 UTC 时间工具，用于验证这条链路。

## Goals / Non-Goals

**Goals:**

- 定义不依赖 LangChain `BaseTool` 的 `BaseAgentTool` 平台模板。
- 强制工具名称、描述、Pydantic 参数 Schema 和执行方法完整。
- 支持同步 `run()` 与可选异步 `arun()`。
- 将合法工具转换为 LangChain `StructuredTool`，支持明确列出的初始化选项。
- 提供可选 `agent_tool` 装饰器作为静态函数工具的便捷声明方式。
- 保持 `aicore.tool` 不依赖具体内置工具目录和业务模块。
- 用 `builtin_tools/time` 验证内置工具如何实现和复用统一 UTC 时钟。

**Non-Goals:**

- 不在 AICore 中实现工具注册表、工具 ID 解析或 Python 模块扫描。
- 不在 AICore 中实现具体内置、HTTP 或 MCP 工具逻辑。
- 不实现工具管理数据库、API、权限、审批、调用限额或 Agent 执行循环。
- 不在本变更中引入 LangGraph、DeepAgents 或新的外部依赖。
- 不将共享的有状态 LangChain 工具实例作为全局单例保存。

## Decisions

### 1. 使用平台模板再适配 LangChain

`BaseAgentTool` 保存 `name`、`description`、`args_schema`、`return_direct` 等平台工具信息，并提供 `run()` 与可选 `arun()`。它不继承 LangChain `BaseTool`，避免工具实现直接绑定 Agent 框架；工厂在边界处创建 `StructuredTool`。

备选方案是让每个内置工具直接继承 LangChain `BaseTool`。该方案实现短，但会把 LangChain 类型传播到工具来源和未来自定义 Agent，因此不采用。

### 2. 以 Pydantic 模型作为输入 Schema

`args_schema` 使用 Pydantic `BaseModel` 类型。校验器检查模型生成的 JSON Schema：根对象、参数类型、参数描述、required 语义和额外参数策略必须完整。这样同一 Schema 可用于运行时校验和 LangChain 工具描述。

允许未来增加 JSON Schema 适配，但第一阶段不同时维护多种 Schema 表达。

### 3. 使用 StructuredTool.from_function 进行转换

工厂根据是否存在同步和异步执行方法，将 `run` 映射为 `func`、将 `arun` 映射为 `coroutine`，并传递 `name`、`description`、`args_schema`、`return_direct` 及明确支持的响应/错误处理选项。LangChain 已提供参数校验和 invoke/ainvoke 统一能力，因此不手写另一套 BaseTool 子类。

不开放任意 LangChain `**kwargs`，避免拼写错误和 LangChain 升级造成隐式 API 泄漏。

### 4. 在转换前严格失败

工具定义在转换入口立即校验。缺少名称、描述、Schema、参数描述或执行入口时抛出 AICore 工具定义错误，并指明工具和字段。这样问题在 Agent 装配前暴露，而不是模型第一次调用时才暴露。

### 5. 工具来源与适配层分离

`aicore.tool` 只接收已经创建的 `BaseAgentTool`。平台级工具放在 `boagent/builtin_tools/`，业务专属工具未来放在相应模块；它们不被 AICore 反向导入。工具 ID、注册表和业务配置留给外部工具提供方和工具管理模块。

### 6. 时间工具复用现有 UTC 时钟

`builtin_tools/time` 不直接操作 `datetime`，复用 `boagent.core.common.clock` 的 UTC 函数，以遵守仓库统一时间约定并避免重复实现。时间工具使用无参数 Pydantic object Schema，提供同步和异步入口，二者返回格式一致。

## Risks / Trade-offs

- **[LangChain API 演进]** `StructuredTool.from_function` 的参数可能变化 → 将 LangChain 调用集中在单一工厂中，并仅暴露项目明确支持的适配选项。
- **[同步工具阻塞事件循环]** 同步 `run()` 可能执行阻塞 I/O → 工具提供方优先实现 `arun()`；AICore 不在本变更中替工具业务自行决定线程池策略。
- **[Schema 描述不完整]** 模型可能错误选择或调用工具 → 注册/转换前递归校验参数 Schema，缺少描述直接失败。
- **[工具实例状态污染]** 共享工具实例可能混用配置或依赖 → 转换在 Agent 装配时执行，外部提供方负责实例生命周期，不建立跨会话全局工具实例。
- **[内置工具位置扩展]** 工具可能来自不同目录 → AICore 只依赖 `BaseAgentTool` 契约，不依赖实现路径；未来通过外部注册或组合根注入。
- **[时间测试不稳定]** 测试直接比较瞬时值可能产生偶发失败 → 测试使用格式、UTC 标识和可控时钟替身验证，不依赖固定当前时间。

## Migration Plan

本变更为新增能力，不改变现有模型和消息 API。实施顺序为：先建立 AICore Tool 模板、校验和转换入口，再新增时间工具和测试，最后运行导入检查及全部非集成测试。若实现验证失败，可删除新增 `aicore/tool` 和 `builtin_tools/time` 文件，不涉及数据库迁移或已有数据回滚。

## Open Questions

- `agent_tool` 装饰器最终是否返回 `BaseAgentTool` 实例，还是返回一个可延迟创建实例的定义对象，可在实现时依据 LangChain 装饰器兼容性确定；两者都必须经过相同校验。
- 未来是否需要支持 JSON Schema 作为 `args_schema` 的直接输入，当前暂限定 Pydantic 模型以保持接口简单。
- 时间工具最终返回 UTC ISO 字符串还是包含日期、时间和 ISO 值的结构化对象，实施时选择一种并在测试中固定契约。
