"""Execution 异步装配 MCP 工具与生命周期测试。"""

from collections.abc import Mapping
from typing import Any

import pytest
from langchain_core.tools import StructuredTool
from pydantic import BaseModel
from pydantic import Field

from boagent.core.aicore.agent import AgentResult
from boagent.core.aicore.agent import RuntimeEvent
from boagent.core.aicore.message import AIMessage
from boagent.core.aicore.mcp import MCPConfig
from boagent.core.aicore.mcp import MCPToolSelectionError
from boagent.core.aicore.mcp import MCPTransport
from boagent.core.aicore.mcp.runtime import MCPRuntime
from boagent.modules.execution.application.assembler import AgentAssembler
from boagent.modules.execution.domain.errors import RuntimeConfigurationError


class SearchInput(BaseModel):
    """搜索工具输入。"""

    query: str = Field(description='搜索关键词。')


class FakeMCPAdapter:
    """替代 MCPAdapter 的测试双，记录连接和关闭次数。"""

    def __init__(self, tools: list[StructuredTool]) -> None:
        self.tools = tools
        self.entered = 0
        self.closed = 0
        self.error: Exception | None = None

    async def __aenter__(self) -> 'FakeMCPAdapter':
        self.entered += 1
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: object,
    ) -> None:
        self.closed += 1

    async def list_tools(self) -> list[StructuredTool]:
        if self.error:
            raise self.error
        return self.tools


def _tool(name: str) -> StructuredTool:
    async def invoke(query: str) -> str:
        return f'{name}:{query}'

    return StructuredTool.from_function(
        coroutine=invoke,
        name=name,
        description=f'{name} description',
        args_schema=SearchInput,
    )


def _mcp_runtime(tools: list[StructuredTool]) -> MCPRuntime:
    return MCPRuntime(
        MCPConfig(
            mcp_id='docs',
            transport=MCPTransport.SSE,
            url='https://example.com/mcp',
            tool_namespace='docs',
        ),
        FakeMCPAdapter(tools),
    )


class FakeRuntime:
    """记录绑定工具的 AgentRuntime 替身。"""

    def __init__(self) -> None:
        self.bound_tools: list[Any] = []

    async def ainvoke(self, messages: Any, *, context: Any = None) -> AgentResult:
        return AgentResult(message=AIMessage(content='ok'))

    async def _astream(self, messages: Any) -> Any:
        yield RuntimeEvent(kind='message.delta', data={'content_delta': 'ok'})

    def astream(self, messages: Any, *, context: Any = None) -> Any:
        return self._astream(messages)


def _spec(mcps: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        'agent_info': {
            'agent_id': 'agent.one',
            'agent_type': 'react',
            'version': 'draft',
        },
        'model': {
            'primary_model': 'model-a',
            'provider': 'openai_compatible',
            'model_kind': 'chat',
            'base_url': 'https://models.example/v1',
            'api_key': 'ciphertext',
            'config': {},
        },
        'prompt': {'system': None, 'developer': None},
        'agent_config': {},
        'tools': [],
        'mcps': mcps,
        'skills': [],
    }


def _assembler(runtime: FakeRuntime) -> AgentAssembler:
    captured: dict[str, Any] = {}

    def model_creator(config: Any) -> object:
        captured['config'] = config
        return object()

    def creator_resolver(agent_type: str) -> Any:
        def creator(**kwargs: Any) -> FakeRuntime:
            runtime.bound_tools = list(kwargs.get('tools') or [])
            return runtime

        return creator

    return AgentAssembler(
        model_creator=model_creator,
        agent_creator_resolver=creator_resolver,
        decryptor=lambda value: f'decrypted:{value}',
    )


def test_mcp_auth_decrypts_only_direct_credentials() -> None:
    """_mcp_auth 只接受加密直接凭据，引用名形态抛错。"""
    assembler = AgentAssembler(
        model_creator=lambda _: object(),
        agent_creator_resolver=lambda _: lambda **kwargs: FakeRuntime(),
        decryptor=lambda value: f'decrypted:{value}',
    )

    direct = assembler._mcp_auth({
        'config': {'auth_config': {'token': 'ciphertext'}},
    })
    assert direct == 'decrypted:ciphertext'

    with pytest.raises(RuntimeConfigurationError):
        assembler._mcp_auth({
            'config': {'auth_config': {'token_ref': 'cred_docs'}},
        })

    assert assembler._mcp_auth({'config': {'auth_config': {}}}) is None
    assert assembler._mcp_auth({'config': {}}) is None


