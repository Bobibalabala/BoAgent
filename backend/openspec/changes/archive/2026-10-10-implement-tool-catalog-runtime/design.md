## Context

BoAgent 已有 `BaseAgentTool`、工具定义校验和 LangChain `StructuredTool` 转换能力，也已有 `boagent/builtin_tools/time` 作为平台级工具示例。Agent 编辑态目前只保存 `tool_ids`，运行时 spec 的 `tools` 固定为空，Execution 装配遇到非空工具配置会拒绝执行。项目还没有工具目录表、内置工具代码与数据库元数据的同步机制，或用户自定义 HTTP API 工具的运行时实现。

本变更横跨 `modules/tools`、`builtin_tools`、`core/aicore/tool`、Agent 发布快照和 Execution 装配。必须保持模块化单体边界：业务模块负责数据库、绑定、权限和配置解析；AICore 不访问业务数据库；内置工具实现不依赖数据库；HTTP 请求复用现有出站 HTTP 客户端。

## Goals / Non-Goals

**Goals:**

- 建立只包含 `builtin` 和 `http` 的 `tool_type` 契约及统一工具目录。
- 让内置工具以代码中固定的 `tool_id` 为身份，通过显式注册入口构建进程内类注册表，并在启动时增量同步数据库元数据。
- 让用户以受限配置创建 HTTP API 工具，使用动态 Pydantic 输入模型生成稳定的 `input_schema`。
- 让 Agent 发布时验证工具绑定并固化工具版本和运行配置，执行时分别从内置注册表或 HTTP 配置创建工具。
- 统一在生成 `BaseAgentTool` 后复用现有 Schema 校验和 LangChain 转换路径。
- 对凭据、URL、请求大小、超时和响应内容提供明确的安全边界。

**Non-Goals:**

- 本变更不实现 MCP 工具目录、MCP 绑定或 MCP 运行时改造。
- 不允许数据库保存 Python 类路径并据此动态导入代码。
- 不把工具实例、Agent 实例或含状态的 HTTP 客户端作为跨用户全局单例缓存。
- 不在 AICore 中实现工具 CRUD、数据库查询、权限判定或发布流程。
- 不在第一阶段支持任意 Python 类型、任意代码执行、复杂 JSON Schema 全量反向生成或用户上传 Python 工具。

## Decisions

### 1. 统一工具目录与两种类型

新增 `boagent_tools` 表，`tool_id` 为主键，`tool_type` 使用数据库约束限制为 `builtin` 或 `http`，`name` 建立全局唯一约束。公共字段保存 `tool_id`、`tool_type`、`name`、`description`、`input_schema`、启用状态、实现可用状态、版本和时间信息；HTTP 专属 URL、method、参数映射、响应策略和凭据引用放入受校验的 `config` JSON。

内置工具的 `tool_id` 由代码提供且不可修改，例如 `tool.time.get_current_time`；自定义 HTTP 工具由平台生成稳定 ID，创建后也不修改。数据库不保存模块路径或类名。

选择单表而不是按类型拆表，是因为前端工具目录、Agent 绑定和发布快照需要统一查询，且当前只有两种类型。用 JSON 保存 HTTP 专属配置避免为内置工具增加大量空列；工具类型相关的结构校验仍由应用层完成。

### 2. 显式内置注册入口与启动同步

`boagent/builtin_tools/registry.py` 提供明确的内置工具类集合。启动时由 Tools 模块读取该集合，先校验每个类的固定 `tool_id`、工具契约和转换能力，再在同一事务内按 `tool_id` upsert 工具目录记录。只同步代码拥有的元数据字段：`name`、`description`、`input_schema`、实现可用状态和必要的版本/更新时间；不覆盖 `tool_id`、`tool_type`、创建者或创建时间。

同步只更新真正变化的字段，Schema 比较使用规范化 JSON。代码中已经不存在的内置记录不删除，而标记为不可用并禁止新绑定，以保留历史 Agent 和审计记录。同步成功后才原子替换进程内 `tool_id -> ToolClass` 注册表。重复 ID、类型冲突、名称冲突或定义非法时启动失败并给出明确错误。

选择显式入口而非任意目录扫描，是为了避免辅助类、测试类或导入副作用进入生产注册表，并让遗漏的工具在代码审查中可见。

### 3. HTTP 工具使用数据库配置实例化

Tools 模块把 HTTP 工具记录解析成 `HttpToolConfig`，根据受限的参数定义调用 Pydantic `create_model()` 构建动态输入模型，并用生成的模型 Schema 与持久化 `input_schema` 一致性校验。参数名必须是合法 Python 标识符且不能是关键字；类型来自平台白名单；每个字段必须有描述，额外属性默认拒绝。

`HttpApiTool` 是固定实现的 `BaseAgentTool` 模板。其实例的 `name`、`description`、动态 `args_schema` 来自工具配置，执行逻辑负责根据参数映射构造 query/path/header/json 请求，调用 `AsyncHttpClient`，按响应策略返回字符串或 JSON 可序列化结果。HTTP 工具不生成或执行 Python 代码。

