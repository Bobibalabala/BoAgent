## Why

BoAgent 的 AICore 已能将自有工具转换为 LangChain 工具，但尚无 MCP 运行时适配能力。需要让 Agent 装配流程能够发现 MCP 工具、按绑定配置限制可暴露工具，并将可用工具提供给 Agent，同时保持 MCP 工具命名稳定且避免冲突。

## What Changes

- 新增 AICore MCP 配置、运行时与创建入口，接收调用方已解析的 MCP 连接信息，不访问业务数据库。
- 提供发现 MCP 全部工具的运行时接口，供 Agent 管理流程查询工具目录。
- 提供按 Agent-MCP 绑定的 `allowed_tools` 精确筛选工具的能力；未设置时默认暴露全部，空列表表示不暴露任何工具。
- 支持 MCP 配置中的可选稳定 `tool_namespace`，将允许的 MCP 工具重命名为 Agent 可绑定的 LangChain Tools；未设置时保持原始工具名。
- 明确运行时输出可执行的 LangChain 工具，但 Agent Builder/Agent 执行循环本身不在本次范围内。
- 不实现 MCP 管理模块、Agent 管理模块、数据库表或业务授权逻辑。

## Capabilities

### New Capabilities
- `aicore-mcp-runtime`: AICore MCP 配置、工具发现、绑定白名单筛选、命名空间处理及可执行 LangChain 工具输出。

### Modified Capabilities

## Impact

- 影响 `backend/boagent/core/aicore/`，并新增相应测试和 AICore 设计文档。
- 后端依赖需增加当前 LangChain 官方 MCP 集成所需包；具体选型与版本约束在设计阶段确认。
- Agent 管理和 MCP 管理模块将来负责持久化各自配置，并在执行装配时将已解析输入传入 AICore；这些模块不属于本次改动。
