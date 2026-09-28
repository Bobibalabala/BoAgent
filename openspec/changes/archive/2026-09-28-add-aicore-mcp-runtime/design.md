## Context

当前 `core/aicore/tool` 已能把平台自有 `BaseAgentTool` 转换为 LangChain `StructuredTool`，但 AICore 尚无 MCP 运行时。仓库架构要求 AICore 只接收调用方解析好的运行时配置和依赖，不查询 `modules/*` 或业务 ORM；执行装配层未来会从 MCP 管理模块和 Agent 绑定配置得到输入。

本变更采用 LangChain 官方 MCP 集成作为底层连接与工具转换能力。AICore MCP 的产物是 LangChain 可执行工具，供未来 Agent Builder 合并后绑定到具备工具执行循环的 Agent。工具目录查询和 Agent 工具装配需要区分：前者返回 MCP 当前发现的完整工具描述，后者返回应用白名单和命名空间后的可执行工具。

## Goals / Non-Goals

**Goals:**

- 定义 AICore MCP 的运行时配置、工厂和运行时接口。
- 创建 MCP 客户端并发现 MCP Server 的全部工具。
- 提供全部工具目录，使用原始 MCP 工具名、描述和输入 Schema。
- 接收 Agent 绑定传入的 `allowed_tools`，按原始工具名精确筛选。
- 在 MCP 配置中支持可选稳定 `tool_namespace`，将筛选后的工具转换为带命名空间的 LangChain 工具。
- 返回可直接传给 Agent Builder / LangGraph 工具执行节点的 LangChain `BaseTool` 集合。
- 管理本次 MCP Runtime 的异步资源释放。
- 为配置错误、连接/发现失败、工具筛选失败和工具名转换失败提供稳定 AICore 错误边界。

**Non-Goals:**

- 不实现 MCP 管理模块、Agent 管理模块、数据库 ORM 或持久化。
- 不从 `mcp_id` 查询业务数据或解析用户权限。
- 不实现 Agent Builder、Agent 执行循环、LangGraph 图、审批、预算、审计或 WebSocket 事件。
- 不实现 MCP resources、prompts、sampling、elicitation 或复杂 OAuth 管理流程；认证依赖由调用方以已解析配置/Client 提供。
- 不在本变更中实现跨 MCP 和内置工具的全局名称冲突校验；该校验属于最终 Agent 装配阶段。

## Decisions

### 1. 使用 LangChain 官方 `MCPAdapter` 作为底层适配

AICore MCP 依赖当前 LangChain 官方 MCP 集成（`langchain.mcp.MCPAdapter`）及其 FastMCP 客户端能力。AICore 不复制 MCP 协议握手、传输和工具调用逻辑，只在其上实现平台所需的目录查询、白名单筛选和命名空间处理。

备选方案是直接依赖 MCP Python SDK 并自行转换为 LangChain Tool；这会重复协议到工具的适配逻辑，且后续容易偏离 LangChain 官方生命周期和内容转换行为，因此不采用。

### 2. AICore MCP 直接以 LangChain Tool 为输出

MCPRuntime 的可执行工具接口返回 `list[langchain_core.tools.BaseTool]`。Agent Builder 只接收已经合并的 LangChain 工具，不区分内置工具和 MCP 工具。MCPRuntime 不负责创建 Agent 或驱动模型-工具循环。

备选方案是引入平台自有的 MCPToolRuntime 再增加一层 LangChain 适配；这会扩大第一阶段协议，暂不采用。

### 3. 连接配置和命名空间放入同一个 `MCPConfig`

`MCPConfig` 表示 AICore 装配 MCP Runtime 所需的完整显式连接配置，包含 `transport`、URL 或 stdio 进程参数、普通 headers、超时和 `tool_namespace`。它不包含 `target`、FastMCP Client 或 MCPAdapter。数据库来源和字段归属由未来 MCP 管理模块负责，AICore 不映射数据库实体。

`MCPFactory` 根据 `MCPConfig` 在内部创建 FastMCP Transport/Client，再交给官方 `MCPAdapter`。执行期认证通过 `create(config, auth=...)` 注入，不进入持久化配置或安全诊断表示。

`allowed_tools` 不放入 `MCPConfig`，而作为 `aget_tools(allowed_tools)` 的调用参数，表示某次 Agent 绑定允许暴露的工具。这样同一 MCP 可以被不同 Agent 以不同白名单使用。

### 4. 工具目录和可执行工具使用两个接口

运行时提供：

- `aget_tool_catalog()`：发现并返回 MCP Server 当前全部工具描述，原始工具名用于配置 `allowed_tools`。
- `aget_tools(allowed_tools)`：发现/复用目录，按原始名称精确筛选，应用 `tool_namespace`，返回可执行 LangChain Tools。

`allowed_tools=None` 表示全部暴露，`allowed_tools=[]` 表示明确不暴露任何工具。配置中不存在的工具名属于装配错误，不静默忽略。

### 5. 先筛选后命名

筛选始终匹配 MCP Server 的原始工具名，再应用命名空间：

```text
original tool name → allowed_tools filter → tool_namespace rename
```

命名空间为空时保留原名；非空时使用 `{tool_namespace}_{original_name}`。`tool_namespace` 的最终值由 MCP 配置创建时手动设置或生成后持久化，运行期不根据 URL、名称或 ID 动态重算。

### 6. 运行时生命周期覆盖工具使用

MCP Runtime 提供异步资源释放接口 `aclose()`。调用方必须让 Runtime 覆盖工具发现、Agent 构造和实际 Agent 执行的生命周期，然后关闭 Runtime。AICore 不创建跨用户、跨会话的全局可变 MCP Runtime。

由于 MCP 网络客户端是异步的，第一阶段只要求异步工具目录和工具装配接口，不为了同步表面对事件循环进行阻塞封装。

## Risks / Trade-offs

- [官方 `langchain.mcp` 仍是 beta API] → 将 LangChain MCP 依赖和适配代码集中在 AICore MCP 内，并通过 AICore 自己的稳定契约隔离上游变更。
- [MCP Server 工具目录可能在配置后变化] → `allowed_tools` 使用原始名称；装配时对不存在的白名单项严格失败，尽早暴露版本或配置不兼容。
- [单个 MCP 生成的工具名可能与其他工具冲突] → Runtime 校验自身生成名称；最终跨 MCP、内置工具的全局冲突校验留给 Agent 装配阶段，并禁止静默覆盖。
- [认证凭据可能泄露] → MCPConfig 只接受非秘密连接配置；执行期认证通过 Factory 参数注入，不记录秘密，不写入日志、快照或工具目录。
- [发现工具和实际调用需要连接生命周期] → 规定 `MCPRuntime` 在 Agent 执行结束后才关闭；通过单元测试覆盖关闭行为，并将真实 Server 测试标记为集成测试。

## Migration Plan

本变更新增 AICore 能力，不改变现有工具适配 API。先增加可选 MCP 依赖和 AICore MCP 单元测试，再由未来执行装配层调用 `MCPFactory`。若上游 MCP 集成不可用，可回滚新增依赖和 `core/aicore/mcp` 文件，不影响现有模型与工具功能。

## Open Questions

- Agent Builder 的具体实现（`create_agent` 或自建 LangGraph）不在本变更内，但必须接收 `list[BaseTool]`。
- 未来数据库层如何保存认证引用和如何为用户解析凭据，由 MCP 管理模块与 execution 另行确定。
