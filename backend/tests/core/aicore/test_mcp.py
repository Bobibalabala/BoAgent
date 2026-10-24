"""AICore MCP 运行时测试。"""

import pytest
from langchain_core.tools import StructuredTool
from langchain_core.tools import ToolException
from pydantic import BaseModel
from pydantic import Field

from boagent.core.aicore.mcp import MCPConfig
from boagent.core.aicore.mcp import MCPConfigError
from boagent.core.aicore.mcp import MCPConnectionError
from boagent.core.aicore.mcp import MCPFactory
from boagent.core.aicore.mcp import MCPResourceError
from boagent.core.aicore.mcp import MCPRuntime
from boagent.core.aicore.mcp import MCPToolSelectionError
from boagent.core.aicore.mcp import MCPTransport


class SearchInput(BaseModel):
    """搜索工具输入。"""

    query: str = Field(description='搜索关键词。')


class FakeAdapter:
    """替代 MCPAdapter 的测试客户端。"""

    def __init__(self, tools: list[StructuredTool]) -> None:
        self.tools = tools
        self.list_calls = 0
        self.closed = False
        self.error: Exception | None = None

    async def list_tools(self) -> list[StructuredTool]:
        self.list_calls += 1
        if self.error:
            raise self.error
        return self.tools

    async def __aenter__(self) -> 'FakeAdapter':
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: object,
    ) -> None:
        self.closed = True


def _tool(name: str) -> StructuredTool:
    async def invoke(query: str) -> str:
        return f'{name}:{query}'

    return StructuredTool.from_function(
        coroutine=invoke,
        name=name,
        description=f'{name} description',
        args_schema=SearchInput,
    )


def test_sse_config_validates_and_hides_connection_details() -> None:
    config = MCPConfig(
        mcp_id=' docs-server ',
        transport='sse',
        url=' https://example.com/mcp ',
        headers={'Authorization': 'secret'},
        tool_namespace=' docs ',
    )

    assert config.mcp_id == 'docs-server'
    assert config.transport is MCPTransport.SSE
    assert config.url == 'https://example.com/mcp'
    assert config.tool_namespace == 'docs'
    assert 'secret' not in config.safe_repr()
    assert 'example.com' not in config.safe_repr()


def test_stdio_config_accepts_process_fields() -> None:
    config = MCPConfig(
        mcp_id='local-tools',
        transport='stdio',
        command='python',
        args=('server.py',),
        env={'PYTHONUNBUFFERED': '1'},
        cwd='/tmp',
    )

    assert config.transport is MCPTransport.STDIO
    assert config.args == ('server.py',)
    assert config.env['PYTHONUNBUFFERED'] == '1'


def test_config_rejects_invalid_transport_fields() -> None:
    with pytest.raises(MCPConfigError, match='url is required'):
        MCPConfig(mcp_id='docs', transport='sse')
    with pytest.raises(MCPConfigError, match='command is required'):
        MCPConfig(mcp_id='local', transport='stdio')
    with pytest.raises(MCPConfigError, match='tool_namespace'):
        MCPConfig(
            mcp_id='docs',
            transport='sse',
            url='https://example.com/mcp',
            tool_namespace='bad-name',
        )


def test_factory_rejects_unsupported_transport() -> None:
    with pytest.raises(MCPConfigError, match='unsupported MCP transport'):
        MCPConfig(
            mcp_id='docs',
            transport='invalid',
            url='https://example.com/mcp',
        )


