# AICore MCP 运行时

`aicore.mcp` 将调用方提供的显式 MCP 连接配置转换为可供 Agent 装配的 LangChain 工具。

## 运行时边界

- `MCPConfig` 接收 MCP 标识、传输类型、URL 或 stdio 进程参数、普通连接 headers 和稳定的 `tool_namespace`。
- `MCPFactory` 根据 `MCPConfig` 在 AICore 内部创建 FastMCP Client/Transport，再创建官方 `MCPAdapter`。
- 执行层可通过 `MCPFactory.create(config, auth=resolved_auth)` 注入短生命周期认证依赖；认证不会写入配置诊断信息。
- `MCPRuntime.aget_tool_catalog()` 获取 MCP Server 全部工具描述。
- `MCPRuntime.aget_tools(allowed_tools)` 按原始工具名筛选并应用命名空间，返回 `list[BaseTool]`。
- Runtime 的生命周期必须覆盖工具发现、Agent 创建和 Agent 执行，执行结束后调用 `aclose()`。

支持的 `transport`：

- `sse`：使用 `url`，可配置 `headers` 和执行期 `auth`。
- `streamable_http`：使用 `url`，可配置 `headers` 和执行期 `auth`。
- `stdio`：使用 `command`、`args`、`env` 和可选 `cwd`，不使用 URL 或 headers。

`allowed_tools=None` 表示暴露全部工具，空集合表示不暴露工具。白名单中的名称必须是 MCP Server 的原始工具名。

## Agent 装配示例

```python
config = MCPConfig(
    mcp_id='company-docs',
    transport='streamable_http',
    url='https://example.com/mcp',
    headers={'X-Tenant': 'tenant-a'},
    tool_namespace='docs',
)
runtime = MCPFactory().create(config, auth=resolved_auth)
try:
    tools = await runtime.aget_tools(allowed_tools=binding.allowed_tools)
    agent = agent_builder.build(model=model, tools=tools, options=options)
    result = await agent.ainvoke(input_data)
finally:
    await runtime.aclose()
```

AICore MCP 不访问业务模块或数据库，也不负责凭据持久化、凭据引用解析、Agent 的模型-工具执行循环、权限、审批或审计。
