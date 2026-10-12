## Context

BoAgent 是模块化单体。当前 `core/aicore/mcp` 已使用 FastMCP Client、SSE/Streamable HTTP/STDIO transport 和 `langchain.mcp.MCPAdapter`，能够发现 MCP 工具并转换为 LangChain `BaseTool`；但尚无 `modules/mcp` 业务目录。Agent 编辑态目前仅保存 `mcp_ids`，发布和执行链路尚未形成 MCP 工具级白名单闭环。

本变更需要跨越 MCP 管理、Agent 配置与发布、Execution 装配、AICore 适配和前端编辑器。业务模块必须保存可重建的配置，不得保存 FastMCP、MCPAdapter 或 LangChain Tool 实例。MCP 工具目录是外部 Server 的动态能力，因此不建立工具缓存表；管理和 Agent 编辑通过实时探测获取工具，发布和执行边界再次校验。

## Goals / Non-Goals

**Goals:**

- 新增单表 MCP 目录，支持 CRUD、启用控制、凭据安全保存、传输配置和实时工具探测。
- 沿用 `tool_namespace` 作为 MCP 工具前缀，创建时生成 `code_<8位无中划线字符串>` 默认值并允许编辑、全局唯一。
- 将 Agent MCP 绑定表达为 `mcp_id` + `allowed_tools`；`["*"]` 表示当前 MCP 的全部工具，具体白名单使用 MCP 原始工具名。
- 在 Agent 编辑器中实时探测工具，显示原始工具名并保存选择；发布和执行时重新发现并校验。
- 运行时将选中的工具暴露为 `{tool_namespace}_{original_name}`，避免多个 MCP 的同名工具冲突。
- 继续把 LangChain MCP 适配隔离在 AICore，并补齐超时、资源释放、错误脱敏和安全校验。
- 保持发布快照不可变，并在快照中冻结 MCP 连接配置、namespace 和工具绑定语义，但不保存凭据明文。

**Non-Goals:**

- 不持久化 MCP 工具目录、工具 Schema 或探测历史明细表。
- 不在本变更实现 MCP resources、prompts 或任意 MCP 工具调用测试。
- 不实现普通用户可任意使用的 STDIO 沙箱；STDIO 的开放范围需由管理员策略限制。
- 不实现完整 OAuth 授权、刷新和用户授权管理；仅保留可扩展认证配置边界。
- 不引入独立 `langchain-mcp-adapters` 包，也不把 LangChain/FastMCP 对象暴露给业务模块。

## Decisions

### 1. 单表 MCP 配置

新增 `boagent_mcps`，保存 `mcp_id`、名称、描述、`tool_namespace`、transport、远程 URL 或 STDIO 参数、headers、认证配置、timeout、enabled、可选的最近探测摘要以及审计时间字段。删除 `implementation_available`、独立 `probe_status`、`tool_count`、`last_probe_error` 和 `version` 等字段；最近探测摘要若保存只作为展示信息，不作为工具真实性依据。

敏感凭据使用现有字段加密能力或凭据引用，API 响应只返回配置状态/掩码。远程 URL 复用并加强 HTTP 工具的 SSRF 校验。`tool_namespace` 使用 `^[A-Za-z_][A-Za-z0-9_]*$`，默认值由 8 位无中划线随机字符串生成，且全局唯一。

### 2. 实时发现而非工具目录表

新增 MCP 探测 action，连接 Server、调用 AICore 的 catalog 接口并返回原始工具名、描述和 input schema。Agent 工具选择器调用该 action；不把结果写入工具表。发布前和执行期必须重新发现，以处理 Server 工具动态变化。`allowed_tools` 只允许 `['*']` 单独出现，或保存非空的原始工具名集合；内部运行时把 `['*']` 转换为本次发现的全部工具，空列表表示不暴露工具。

### 3. Agent 绑定和快照

