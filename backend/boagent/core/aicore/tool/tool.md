# AICore Tool 设计方案

## 1. 定位

`aicore.tool` 是 BoAgent 的 Agent 工具适配层。它接收一个已经由外部提供方创建的 `BaseAgentTool` 对象，将其校验并封装为 LangChain 工具对象，供 LangGraph、DeepAgents 或其他 Agent Builder 使用。

```text
外部工具提供方
  └── 创建 BaseAgentTool
          │
          ▼
core/aicore/tool
  ├── 校验工具定义
  └── 转换为 LangChain StructuredTool
          │
          ▼
Agent Builder
  ├── LangGraph
  └── DeepAgents
```

工具的具体实现、来源、注册方式和业务依赖不属于 `aicore.tool`。

## 2. 职责边界

### `aicore.tool` 负责

- 提供平台统一的 `BaseAgentTool` 工具模板；
- 约束工具名称、描述、参数 Schema 和执行方法；
- 校验工具定义是否完整；
- 将 `BaseAgentTool` 转换为 LangChain `StructuredTool`；
- 将明确支持的 LangChain 初始化参数传递给转换结果；
- 提供可选的 `agent_tool` 装饰器，作为创建工具模板的便捷方式。

### `aicore.tool` 不负责

- 实现具体的内置工具；
- 根据工具 ID 查找数据库记录；
- 扫描、导入或注册外部工具；
- 管理工具数据库记录和工具管理 API；
- 判断权限、审批、调用次数或费用限制；
- 驱动 Agent 的执行循环。

外部工具提供方负责创建或解析工具配置；`execution` 或 Agent Builder 负责选择和装配工具；`aicore.tool` 负责工具契约校验、类型特定模板实例化和 LangChain 适配。

### 2.1 工具来源与创建路径

工具运行时支持两种来源：

- `builtin`：由 `boagent/builtin_tools/registry.py` 显式注册工具类，调用方按固定 `tool_id` 获取并实例化；
- `http`：由调用方提供已校验的 HTTP 配置，使用 `HttpApiTool` 和动态 Pydantic 输入模型创建实例。

两条路径都在产生 `BaseAgentTool` 后进入相同的定义校验和 LangChain 转换流程。AICore 不访问工具数据库、不扫描业务模块，也不根据数据库字符串动态导入 Python 类；工具目录和发布流程由 `modules/tools` 负责。


`BaseAgentTool` 是 BoAgent 自己的工具模板，不直接继承 LangChain `BaseTool`。它描述一个工具的元数据和执行入口。

```text
BaseAgentTool
├── name
├── description
├── args_schema
├── return_direct
├── response_format
├── handle_tool_error
├── handle_validation_error
├── run()
└── arun()（可选）
```

### 必需内容

| 内容 | 说明 |
|---|---|
| `name` | Agent 和模型生成工具调用时使用的名称。 |
| `description` | 说明工具用途、适用场景和重要限制。 |
| `args_schema` | Pydantic 参数模型，生成并校验工具输入 Schema。 |
| `run()` 或 `arun()` | 至少实现一个实际执行入口。 |

### LangChain 适配选项

第一阶段保留与当前目标直接相关且稳定的参数：

- `return_direct`：是否直接将工具结果返回给用户，默认 `False`；
- `response_format`：工具结果使用 `content` 或 `content_and_artifact`；
- `handle_tool_error`：工具执行异常的 LangChain 处理策略；
- `handle_validation_error`：输入校验异常的 LangChain 处理策略。

这些字段只表达 Agent 工具行为，不包含业务工具 ID、凭据、权限或数据库信息。后续只显式增加已确认支持的 LangChain 参数，不开放未经校验的任意 `**kwargs`。

### 执行方法

- `run()` 是同步执行入口；
- `arun()` 是可选异步执行入口；
- 同时提供时，两者应具有一致的参数和语义；
- 只有异步方法的工具应能通过 LangChain 的 `ainvoke()` 执行；
- 工具执行方法返回字符串或 JSON 可序列化结果，不直接返回 ORM、HTTP Response、文件句柄或 SDK 对象。

## 4. 工具定义校验

在转换为 LangChain 工具之前必须完成校验，不能等到 Agent 第一次调用时才发现定义不完整。

### 工具级校验

- `name` 非空，且符合工具名称规则；
- `description` 非空，能够说明工具用途；
- `args_schema` 是有效的 Pydantic 参数模型；
- 至少存在一个有效的 `run()` 或 `arun()` 实现；
- LangChain 适配选项的取值合法。

### 参数级校验

由 `args_schema` 生成的 JSON Schema 必须满足：

- 根类型为 `object`；
- 每个参数有明确类型；
- 每个参数有非空描述；
- `required` 和默认值语义一致；
- 数组声明 `items`；
- 嵌套对象递归包含字段描述；
- 默认禁止未声明参数（`additionalProperties` 为 `false`）。

校验失败时抛出稳定的 AICore 工具定义错误，并指出工具和参数，例如：

```text
ToolDefinitionError:
tool 'search_documents' parameter 'query' is missing description
```

## 5. BaseAgentTool 到 LangChain 工具的转换

转换目标优先使用 LangChain `StructuredTool`，因为它已经提供参数 Schema、同步/异步入口和工具行为配置的标准实现。