选择保存参数定义并同时保存生成后的 JSON Schema，是为了在运行时可靠重建 Pydantic 模型，同时为前端和模型提供稳定的标准 Schema。第一阶段只支持有限参数位置和基础类型，后续扩展需新增明确契约。

### 4. AICore 只负责运行时工具构造后的统一适配

AICore 提供区分职责的构造入口：内置路径接收已注册的工具类并实例化，HTTP 路径接收已解析的 `HttpToolConfig` 并创建 `HttpApiTool`。两条路径都在产生 `BaseAgentTool` 后调用同一套 `validate_tool()` 和 `to_langchain_tool()`。AICore 不查询 `boagent_tools`，不导入业务模块，也不扫描 `builtin_tools`。

这样既表达了两种来源的不同创建方式，又避免在 LangChain 适配层增加数据库或业务依赖。统一结果仍是可绑定到 Agent 的 `StructuredTool`。

### 5. Agent 发布快照和运行时解析

Agent 发布服务在发布时按 `tool_ids` 查询目录并校验：工具存在、启用、类型合法、内置实现已注册、HTTP 配置有效且 Schema 可重建。快照保存每个工具的 `tool_id`、`tool_type`、版本，以及执行所需的非秘密元数据和配置；凭据只保存引用，不保存秘密值。

Execution 使用发布快照而不是当前草稿或实时目录：`builtin` 通过进程注册表取得类并实例化，`http` 通过快照配置创建 HTTP 工具，之后把结果交给 Agent Creator。工具定义更新只影响之后的发布版本，保证已发布版本可复现。若旧内置实现被删除，必须保留兼容实现或使对应版本明确失败，不能静默替换为其他工具。

### 6. HTTP 出站安全

HTTP 工具复用 `core/infra/http_client`，但在 Tools/Execution 装配边界增加协议和地址策略：仅允许 HTTP(S)，限制重定向、超时、响应大小和请求体大小，并拒绝回环、链路本地、私有网段和云元数据地址，或按部署策略使用显式域名白名单。认证配置只保存加密凭据引用，运行时短暂解析并注入请求，日志和快照脱敏。

选择在工具层补充策略，是因为底层 HTTP Client 是通用基础设施，当前不拥有工具的租户、权限和出站策略上下文。

## Risks / Trade-offs

- [启动同步依赖数据库可写] → 在数据库初始化后执行同步；同步失败阻止应用宣告就绪，避免目录和内存注册表不一致。
- [工具名称全局唯一导致不同用户无法复用同名 HTTP 工具] → 第一阶段明确采用全局唯一模型；如未来需要租户作用域，必须连同 Agent 绑定、模型工具名和 API 契约一起扩展。
- [内置工具元数据变化可能影响模型行为] → 记录版本并在发布快照固化元数据；旧发布版本继续使用原 tool_id 和兼容实现。
- [动态 Schema 与 Pydantic 版本演进不一致] → 持久化规范化 Schema 和受限参数定义；启动/发布时重新构建并校验，不通过则拒绝绑定。
- [用户配置 URL 形成 SSRF 或敏感数据泄露] → 地址范围、协议、重定向、大小和超时校验；凭据引用化并对日志、快照、错误信息脱敏。
- [HTTP 外部服务不稳定拖慢 Agent] → 复用统一超时、响应上限和错误类型；默认不对非幂等请求自动重试。
- [工具绑定表与现有 `tool_ids` JSON 并存造成重复来源] → 第一阶段以现有 Agent 字段为兼容入口，由发布服务统一解析；关系表迁移作为后续独立变更，不在本次同时引入双写。

## Migration Plan

1. 增加 Tools 模块表、迁移、文档和读取/写入能力；部署时创建空工具目录。
2. 为现有内置工具增加固定 `tool_id` 和显式注册入口；首次启动同步其元数据。
3. 上线 HTTP 工具配置校验与 CRUD，旧 Agent 不绑定新工具时行为不变。
4. 接通 Agent 发布快照中的 `tools`，再启用 Execution 的两种工具解析路径。
5. 失败回滚时可关闭工具装配并保留工具表；已有 Agent 的 `tool_ids` 和旧 spec 文件不删除。数据库迁移回滚只撤销新增表/字段，不回滚用户创建的 HTTP 配置数据，生产回滚前需先停用相关绑定。

## Open Questions

- HTTP 工具的凭据引用是否复用现有加密字段/凭据模块，还是在 Tools 模块增加独立凭据表。
- URL 安全策略默认采用全局拒绝私网加租户域名白名单，还是仅由部署配置提供允许域名。
- 工具绑定是否在本变更中继续使用 Agent 的 `tool_ids` JSON，还是提前引入 `boagent_agent_tools` 关系表；本设计暂定继续兼容现有字段。
