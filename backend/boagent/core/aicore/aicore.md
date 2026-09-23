# AI Core

## 1. 定位

`aicore` 是 BoAgent 的 **Runtime Construction Kernel（运行时构造内核）**。它负责把已经解析好的运行时配置转换成可执行的 AI 能力对象，并提供 Agent 创建方式的稳定注册协议。

它不是业务模块，也不是业务配置仓库。`aicore` 中的模型、工具、Agent、MCP、Skill、Memory 和 History 都表示运行时能力，不表示对应的业务实体、数据库表或管理 API。

```text
modules/*
  管理业务配置、权限、版本和发布快照
        │
        ▼
modules/execution
  读取快照，决定本轮需要什么，驱动装配与执行
        │
        ▼
core/aicore
  根据配置创建运行时能力和 Agent
        │
        ▼
LangChain / LangGraph / DeepAgents / MCP SDK / Provider SDK
```

## 2. 依赖边界

### 允许依赖

`aicore` 可以依赖：

- Python 标准库和通用类型库；
- LangChain、LangGraph、DeepAgents 等 Agent 技术框架；
- MCP SDK 和模型供应商 SDK；
- 自身需要的通用协议、适配器和工具库。

### 禁止依赖

`aicore` 不得依赖：

- `boagent.modules.*`，包括 `models`、`tools`、`agents`、`mcp`、`skills`、`memory` 和 `execution`；
- 业务模块的 ORM、Repository、Service 或 HTTP Schema；
- 用户、租户和权限查询；
- 会话、消息和 Agent 业务表；
- 任何要求 `aicore` 主动访问业务数据库的配置加载逻辑。

`aicore` 的输入必须是调用方已经解析好的运行时配置、依赖对象或抽象端口。它不通过 ID 自己查询业务对象，也不根据当前用户自行决定授权。

这保证了 `core` 不 import `modules`，并使 `aicore` 能在没有业务模块的情况下独立测试和演进。

## 3. 统一构造模型

所有运行时能力遵循：

```text
RuntimeConfig → Registry / Builder → Runtime
```

```text
ModelConfig   → ModelRegistry   → LangChain Model
ToolConfig    → ToolFactory     → ToolRuntime
MCPConfig     → MCPFactory      → MCPRuntime
SkillConfig   → SkillLoader     → SkillRuntime
MemoryConfig  → MemoryProvider  → MemoryRuntime
HistoryConfig → HistoryStore    → HistoryRuntime
AgentConfig   → AgentFactory    → AgentRuntime
```

不同能力是否使用 Registry，取决于是否存在需要独立选择的多种实现；没有真实多态时使用 Factory、Loader 或 Provider，不为形式统一预建 Registry。Model 是当前明确需要 Registry 的能力，其他能力后续按实际实现差异决定。

### Config

配置对象是无业务 ORM 的、可传递的运行时输入。它可以包含 provider、类型、名称、选项、能力要求、超时和重试策略等信息，但不负责加载数据、鉴权或提交事务。

敏感凭据只能在装配所需的最短生命周期内以受控方式提供给 Builder，不得进入 Agent 快照、运行事件、日志、Checkpoint 或调试载荷。长期保存只使用加密凭据引用。

### Registry

当同一类运行时能力存在需要独立选择的多种实现时，Registry 按稳定的类型标识查找 Builder：

```text
(provider, model_kind) → ModelBuilder
implementation_type   → ToolBuilder（仅在确有多种工具实现时）
runtime_type          → AgentBuilder（仅在确有多种 Agent 创建方式时）
```

Registry 不是所有能力的必选层。Model 当前使用共用 `ModelRegistry`；其他能力可以直接使用 Factory、Loader 或 Provider，待真实实现差异出现后再引入对应 Registry。注册表只作为 aicore 的扩展点，不让具体供应商和框架分支散落在 `execution` 中。

### Builder

Builder 接收已经解析的配置和已经创建的依赖，返回对应 Runtime。Builder 不查询业务模块、不执行跨业务编排，也不负责把结果写入会话或执行记录。

Agent Builder 的概念输入如下：

```text
AgentConfig
  + ModelRuntime
  + list[ToolRuntime]
  + list[MCPRuntime]
  + list[SkillRuntime]
  + AgentOptions
        │
        ▼
AgentRuntime
```

Builder 负责知道 LangGraph ReAct Agent、DeepAgent 等技术实现需要哪些构造参数；调用方只根据 `runtime_type` 从 AgentRegistry 取得 Builder。

## 4. 各类运行时能力

### Model

Model 使用一个共用的 `ModelRegistry`，通过 `(provider, model_kind)` 选择模型 Builder。`model_kind` 当前支持 `chat` 和 `embedding`，因此同一个供应商可以注册不同的构造方式：