```text
BaseAgentTool
    │
    ├── name             → StructuredTool.name
    ├── description      → StructuredTool.description
    ├── args_schema      → StructuredTool.args_schema
    ├── run              → StructuredTool.func
    ├── arun             → StructuredTool.coroutine
    ├── return_direct    → StructuredTool.return_direct
    └── 其他明确支持选项
    │
    ▼
StructuredTool（继承 LangChain BaseTool）
```

转换后的工具对象是 Agent 真正接收的对象：

```text
LangGraph:
  model.bind_tools(tools)
  ToolNode(tools)

DeepAgents:
  create_deep_agent(tools=tools)
```

`aicore.tool` 不负责调用 `bind_tools()`、创建 `ToolNode` 或创建 DeepAgents Agent；这些属于 Agent Builder。

## 6. agent_tool 装饰器

可以提供 `agent_tool` 装饰器作为静态函数工具的便捷入口：

```text
@agent_tool(...)
    │
    ├── 接收名称、描述、args_schema 和适配选项
    ├── 校验工具定义
    └── 产生可转换的 BaseAgentTool
```

装饰器用于声明和封装工具，不负责：

- 将工具 ID 解析为函数；
- 将工具写入数据库；
- 扫描外部工具目录；
- 创建全局共享的有状态 LangChain 工具实例。

动态工具（例如 HTTP 工具）也可以不使用装饰器，直接由外部构造 `BaseAgentTool` 后交给相同的转换入口。

## 7. 内置工具的位置与来源

具体内置工具不放在 `core/aicore/tool` 中。平台级内置工具放在与 `core` 同级的目录：

```text
backend/boagent/
├── core/
│   └── aicore/tool/       # 模板、校验、LangChain 转换
└── builtin_tools/         # 平台级内置工具实现
```

工具若依赖特定业务模块的 Service、Repository 或业务能力，则放在对应模块的工具目录，而不是 `builtin_tools`。

```text
平台通用工具       → boagent/builtin_tools/<name>/
业务模块专属工具   → boagent/modules/<name>/tools/
AICore 工具适配    → boagent/core/aicore/tool/
```

`aicore.tool` 不反向 import `builtin_tools` 或 `modules`。外部工具提供方负责：

1. 实现具体工具；
2. 创建 `BaseAgentTool`；
3. 按需要通过外部注册机制提供工具；
4. 在执行期将工具对象交给 `aicore.tool` 转换。

## 8. 内置时间工具

第一个平台级内置工具放在：

```text
backend/boagent/builtin_tools/time/
```

该工具使用 `BaseAgentTool` 实现获取当前 UTC 日期和时间的能力。

约束：

- 工具名称和描述完整；
- 使用无参数的 Pydantic object Schema；
- 提供同步和异步执行入口，语义保持一致；
- 复用 `boagent.core.common.clock` 的 `current_date()`、`current_time()` 或 `now_iso()`；
- 不在工具中直接操作 `datetime`，遵守项目统一 UTC 约定；
- 返回字符串或 JSON 可序列化结构；
- 该工具目录只保存工具实现，不在本阶段承担数据库和 API。

建议的运行时结果格式为包含日期、时间和完整 ISO 时间的结构化结果，或由工具契约明确约定的 UTC ISO 字符串；最终应保持同步、异步入口返回格式一致。

## 9. 对外 API 与工具管理的关系

未来的工具管理模块保存的是工具配置，而不是 `BaseAgentTool` 或 LangChain 工具对象。工具管理模块可以通过外部工具提供方得到工具的名称、描述和参数 Schema，并将其用于配置 API 和发布校验。

```text
工具实现 / 外部提供方
    → BaseAgentTool 定义
    → 工具管理模块保存配置实例
    → execution 读取发布快照
    → aicore.tool 转换为 LangChain 工具
    → Agent 绑定
```

数据库中的业务 `tool_id`、内置工具 ID 和模型使用的 `name` 是三个不同概念，不由 `aicore.tool` 处理。

## 10. 生命周期原则

`BaseAgentTool` 和转换后的 LangChain 工具对象原则上在 Agent 装配时创建，不作为跨用户、跨会话的有状态全局单例保存。

原因是工具对象可能持有：

- 工具配置；
- 请求客户端；
- 凭据或凭据解析结果；
- 可变缓存；
- 运行时依赖。

若外部工具需要释放连接或客户端，其生命周期由创建它的执行流程管理，`aicore.tool` 不负责把业务状态写入进程全局对象。

## 11. 建议的最小目录

```text
backend/boagent/core/aicore/tool/
├── __init__.py
├── base.py
├── factory.py
├── validation.py
├── errors.py
└── tool.md
```

第一阶段不预建具体工具实现、Registry、HTTP Client 或 MCP 目录。只有当对应职责真正落地时再增加文件。

## 12. 验收标准

- 合法的 `BaseAgentTool` 可以转换为 LangChain `StructuredTool`；
- 缺少名称、描述、参数 Schema 或执行方法时立即失败；
- 参数描述不完整时立即失败；
- `return_direct` 等支持的适配参数能正确传递；
- 同步和异步工具均能通过对应的 LangChain 调用入口执行；
- `builtin_tools/time` 能返回当前 UTC 日期与时间；
- AICore Tool 不依赖 `boagent.modules.*` 或具体内置工具目录；
- 工具来源和实现可以在不修改 `aicore.tool` 的情况下替换。