def test_mcp_config_reads_self_contained_snapshot() -> None:
    """_mcp_config 从 spec 的 config 对象构造 MCPConfig，不查库。"""
    assembler = AgentAssembler(
        model_creator=lambda _: object(),
        agent_creator_resolver=lambda _: lambda **kwargs: FakeRuntime(),
        decryptor=lambda value: value,
    )
    config = assembler._mcp_config({
        'mcp_id': 'docs',
        'allowed_tools': ['search'],
        'config': {
            'transport': 'streamable_http',
            'tool_namespace': 'docs',
            'url': 'https://example.com/mcp',
            'headers': {},
            'auth_config': {},
            'timeout': 30,
        },
    })

    assert config.mcp_id == 'docs'
    assert config.transport is MCPTransport.STREAMABLE_HTTP
    assert config.url == 'https://example.com/mcp'
    assert config.tool_namespace == 'docs'


@pytest.mark.asyncio
async def test_aassemble_materializes_and_filters_mcp_tools(monkeypatch: pytest.MonkeyPatch) -> None:
    """aassemble 物化 MCP 工具并按 allowed_tools 严格筛选。"""
    runtime = FakeRuntime()
    assembler = _assembler(runtime)
    adapter = FakeMCPAdapter([_tool('search'), _tool('delete')])
    monkeypatch.setattr(
        'boagent.modules.execution.application.assembler.MCPFactory.create',
        lambda factory, config, auth=None: MCPRuntime(config, adapter),
    )

    spec = _spec([{
        'mcp_id': 'docs',
        'allowed_tools': ['search'],
        'config': {
            'transport': 'streamable_http',
            'tool_namespace': 'docs',
            'url': 'https://example.com/mcp',
            'headers': {},
            'auth_config': {},
            'timeout': 30,
        },
    }])
    assembly = await assembler.aassemble(spec)

    bound_names = [tool.name for tool in runtime.bound_tools]
    assert bound_names == ['docs_search']
    assert 'docs_delete' not in bound_names
    assert assembly.mcp_runtimes
    await assembly.aclose()
    assert adapter.closed == 1