```text
(provider, model_kind)
  ('openai', 'chat')              → OpenAI Chat Builder
  ('openai', 'embedding')         → OpenAI Embedding Builder
  ('openai_compatible', 'chat')   → OpenAI-Compatible Chat Builder
  ('openai_compatible', 'embedding')
                                  → OpenAI-Compatible Embedding Builder
  ('anthropic', 'chat')           → Anthropic Chat Builder
  ('ollama', 'chat')              → Ollama Chat Builder
```

对 `execution` 暴露统一的创建入口：

```text
aicore.models.create(ModelConfig) → LangChain 模型实例
```

`ModelConfig` 是由调用方解析后的运行时配置，不是业务 ORM，至少包含：

```text
ModelConfig
├── provider             # openai / openai_compatible / anthropic / ollama
├── model_kind           # chat / embedding
├── model_name
├── credential           # 一次装配期间使用的已解析凭据
├── base_url             # openai_compatible 通常必需
├── options              # 经 Builder 支持的模型参数
├── timeout
└── retry_policy
```

Builder 直接返回 LangChain 的统一模型接口：

```text
model_kind = chat
    → LangChain BaseChatModel

model_kind = embedding
    → LangChain Embeddings
```

不额外引入 `ModelRuntime` 包装层。具体的 `ChatOpenAI`、`ChatAnthropic`、`OpenAIEmbeddings` 等类只在 aicore 的 Builder 中出现，`execution` 和 Agent Builder 只消费 LangChain 的统一接口。`model_kind` 必须在配置校验和类型标注中保持明确，避免将 Embedding 模型传给 Agent，或将 ChatModel 当作记忆嵌入模型使用。

`openai_compatible` 是独立的 provider 类型，表示使用 OpenAI API 协议、但服务地址和模型由配置提供的服务，例如模型网关、本地推理服务或企业内部兼容服务。它通常要求 `base_url`，但其 Builder 与固定的 `openai` Builder 分开注册，以表达不同的配置语义和能力边界。

Model Registry 只负责：

- 按 `(provider, model_kind)` 查找 Builder；
- 校验创建模型所需的基本运行时配置；
- 调用 Builder 并返回 LangChain 模型实例；
- 将初始化失败转换成稳定的 aicore 模型错误。

Model Registry 不负责查询 `modules/models`、解析业务模型 ID、判断 Agent 绑定关系、判断用户权限、保存凭据或执行模型请求。凭据由 `execution` 或其他调用方按当前租户和权限解析后，以短生命周期的 `ModelConfig` 传入；Registry 和 Builder 不持久化凭据。

只有当新增 provider 的参数映射、初始化算法或生命周期管理无法由现有 Builder 处理时，才新增独立 Builder/Registry 项；普通的模型名称、温度、Token 上限等参数差异不新增 Registry。

### ToolRuntime

把工具定义转换为可调用的运行时工具。它可以代表内置函数、HTTP 工具、Python 工具或已经归一化的 MCP 工具。

工具是否绑定、当前用户是否允许调用、是否需要人工审批、调用次数和费用是否超限属于 `execution` 及业务策略；ToolRuntime 只负责在获得调用许可后执行，并返回统一结果。

### MCPRuntime

管理 MCP 客户端连接和 MCP 能力到统一工具运行时的转换。MCP Server 的业务登记、凭据归属、连接授权和生命周期策略不在 aicore 中查询；调用方应将可用的 `MCPConfig` 和依赖传入。

### SkillRuntime

负责加载和暴露已经允许使用的 Skill 内容、提示片段或工作区文件。Skill 包的上传、版本、发布、扫描和租户权限由 `modules/skills` 管理；aicore 只处理运行时加载和注入所需的技术行为。

### MemoryRuntime 与 HistoryRuntime

这两个运行时对象为执行上下文提供历史和记忆能力的技术接口，例如窗口历史、摘要历史、检索器或格式化器。

- HistoryRuntime 面向会话消息历史；
- MemoryRuntime 面向工作记忆和长期记忆检索/注入；
- 数据所有权、用户可见性、删除、隐私和记忆提取策略由业务模块负责；
- aicore 不 import `ConversationORM` 或 `MemoryORM`，数据源通过抽象依赖传入。

### AgentRuntime

AgentRuntime 是已完成技术装配的可执行 Agent。它可以由 LangGraph、DeepAgents 或未来的其他实现产生，但对 `execution` 暴露平台定义的统一生命周期，而不是框架原始对象的业务 API。

## 5. 执行期装配时序

```text
ExecutionService
  │
  ├─ 1. 读取 AgentVersionSnapshot
  │      （不是可变草稿）
  │
  ├─ 2. 按快照配置请求 aicore 能力
  │      model / tools / mcp / skills
  │
  ├─ 3. 使用 ModelRegistry 创建 LangChain 模型
  │      (provider, model_kind) → ModelBuilder
  │
  ├─ 4. 按需要创建 history / memory runtime
  │      数据源和权限由调用方提供
  │
  ├─ 5. 从 AgentRegistry 获取 runtime_type 对应 Builder
  │
  ├─ 6. 把已创建的能力交给 Builder
  │      得到 AgentRuntime
  │
  ├─ 7. 加载当前会话历史、记忆、工作区和用户输入
  │      组装 ExecutionContext
  │
  └─ 8. 驱动 AgentRuntime
         invoke / stream / pause / resume / cancel
```