编辑态从 `mcp_ids` 迁移为 JSON `mcp_bindings`，每项为 `{mcp_id, allowed_tools}`。为兼容现有数据库，迁移时将已有每个 `mcp_id` 转成 `allowed_tools: ['*']`。发布快照保存解析后的 MCP 连接配置、配置版本语义所需字段、`tool_namespace` 和白名单，但不保存明文凭据；运行时凭据由执行上下文短期解析。多个绑定的最终工具名必须唯一，否则发布失败。

### 4. AICore 适配边界

保留 `MCPFactory` 创建 FastMCP transport/client、`MCPRuntime` 负责发现、白名单、namespace 和关闭、`MCPAdapter` 负责转换 LangChain 工具的职责。业务模块只使用平台 DTO/能力端口。将 `MCPConfig.timeout` 传递到 FastMCP Client/transport。AICore 接受显式 `allowed_tools`，将 `['*']` 在发现后展开，不改变底层通用配置对象的业务无关性。

### 5. 事务和接口

MCP 写操作使用现有 AsyncSession、BaseRepository 和 UnitOfWork；探测是外部 IO，不在仓储中执行。建议提供 `GET/POST/PATCH/DELETE /api/v1/mcps`、`POST /api/v1/mcps/{id}/test` 或 `/discover`，以及 Agent API 对应的绑定字段。探测响应严格脱敏并限制工具数量、Schema 大小和错误内容。

## Risks / Trade-offs

- [动态 Server 能力] Server 工具可能在编辑、发布、执行之间变化 → 三个边界都实时发现，并在发布/执行时拒绝缺失的白名单工具。
- [每次探测的延迟和可用性] 不保存目录意味着前端打开选择器依赖外部 Server → 设置连接超时、返回稳定错误，并可展示最近一次脱敏摘要但不把摘要当授权依据。
- [前缀冲突或非法名称] 外部工具名可能含不支持字符，或多个 MCP 生成重复暴露名 → AICore 校验最终名称，发布时对所有绑定做全局冲突校验。
- [beta 适配器变化] `langchain.mcp` API 可能变化 → 所有依赖集中在 AICore，固定并回归当前 LangChain/FastMCP 兼容版本。
- [SSRF] 服务器主动访问用户提供的远程地址 → 拒绝本地/内网目标，默认 TLS 校验，必要时增加域名出口白名单。
- [STDIO 执行风险] STDIO 会启动本地进程 → 第一版仅管理员配置或关闭，使用 command/args/env/cwd 白名单和超时/回收策略。
- [历史 Agent 数据] 已有 `mcp_ids` 与新绑定结构不兼容 → 数据迁移默认为每个旧 MCP 使用 `['*']`，并在发布/执行前重新校验。
- [探测结果可能包含恶意内容] 外部描述和 Schema 可能过大或包含提示注入 → 限制大小和深度，前端按普通数据展示，不将描述自动拼入系统提示。

## Migration Plan

1. 创建 `boagent_mcps` 迁移和 MCP 文档；增加 Agent `mcp_bindings` JSON 字段或将原字段迁移为新结构，并为旧记录填充 `['*']`。
2. 部署后端 MCP CRUD、实时探测、AICore `'*'` 语义和超时传递；旧 `mcp_ids` 读取可保留短期兼容，写入统一使用 `mcp_bindings`。
3. 更新 Agent 发布快照与执行装配，先在测试环境验证远程 Streamable HTTP/SSE；确认后开放 UI。
4. 回滚时保留数据库向前迁移；若回滚应用版本，旧应用读取迁移后的字段需使用兼容读取或先恢复应用再执行反向迁移。探测属于外部副作用，不需要回滚外部 Server。

## Open Questions

- 第一版 STDIO 是完全关闭，还是仅管理员并配置可执行文件白名单？默认设计按“仅管理员”保留接口能力。
- 凭据字段第一版使用 MCP 表内加密密文，还是接入现有/未来的通用 credential reference？设计允许两者之一，但实现必须保证 API 和快照不泄露明文。
- 最近一次探测摘要是否落在 MCP 单表中由产品决定；无论选择何者，都不能替代发布和执行期实时发现。