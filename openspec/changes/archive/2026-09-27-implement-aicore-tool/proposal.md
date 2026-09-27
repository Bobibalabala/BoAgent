## Why

BoAgent 已有统一的 AICore 模型和消息适配，但还缺少一个稳定的工具适配契约。内置函数、HTTP 工具以及未来的 MCP 工具需要能够提供统一的工具定义，并在 Agent 创建时可靠地转换成 LangChain 可绑定的工具对象；现在建立该边界可以避免工具实现、业务模块和 Agent 框架互相耦合。

## What Changes

- 新增 `aicore.tool` 工具适配能力，定义 BoAgent 自有的 `BaseAgentTool` 模板。
- 强制校验工具名称、描述、参数 Schema 以及同步/异步执行入口的完整性。
- 将合法的 `BaseAgentTool` 转换为 LangChain `StructuredTool`，支持 `return_direct` 等明确的 LangChain 工具选项。
- 提供可选的 `agent_tool` 装饰器，简化静态函数工具的声明和校验。
- 新增平台级 `builtin_tools/time` 内置时间工具，返回当前 UTC 日期和时间。
- 复用现有 `core.common.clock` 的 UTC 时间能力，不在工具中重复实现时钟逻辑。
- 将工具实现来源、工具注册、业务配置、权限和 Agent 装配留在 `aicore.tool` 之外。

## Capabilities

### New Capabilities

- `aicore-tool-adapter`: 定义工具模板、校验规则，以及到 LangChain Agent 工具对象的转换契约。
- `builtin-time-tool`: 提供可被 AICore 转换并绑定给 Agent 的当前 UTC 日期时间工具。

### Modified Capabilities

<!-- 本次不修改已有能力的对外需求。 -->

## Impact

- 新增 `backend/boagent/core/aicore/tool/` 代码和设计文档。
- 新增 `backend/boagent/builtin_tools/time/` 平台级内置工具。
- 新增 `backend/tests/core/aicore/tool/` 相关测试。
- 复用现有 `langchain-core` 和 `pydantic` 依赖，不引入新的 Agent 框架依赖。
- AICore 保持不依赖 `boagent.modules.*` 的架构约束；未来工具提供方通过已构造的 `BaseAgentTool` 与该适配层协作。