`execution` 负责“本轮需要什么以及什么时候运行”；`aicore` 负责“这些运行时对象如何被构造”。两者边界如下：

| 内容 | 所属 |
|------|------|
| 选择已发布 Agent 版本 | `modules/execution` |
| 选择本轮需要历史、记忆和工作区 | `modules/execution` |
| 将 provider 配置变成模型实例 | `core/aicore` |
| 将工具配置变成 ToolRuntime | `core/aicore` |
| 将 `runtime_type` 变成 Agent Builder | `core/aicore` |
| 检查租户、用户和 Agent 权限 | 业务模块 / `execution` |
| 组装 `ExecutionContext` | `modules/execution` |
| 驱动一轮、流式发送、保存结果 | `modules/execution` |

## 6. Agent 装配依赖与 ExecutionContext

Agent 的装配依赖和一次执行上下文不是同一个对象：

```text
AgentAssembly
  ├── ModelRuntime
  ├── ToolRuntime[]
  ├── MCPRuntime[]
  ├── SkillRuntime[]
  └── AgentOptions

ExecutionContext
  ├── user_input
  ├── history
  ├── memories
  ├── conversation
  ├── workspace
  ├── user / tenant context
  └── resource limits
```

模型、工具、MCP 和 Skill 通常参与 Agent 的构造。历史消息、检索到的记忆、当前输入、会话标识和资源限制描述的是一次具体执行，由 `execution` 在 Agent 创建前后按实现需要放入 `ExecutionContext`。不要把会话状态或用户数据固化在进程级 Agent 单例中，以免并发执行之间互相污染。

## 7. 框架适配与事件边界

LangChain 负责模型、工具和消息等适配时，相关适配器属于 aicore；LangGraph 负责状态图和循环时，相关 Agent Builder/Runtime 也属于 aicore；DeepAgents 是另一种可注册的 Agent 创建方式，而不是 execution 的特殊分支。

框架事件必须转换成平台事件，例如：

```text
RunStarted
MessageDelta
ToolCallRequested
ToolCallStarted
ToolCallFinished
ApprovalRequested
RunPaused
RunResumed
RunCompleted
RunFailed
RunCancelled
```

这些事件由平台定义，供 `execution` 推送、持久化和观测。LangGraph 的原始事件对象、供应商 SDK 异常和内部 Prompt 不应直接成为 WebSocket 协议或公共业务模型。

## 8. 生命周期、资源和错误

Runtime 的生命周期由装配它的执行流程管理：

1. 创建前校验配置能力和必需依赖；
2. 创建模型、工具、MCP、Skill、Memory、History 等运行时对象；
3. 创建 AgentRuntime；
4. 执行期间复用本轮实例，不跨用户和会话共享可变状态；
5. 在执行结束、取消或失败时释放需要释放的客户端和连接。

错误需要在 aicore 内部区分配置错误、能力不支持、实例化失败、调用失败和资源释放失败，并提供稳定的运行时错误类型。业务层将这些错误映射为自己的执行状态和 API/流式事件；aicore 不生成 HTTP 响应，也不直接决定重试、审批或补偿策略。

模型和工具还应支持超时、最大步骤数、Token/费用预算以及并发限制，但这些约束由调用方通过运行配置或 ExecutionContext 传入，不能依赖全局隐式状态。

## 9. 目录演进策略

当前只建立本目录和设计文档，不预建没有实现内容的 `contracts/`、`registries/`、`builders/`、`implementations/` 等空目录。具体能力开始实现时，再按已有职责创建最小文件：

```text
core/aicore/
├── __init__.py
└── aicore.md
```

后续某项能力落地时，可以在不改变稳定边界的前提下增加对应实现，例如模型 Registry/Builder、LangGraph Agent Runtime 或 MCP 适配器。实现必须保持绝对导入，并遵守后端代码规范。

## 10. 测试边界

aicore 的测试应优先使用不依赖业务数据库和外部服务的替身：

- Registry 是否按类型找到正确 Builder；
- Builder 是否将配置和依赖转换为正确 Runtime；
- Agent Builder 是否获得所需模型、工具和选项；
- 框架事件是否转换为平台事件；
- 配置缺失、能力不支持、超时和实例化失败是否产生稳定错误。

模型供应商、真实 MCP Server 和真实 Agent 图的测试属于集成测试；`execution` 负责的快照读取、上下文装配、取消/恢复和结果持久化则在 `tests/modules/execution/` 中测试。
