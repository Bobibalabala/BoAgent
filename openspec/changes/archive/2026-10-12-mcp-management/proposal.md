## Why

BoAgent 已具备 AICore MCP 连接、工具发现和 LangChain 工具适配能力，但缺少可持久化的 MCP 管理入口，也无法在 Agent 编辑时按 MCP 实时选择工具。当前仅保存 MCP ID，不能表达工具白名单；同时多个 MCP 暴露同名工具时缺少稳定的命名空间前缀。现在补齐 MCP 管理和绑定契约，可以在不持久化易过期工具目录的前提下完成配置、探测、发布和运行时装配闭环。

## What Changes

- 新增 MCP 管理模块和单表 MCP 目录，保存连接传输、远程地址或 STDIO 参数、认证配置、`tool_namespace`、启用状态及可选的最近一次探测摘要。
- 支持 MCP CRUD 和实时工具探测；探测结果直接返回给调用方，不新增 MCP 工具目录持久化表。
- 创建 MCP 时自动生成符合工具命名规则的默认 `tool_namespace`：`code_<8位无中划线字符串>`，并允许后续编辑；校验其全局唯一性和格式。
- **BREAKING** 将 Agent 的 MCP 绑定从仅保存 `mcp_ids` 调整为绑定对象，保存 `mcp_id` 与 `allowed_tools`；`allowed_tools: ["*"]` 表示绑定该 MCP 当前全部工具，具体名称使用 MCP 原始工具名。
- Agent 编辑时支持实时探测已选 MCP 的工具并选择白名单；前端只展示原始工具名，不展示 `tool_namespace` 前缀。
- 发布和执行时重新发现 MCP 工具并校验白名单；运行时仅暴露允许的工具，并通过 `tool_namespace` 为工具名添加前缀，避免多个 MCP 工具重名。
- 明确凭据脱敏、远程地址 SSRF 防护、STDIO 管控和 MCP Runtime 生命周期边界；补齐 MCP 超时配置向底层客户端的传递。

## Capabilities

### New Capabilities

- `mcp-management`: 管理 MCP 连接配置、实时探测工具和安全返回探测结果。

### Modified Capabilities

- `agent-tool-binding`: 将 MCP 绑定从 ID 列表改为 `mcp_id` + `allowed_tools`，支持默认全部工具、实时选择和发布/执行校验。
- `aicore-mcp-runtime`: 支持 `allowed_tools: ["*"]` 的全部工具语义、运行时 namespace 前缀和有效超时配置。

## Impact

- 新增 `modules/mcp` 后端模块、数据库 ORM/仓储/服务/路由/Schema、迁移、模块文档和测试。
- 修改 `modules/agents` 的编辑态配置、草稿/发布快照、发布校验和执行装配；需要兼容或迁移已有 `mcp_ids` 数据。
- 修改 `core/aicore/mcp` 的配置转换、白名单校验、超时传递和测试；继续使用 `FastMCP Client` 与 `langchain.mcp.MCPAdapter`，不让业务模块直接依赖这些对象。
- 前端 Agent 编辑器增加 MCP 工具实时探测与选择交互；MCP 管理页面提供 CRUD 和探测操作。
- 影响 API、Agent 发布快照格式、数据库迁移、非集成测试和外部 MCP 集成测试。