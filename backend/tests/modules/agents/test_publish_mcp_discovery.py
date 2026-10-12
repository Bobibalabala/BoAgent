"""Agent 发布期 MCP discovery 校验测试。"""

from typing import Any

import pytest
from langchain_core.tools import StructuredTool
from pydantic import BaseModel
from pydantic import Field

from boagent.core.aicore.mcp import MCPConfig
from boagent.core.aicore.mcp import MCPTransport
from boagent.core.aicore.mcp.runtime import MCPRuntime
from boagent.core.http.exceptions import ConflictError
from boagent.modules.agents.application.service import _decrypt_mcp_auth
from boagent.modules.agents.application.service import _mcp_config_from_snapshot
from boagent.modules.agents.application.service import AgentService


class SearchInput(BaseModel):
    """搜索工具输入。"""

    query: str = Field(description='搜索关键词。')


class FakeMCPAdapter:
    """替代 MCPAdapter 的测试双。"""

    def __init__(self, tools: list[StructuredTool]) -> None:
        self.tools = tools
        self.entered = 0
        self.closed = 0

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


def _snapshot(
    mcp_id: str,
    namespace: str,
    allowed_tools: list[str],
) -> dict[str, Any]:
    return {
        'mcp_id': mcp_id,
        'allowed_tools': allowed_tools,
        'config': {
            'transport': 'streamable_http',
            'tool_namespace': namespace,
            'url': 'https://example.com/mcp',
            'command': None,
            'args': [],
            'env': {},
            'cwd': None,
            'headers': {},
            'auth_config': {},
            'timeout': 30,
        },
    }


def _patch_factory(monkeypatch: pytest.MonkeyPatch, adapter: FakeMCPAdapter) -> None:
    monkeypatch.setattr(
        'boagent.modules.agents.application.service.MCPFactory.create',
        lambda factory, config, auth=None: MCPRuntime(config, adapter),
    )


@pytest.mark.asyncio
async def test_validate_mcp_discovery_accepts_concrete_allowlist(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """具体白名单工具都存在时校验通过，且关闭连接。"""
    adapter = FakeMCPAdapter([_tool('search'), _tool('fetch')])
    _patch_factory(monkeypatch, adapter)
    service = AgentService.__new__(AgentService)

    await service._validate_mcp_discovery([
        _snapshot('mcp.docs', 'docs', ['search', 'fetch']),
    ])

    assert adapter.entered == 1
    assert adapter.closed == 1


@pytest.mark.asyncio
async def test_validate_mcp_discovery_rejects_stale_tool(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """具体白名单工具缺失 → 校验失败。"""
    adapter = FakeMCPAdapter([_tool('search')])
    _patch_factory(monkeypatch, adapter)
    service = AgentService.__new__(AgentService)

    with pytest.raises(ConflictError, match='stale'):
        await service._validate_mcp_discovery([
            _snapshot('mcp.docs', 'docs', ['search', 'missing']),
        ])
    assert adapter.closed == 1


@pytest.mark.asyncio
async def test_validate_mcp_discovery_rejects_exposed_name_collision(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """两个 MCP namespace 后暴露名相同 → 校验失败。

    两个 MCP 工具各自 namespace 不同，但暴露名（namespace_原名）相同。
    这里构造 namespace 相同的边界情形来触发重复检测。
    """
    adapter = FakeMCPAdapter([_tool('search')])
    _patch_factory(monkeypatch, adapter)
    service = AgentService.__new__(AgentService)

    with pytest.raises(ConflictError, match='duplicate mcp exposed tool name'):
        await service._validate_mcp_discovery([
            _snapshot('mcp.a', 'shared', ['search']),
            _snapshot('mcp.b', 'shared', ['search']),
        ])


@pytest.mark.asyncio
async def test_validate_mcp_discovery_rejects_reference_credential() -> None:
    """token_ref 引用形态 → 校验失败（D6）。"""
    service = AgentService.__new__(AgentService)

    snapshot = _snapshot('mcp.ref', 'refns', ['*'])
    snapshot['config']['auth_config'] = {'token_ref': 'cred_docs'}

    with pytest.raises(ConflictError):
        await service._validate_mcp_discovery([snapshot])


def test_mcp_config_from_snapshot_builds_config() -> None:
    """快照 config 构造 MCPConfig，不查库。"""
    config = _mcp_config_from_snapshot(_snapshot('mcp.docs', 'docs', ['search']))

    assert config.mcp_id == 'mcp.docs'
    assert config.transport is MCPTransport.STREAMABLE_HTTP
    assert config.tool_namespace == 'docs'
    assert config.url == 'https://example.com/mcp'


def test_decrypt_mcp_auth_only_direct_credentials() -> None:
    """解密只接受有效加密直接凭据，引用名抛稳定错误。"""
    from boagent.core.security.crypto import encrypt

    token = encrypt('plaintext-secret')
    assert _decrypt_mcp_auth({
        'config': {'auth_config': {'token': token}},
    }) == 'plaintext-secret'
    with pytest.raises(ConflictError):
        _decrypt_mcp_auth({
            'config': {'auth_config': {'token_ref': 'cred'}},
        })
    assert _decrypt_mcp_auth({'config': {'auth_config': {}}}) is None
