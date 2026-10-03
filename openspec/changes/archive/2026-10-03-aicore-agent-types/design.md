## Context

当前 `aicore.agent` 有 `AgentType`、Registry/Factory 和 React/Planning 的 dataclass 标识，但 Registry 返回的只是无行为对象，不能被后续装配代码调用来创建 Agent。目标是按平台行为类型返回真正的框架工厂 callable。

当前 Python 环境的 `langchain.agents.create_agent` 可直接创建工具循环 Agent，接收 model/tools 等参数；`langgraph.prebuilt.create_react_agent` 在本地 LangGraph 1.2.12 标记为 deprecated，故 React 使用 `create_agent`。Planning 使用 DeepAgents 的 `create_deep_agent`。DeepAgents 不在现有依赖中，需加入兼容版本并通过锁文件/API 检查验证，不能假定其接口。

## Goals / Non-Goals

**Goals:**

- 保持 `agent_type` 为 `react`、`planning` 等产品行为类型。
- Registry 根据类型返回真正可调用的 Agent factory。
- 调用 factory 时把模型、工具及经过框架支持的关键字参数传给底层工厂，并返回创建后的 Agent 对象。
- React 映射至 LangChain `create_agent`；Planning 映射至 DeepAgents `create_deep_agent`。
- 不在 AICore 缓存每轮/每 Agent 的可执行实例。

**Non-Goals:**

- 不驱动 Agent 的 invoke/stream，不组装用户输入、会话历史或 ExecutionContext。
- 不定义平台事件、ApprovalRequested、暂停恢复、checkpoint 生命周期、取消和结果持久化。
- 不创建业务 Agent 配置、HTTP API、数据库记录或前端类型选择。
- 不实现 DeepAgents 自己没有提供的自定义 planning loop；Planning 的行为以该依赖真实 factory 所提供能力为准。

## Decisions

### Registry 存储可调用 Creator

定义 `AgentCreator` 为接受框架工厂参数并返回 Agent 对象的 callable 类型（可用 Protocol 约束 `model`、`tools` 和显式支持参数，或用有明确返回类型的 callable alias）。Registry 保存 `Mapping[AgentType, AgentCreator]`；`get_creator(agent_type)` 返回同一工厂函数/可调用对象，而不是 Builder 描述对象。

替代方案：继续返回有 agent_type 属性的 dataclass。拒绝原因：不能直接传入模型和工具创建实际 Agent，正是当前发现的问题。

### 工厂参数透传，不接管装配

AICore creator 负责把调用方已经准备好的模型、工具和受支持的创建选项传给框架 factory，返回其结果。AICore 不查询或构造业务资源，也不执行 Agent。默认签名明确 `model`、`tools`；额外参数按底层工厂支持的接口透传，避免重复维护一份不完整的框架参数清单。

### React 使用 `langchain.agents.create_agent`

该入口可用且替代 deprecated 的 `langgraph.prebuilt.create_react_agent`。底层返回 LangGraph CompiledStateGraph；调用者通过 LangChain/LangGraph 统一工厂构造 ReAct 型工具循环。

### Planning 使用 DeepAgents factory

将与现有环境兼容的 `deepagents` 加入后端直接依赖，由 `create_deep_agent` 构造 planning 型 Agent。若锁定/API 验证发现与当前 LangChain/LangGraph 不兼容，必须在实现中止并先调整提案/依赖策略，不允许静默降级到 React 或伪造结果。

### Registry 不缓存 Agent 实例

默认注册 callable 本身是安全的；每次调用 callable 都委托底层工厂创建新 Agent。不得缓存 model/tools 绑定后的 Compiled Graph，避免跨 Agent 配置共享可变状态。

### 稳定错误边界

未知类型保持 `UnsupportedAgentTypeError`。底层创建 factory 抛出的错误应由 AICore Agent 初始化错误包装，保留异常链并避免把密钥内容放入主动生成的错误消息。错误包装不能屏蔽 `UnsupportedAgentTypeError`。

## Risks / Trade-offs

- [DeepAgents 版本与现有 LangChain 依赖不兼容] → 先解析锁依赖并在 venv 检查 `create_deep_agent` 签名，再确认版本；无法兼容则暂停，不强行升级全套框架。
- [底层 factory 参数随依赖升级变化] → AICore 只承诺 `model`、`tools` 核心参数，其他已支持关键字通过 callable 契约受控透传，并以本地兼容测试锁定行为。
- [Planning 的产品行为与 DeepAgents 默认能力不完全一致] → 文档明确 AICore 仅映射真实 DeepAgents factory，不声称自定义计划语义；后续再做行为规格。
- [可选依赖导入失败导致整个 aicore 无法 import] → DeepAgents 是已选定的正式类型实现，依赖作为必需运行依赖；锁定和导入检查保证部署时具备该依赖。

## Migration Plan

无数据库/API 数据迁移。将内部调用从 `get_builder()` 改为 `get_creator()`，并将现有 builder 标识类导出移除或保留兼容过渡（若仓库内无调用方，直接替换）。部署需要同步更新锁文件和后端依赖安装。

## Open Questions

- `create_deep_agent` 是否显式支持参数名 `tools`、`system_prompt` 等，以本地锁定版本 inspect/API 文档为准；适配层不得凭猜测映射。
- 如果 DeepAgents factory 的返回类型与 LangChain `create_agent` 不同，Creator 的返回注解应采用两者共同的可调用 Agent 协议或合理的联合类型，而不是强行假设为同一具体类。
