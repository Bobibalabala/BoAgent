## Why

当前 Agent 仅保存 `tool_ids`，但平台没有统一的工具目录、内置工具数据库同步机制，也没有将自定义 HTTP API 配置实例化为 Agent 工具的运行时链路。结果是工具配置可以被保存，却无法可靠校验、发布和解析执行。现在需要建立稳定的 `tool_id` 与 `tool_type` 契约，使项目内置工具和用户配置的 HTTP 工具能够以一致方式绑定 Agent，同时保留各自不同的实例化路径。

## What Changes

- 新增统一工具目录，`tool_type` 仅支持 `builtin` 和 `http`。
- 为工具目录建立持久化模型，约束 `tool_id` 主键、`name` 唯一，并保存描述、输入 Schema、启用状态、版本和来源相关配置。
- 为内置工具增加固定且不可修改的 `tool_id`，提供明确的内置工具注册入口和进程内 `tool_id -> tool class` 注册表。
- 应用启动时校验内置工具注册表，并将内置工具的 `name`、`description`、`input_schema` 等代码元数据增量同步到数据库。
- 新增通用 HTTP API 工具模板，根据数据库中的 HTTP 配置、名称、描述和输入定义动态构造 Pydantic 输入模型，并实例化为可供 Agent 使用的工具。
- 增加自定义 HTTP 工具的创建、更新、查询和启用校验能力，限制参数名称、类型、Schema 和请求配置的安全范围。
- 将 Agent 工具绑定、发布快照和运行时装配接通：内置工具通过内存注册表解析，HTTP 工具通过数据库/发布快照配置实例化，之后统一转换为 LangChain 工具。
- 保持 MCP 工具使用独立处理逻辑，本次不新增或修改 MCP 工具管理。

## Capabilities

### New Capabilities

- `tool-catalog`: 统一工具目录、工具类型、内置工具同步和自定义 HTTP 工具元数据管理。
- `http-agent-tool`: 根据受限的 HTTP 配置和动态输入模型构造可执行 HTTP Agent 工具。
- `agent-tool-runtime`: 校验 Agent 工具绑定、生成发布快照并按工具类型装配运行时工具。

### Modified Capabilities

- `aicore-tool-adapter`: 扩展工具创建契约，使内置工具类和 HTTP 工具配置可以通过不同工厂生成 `BaseAgentTool`，同时保持 LangChain 转换和校验边界。

## Impact

- 新增 `tools` 业务模块及其 ORM、Repository、Service、公开 Capability、API Schema 和数据库迁移。
- 修改 `builtin_tools` 内置工具定义，至少为现有时间工具补充固定 `tool_id` 和显式注册入口。
- 修改 `core/aicore/tool` 的创建接口，增加内置工具和 HTTP 工具的运行时构造支持，但不让 AICore 访问业务数据库。
- 修改 Agent 发布快照生成和 Execution Agent 装配流程，使 `tools` 不再固定为空数组。
- 使用现有数据库异步 API、Pydantic 动态模型能力和 `core/infra/http_client`；HTTP 工具需要补充 URL、凭据、超时、响应大小和 SSRF 等运行时安全校验。
- 需要新增工具目录、HTTP 工具、启动同步、Agent 绑定和运行时装配的单元及集成边界测试，并同步模块表结构和 API 文档。