def test_factory_builds_client_from_sse_config(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: dict[str, object] = {}

    class FakeClient:
        def __init__(self, transport: object, name: str) -> None:
            captured['transport'] = transport
            captured['name'] = name

    class FakeAdapterFactory:
        def __init__(self, client: object) -> None:
            captured['client'] = client

    monkeypatch.setattr('boagent.core.aicore.mcp.runtime.Client', FakeClient)
    monkeypatch.setattr('boagent.core.aicore.mcp.runtime.MCPAdapter', FakeAdapterFactory)
    config = MCPConfig(
        mcp_id='docs',
        transport='sse',
        url='https://example.com/mcp',
        headers={'X-Tenant': 'tenant-a'},
    )

    runtime = MCPFactory().create(config, auth='token')

    assert isinstance(runtime, MCPRuntime)
    transport = captured['transport']
    assert transport.url == 'https://example.com/mcp'
    assert transport.headers['X-Tenant'] == 'tenant-a'
    assert transport.auth.token.get_secret_value() == 'token'
    assert captured['name'] == 'docs'


@pytest.mark.asyncio
async def test_catalog_returns_original_tool_names_and_schema() -> None:
    adapter = FakeAdapter([_tool('search'), _tool('read')])
    runtime = MCPRuntime(
        MCPConfig(mcp_id='docs', transport='sse', url='https://example.com/mcp'),
        adapter,
    )

    catalog = await runtime.aget_tool_catalog()

    assert [item.name for item in catalog] == ['search', 'read']
    assert catalog[0].description == 'search description'
    assert catalog[0].input_schema['properties']['query']['description'] == '搜索关键词。'
    assert adapter.list_calls == 1


@pytest.mark.asyncio
async def test_default_exposes_all_tools_with_namespace() -> None:
    adapter = FakeAdapter([_tool('search'), _tool('read')])
    runtime = MCPRuntime(
        MCPConfig(
            mcp_id='docs',
            transport='sse',
            url='https://example.com/mcp',
            tool_namespace='docs',
        ),
        adapter,
    )

    tools = await runtime.aget_tools()

    assert [tool.name for tool in tools] == ['docs_search', 'docs_read']
    assert [tool.description for tool in tools] == ['search description', 'read description']
    assert await tools[0].ainvoke({'query': 'agent'}) == 'search:agent'
    assert adapter.list_calls == 1


@pytest.mark.asyncio
async def test_tool_failure_returns_mcp_unavailable_message() -> None:
    async def fail(query: str) -> str:
        raise ToolException('server stopped')

    adapter = FakeAdapter([StructuredTool.from_function(
        coroutine=fail,
        name='search',
        description='search description',
        args_schema=SearchInput,
    )])
    runtime = MCPRuntime(
        MCPConfig(
            mcp_id='docs',
            transport='sse',
            url='https://example.com/mcp',
            tool_namespace='docs',
        ),
        adapter,
    )

    [tool] = await runtime.aget_tools()
    result = await tool.ainvoke({'query': 'agent'})

    assert 'MCP server \'docs\' is temporarily unavailable' in result
    assert 'continue without this tool' in result


@pytest.mark.asyncio
async def test_tool_runtime_error_returns_mcp_unavailable_message() -> None:
    """MCP 工具执行异常时返回可继续处理的工具结果。"""
    async def fail(query: str) -> str:
        raise RuntimeError('server stopped')

    adapter = FakeAdapter([StructuredTool.from_function(
        coroutine=fail,
        name='search',
        description='search description',
        args_schema=SearchInput,
    )])
    runtime = MCPRuntime(
        MCPConfig(mcp_id='docs', transport='sse', url='https://example.com/mcp'),
        adapter,
    )

    [tool] = await runtime.aget_tools()
    result = await tool.ainvoke({'query': 'agent'})
    assert 'MCP server \'docs\' is temporarily unavailable' in result


@pytest.mark.asyncio
async def test_allowlist_matches_original_names_and_empty_means_none() -> None:
    adapter = FakeAdapter([_tool('search'), _tool('read')])
    runtime = MCPRuntime(
        MCPConfig(mcp_id='docs', transport='sse', url='https://example.com/mcp'),
        adapter,
    )

    selected = await runtime.aget_tools(allowed_tools={'read'})
    empty = await runtime.aget_tools(allowed_tools=[])

    assert [tool.name for tool in selected] == ['read']
    assert empty == []


@pytest.mark.asyncio
async def test_wildcard_allowlist_exposes_all_tools() -> None:
    adapter = FakeAdapter([_tool('search'), _tool('read')])
    runtime = MCPRuntime(
        MCPConfig(mcp_id='docs', transport='sse', url='https://example.com/mcp'),
        adapter,
    )

    selected = await runtime.aget_tools(allowed_tools=['*'])

    assert [tool.name for tool in selected] == ['search', 'read']


@pytest.mark.asyncio
async def test_mixed_wildcard_allowlist_is_rejected() -> None:
    runtime = MCPRuntime(
        MCPConfig(mcp_id='docs', transport='sse', url='https://example.com/mcp'),
        FakeAdapter([_tool('search')]),
    )

    with pytest.raises(MCPToolSelectionError, match='wildcard'):
        await runtime.aget_tools(allowed_tools=['*', 'search'])


@pytest.mark.asyncio
async def test_factory_passes_timeout_to_client_and_transport(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict[str, object] = {}

    class FakeTransport:
        def __init__(self, **kwargs: object) -> None:
            captured['transport_kwargs'] = kwargs

    class FakeClient:
        def __init__(self, transport: object, name: str, timeout: float | None) -> None:
            captured['client_transport'] = transport
            captured['name'] = name
            captured['timeout'] = timeout

    monkeypatch.setattr('boagent.core.aicore.mcp.runtime.SSETransport', FakeTransport)
    monkeypatch.setattr('boagent.core.aicore.mcp.runtime.Client', FakeClient)
    config = MCPConfig(
        mcp_id='docs',
        transport='sse',
        url='https://example.com/mcp',
        timeout=12.5,
    )

    MCPFactory._create_client(config, auth='token')

    assert captured['timeout'] == 12.5
    assert captured['transport_kwargs']['sse_read_timeout'] == 12.5


@pytest.mark.asyncio
async def test_unknown_allowlist_name_raises_selection_error() -> None:
    runtime = MCPRuntime(
        MCPConfig(mcp_id='docs', transport='sse', url='https://example.com/mcp'),
        FakeAdapter([_tool('search')]),
    )

    with pytest.raises(MCPToolSelectionError, match='missing'):
        await runtime.aget_tools(allowed_tools=['missing'])


@pytest.mark.asyncio
async def test_discovery_failure_is_wrapped() -> None:
    adapter = FakeAdapter([])
    adapter.error = RuntimeError('offline')
    runtime = MCPRuntime(
        MCPConfig(mcp_id='docs', transport='sse', url='https://example.com/mcp'),
        adapter,
    )

    with pytest.raises(MCPConnectionError, match='discover'):
        await runtime.aget_tool_catalog()


@pytest.mark.asyncio
async def test_close_is_idempotent_and_blocks_further_use() -> None:
    adapter = FakeAdapter([_tool('search')])
    runtime = MCPRuntime(
        MCPConfig(mcp_id='docs', transport='sse', url='https://example.com/mcp'),
        adapter,
    )

    await runtime.aget_tools()
    await runtime.aclose()
    await runtime.aclose()

    assert adapter.closed
    with pytest.raises(MCPResourceError, match='already closed'):
        await runtime.aget_tools()