@pytest.mark.asyncio
async def test_aassemble_skips_unavailable_mcp_and_keeps_agent_running(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """MCP 离线时关闭其 runtime，并继续创建不带该工具的 Agent。"""
    runtime = FakeRuntime()
    assembler = _assembler(runtime)
    adapter = FakeMCPAdapter([_tool('search')])
    adapter.error = RuntimeError('offline')
    monkeypatch.setattr(
        'boagent.modules.execution.application.assembler.MCPFactory.create',
        lambda factory, config, auth=None: MCPRuntime(config, adapter),
    )

    assembly = await assembler.aassemble(_spec([{
        'mcp_id': 'offline-docs',
        'allowed_tools': ['*'],
        'config': {
            'transport': 'streamable_http',
            'tool_namespace': 'docs',
            'url': 'https://example.com/mcp',
            'headers': {},
            'auth_config': {},
            'timeout': 30,
        },
    }]))

    assert assembly.mcp_runtimes == ()
    assert runtime.bound_tools == []
    assert adapter.entered == 1
    assert adapter.closed == 1
    await assembly.aclose()


@pytest.mark.asyncio
async def test_aassemble_keeps_available_mcp_when_another_is_offline(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """单个 MCP 离线不影响其它 MCP 工具绑定。"""
    runtime = FakeRuntime()
    assembler = _assembler(runtime)
    offline_adapter = FakeMCPAdapter([_tool('offline')])
    offline_adapter.error = RuntimeError('offline')
    available_adapter = FakeMCPAdapter([_tool('search')])
    adapters = {
        'offline-docs': offline_adapter,
        'available-docs': available_adapter,
    }
    monkeypatch.setattr(
        'boagent.modules.execution.application.assembler.MCPFactory.create',
        lambda factory, config, auth=None: MCPRuntime(
            config,
            adapters[config.mcp_id],
        ),
    )

    assembly = await assembler.aassemble(_spec([
        {
            'mcp_id': 'offline-docs',
            'allowed_tools': ['*'],
            'config': {
                'transport': 'streamable_http',
                'tool_namespace': 'offline',
                'url': 'https://offline.example/mcp',
                'headers': {},
                'auth_config': {},
                'timeout': 30,
            },
        },
        {
            'mcp_id': 'available-docs',
            'allowed_tools': ['search'],
            'config': {
                'transport': 'streamable_http',
                'tool_namespace': 'docs',
                'url': 'https://available.example/mcp',
                'headers': {},
                'auth_config': {},
                'timeout': 30,
            },
        },
    ]))

    assert [tool.name for tool in runtime.bound_tools] == ['docs_search']
    assert len(assembly.mcp_runtimes) == 1
    assert assembly.mcp_runtimes[0].config.mcp_id == 'available-docs'
    assert offline_adapter.closed == 1
    assert available_adapter.entered == 1
    await assembly.aclose()
    assert available_adapter.closed == 1


@pytest.mark.asyncio
async def test_aassemble_rejects_stale_allowlist(monkeypatch: pytest.MonkeyPatch) -> None:
    """白名单工具被下线 → MCPToolSelectionError → RuntimeConfigurationError。"""
    runtime = FakeRuntime()
    assembler = _assembler(runtime)
    adapter = FakeMCPAdapter([_tool('search')])
    monkeypatch.setattr(
        'boagent.modules.execution.application.assembler.MCPFactory.create',
        lambda factory, config, auth=None: MCPRuntime(config, adapter),
    )

    spec = _spec([{
        'mcp_id': 'docs',
        'allowed_tools': ['search', 'missing'],
        'config': {
            'transport': 'streamable_http',
            'tool_namespace': 'docs',
            'url': 'https://example.com/mcp',
            'headers': {},
            'auth_config': {},
            'timeout': 30,
        },
    }])

    with pytest.raises((MCPToolSelectionError, RuntimeConfigurationError)):
        await assembler.aassemble(spec)
    assert adapter.closed == 1


@pytest.mark.asyncio
async def test_aassemble_closes_runtimes_on_success_and_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """正常完成与异常路径都关闭 MCP Runtime。"""
    runtime = FakeRuntime()
    assembler = _assembler(runtime)

    ok_adapter = FakeMCPAdapter([_tool('search')])
    monkeypatch.setattr(
        'boagent.modules.execution.application.assembler.MCPFactory.create',
        lambda factory, config, auth=None: MCPRuntime(config, ok_adapter),
    )

    spec = _spec([{
        'mcp_id': 'docs',
        'allowed_tools': ['*'],
        'config': {
            'transport': 'streamable_http',
            'tool_namespace': 'docs',
            'url': 'https://example.com/mcp',
            'headers': {},
            'auth_config': {},
            'timeout': 30,
        },
    }])
    assembly = await assembler.aassemble(spec)
    assert ok_adapter.entered == 1
    await assembly.aclose()
    assert ok_adapter.closed == 1

    fail_adapter = FakeMCPAdapter([_tool('search')])
    fail_adapter.error = RuntimeError('offline')
    monkeypatch.setattr(
        'boagent.modules.execution.application.assembler.MCPFactory.create',
        lambda factory, config, auth=None: MCPRuntime(config, fail_adapter),
    )
    assembly = await assembler.aassemble(spec)
    assert assembly.mcp_runtimes == ()
    assert fail_adapter.closed == 1


@pytest.mark.asyncio
async def test_aassemble_fast_path_without_mcps() -> None:
    """mcps 为空时走同步 assemble 快路径，不创建 MCP Runtime。"""
    runtime = FakeRuntime()
    assembler = _assembler(runtime)

    assembly = await assembler.aassemble(_spec([]))

    assert assembly.mcp_runtimes == ()
    assert assembly.runtime is runtime
    # 无 MCP 时 aclose 是 no-op
    await assembly.aclose()
