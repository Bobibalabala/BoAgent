"""Execution 装配与上下文测试。"""

from collections.abc import Mapping
from typing import Any

import pytest

from boagent.core.aicore.agent import AgentResult
from boagent.core.aicore.agent import RuntimeEvent
from boagent.core.aicore.message import AIMessage
from boagent.core.aicore.message import HumanMessage
from boagent.core.aicore.message import SystemMessage
from boagent.modules.execution.application.assembler import AgentAssembler
from boagent.modules.execution.application.assembler import _image_generation_timeout
from boagent.modules.execution.application.context import ContextManager
from boagent.modules.execution.domain.errors import RuntimeConfigurationError
from boagent.modules.execution.domain.errors import UnsupportedResourceError
from boagent.modules.execution.infrastructure.spec_loader import RuntimeSpecLoader


class FakeRuntime:
    async def ainvoke(self, messages: Any, *, context: Any = None) -> AgentResult:
        return AgentResult(message=AIMessage(content='ok'))

    async def _astream(self, messages: Any) -> Any:
        yield RuntimeEvent(kind='message.delta', data={'content_delta': 'ok'})

    def astream(self, messages: Any, *, context: Any = None) -> Any:
        return self._astream(messages)


def _spec() -> dict[str, Any]:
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
            'config': {'temperature': 0.4},
        },
        'prompt': {'system': 'system', 'developer': 'developer'},
        'agent_config': {},
        'tools': [],
        'mcps': [],
        'skills': [],
    }


def test_image_generation_timeout_defaults_to_slow_provider_limit() -> None:
    assert _image_generation_timeout({'size': '1024x1024'}) == 120.0
    assert _image_generation_timeout({'timeout': 180}) == 180.0
    assert _image_generation_timeout({'timeout': 0}) == 120.0


def test_google_image_role_uses_google_adapter(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict[str, Any] = {}

    def fake_google_adapter(
        role: Mapping[str, Any],
        *,
        error_prefix: str,
    ) -> object:
        captured['role'] = role
        captured['error_prefix'] = error_prefix
        return object()

    monkeypatch.setattr(
        AgentAssembler,
        '_create_image_adapter',
        staticmethod(fake_google_adapter),
    )
    role = {
        'provider': 'google',
        'model_name': 'gemini-3.1-flash-image-preview',
        'api_key': 'ciphertext',
        'config': {},
    }

    result = AgentAssembler._create_image_adapter(role, error_prefix='image editing')

    assert result is not None
    assert captured['role'] is role
    assert captured['error_prefix'] == 'image editing'


def test_assembler_creates_model_and_agent() -> None:
    captured: dict[str, Any] = {}
    runtime = FakeRuntime()

    def model_creator(config: Any) -> object:
        captured['config'] = config
        return object()

    def creator_resolver(agent_type: str) -> Any:
        captured['agent_type'] = agent_type

        def creator(**kwargs: Any) -> FakeRuntime:
            captured['creator_kwargs'] = kwargs
            return runtime

        return creator

    assembler = AgentAssembler(
        model_creator=model_creator,
        agent_creator_resolver=creator_resolver,
        decryptor=lambda value: f'decrypted:{value}',
    )
    assembly = assembler.assemble(_spec())

    assert assembly.runtime is runtime
    assert assembly.agent_type == 'react'
    assert captured['config'].credential == 'decrypted:ciphertext'
    assert captured['config'].base_url == 'https://models.example/v1'
    assert captured['config'].temperature == 0.4
    assert captured['config'].thinking.enabled is False
    assert captured['creator_kwargs']['tools'] == []
    assert 'system_prompt' not in captured['creator_kwargs']


def test_assembler_preserves_explicit_thinking_configuration() -> None:
    captured: dict[str, Any] = {}
    spec = _spec()
    spec['model']['config']['thinking'] = {
        'enabled': True,
        'effort': 'high',
    }

    assembler = AgentAssembler(
        model_creator=lambda config: captured.setdefault('config', config) or object(),
        agent_creator_resolver=lambda _: lambda **kwargs: FakeRuntime(),
        decryptor=lambda value: value,
    )

    assembler.assemble(spec)

    assert captured['config'].thinking.enabled is True
    assert captured['config'].thinking.effort == 'high'


def test_assembler_rejects_embedding_model_before_creator() -> None:
    spec = _spec()
    spec['model']['model_kind'] = 'embedding'
    called = False

    def resolve(_: str) -> Any:
        nonlocal called
        called = True
        return lambda **kwargs: FakeRuntime()

    assembler = AgentAssembler(
        model_creator=lambda _: object(),
        agent_creator_resolver=resolve,
        decryptor=lambda value: value,
    )

    with pytest.raises(RuntimeConfigurationError, match='chat model'):
        assembler.assemble(spec)
    assert not called


def test_assembler_rejects_nonempty_tools() -> None:
    spec = _spec()
    spec['tools'] = [{'id': 'resource.one'}]
    assembler = AgentAssembler(
        model_creator=lambda _: object(),
        agent_creator_resolver=lambda _: lambda **kwargs: FakeRuntime(),
        decryptor=lambda value: value,
    )

    with pytest.raises(UnsupportedResourceError):
        assembler.assemble(spec)


def test_assembler_accepts_skills_only_with_materialized_workspace() -> None:
    spec = _spec()
    spec['skills'] = ['skill.one']
    workspace = object()
    assembler = AgentAssembler(
        model_creator=lambda _: object(),
        agent_creator_resolver=lambda _: lambda **kwargs: FakeRuntime(),
        decryptor=lambda value: value,
    )

    with pytest.raises(RuntimeConfigurationError, match='materialized workspace'):
        assembler.assemble(spec)
    assembly = assembler.assemble(spec, workspace=workspace)
    assert assembly.workspace is workspace


def test_assembler_no_longer_rejects_mcp_in_sync_path() -> None:
    """同步 assemble 不再拒绝非空 mcps；MCP 由 aassemble 处理。"""
    spec = _spec()
    spec['mcps'] = [{'mcp_id': 'docs', 'allowed_tools': ['*'], 'config': {}}]
    assembler = AgentAssembler(
        model_creator=lambda _: object(),
        agent_creator_resolver=lambda _: lambda **kwargs: FakeRuntime(),
        decryptor=lambda value: value,
    )

    assembly = assembler.assemble(spec)

    assert assembly.runtime is not None


def test_assembler_redacts_decryption_failure() -> None:
    secret = 'secret-material'

    def fail_decrypt(_: str) -> str:
        raise ValueError(secret)

    assembler = AgentAssembler(
        model_creator=lambda _: object(),
        agent_creator_resolver=lambda _: lambda **kwargs: FakeRuntime(),
        decryptor=fail_decrypt,
    )

    with pytest.raises(RuntimeConfigurationError) as exc_info:
        assembler.assemble(_spec())
    assert secret not in str(exc_info.value)


def test_context_manager_orders_prompts_before_user_message() -> None:
    messages = ContextManager().build(
        spec=_spec(),
        message='hello',
        session_id='session.one',
    )

    assert [type(message) for message in messages] == [
        SystemMessage,
        SystemMessage,
        HumanMessage,
    ]
    assert [message.content for message in messages] == [
        'system',
        'developer',
        'hello',
    ]


def test_spec_loader_validates_required_arrays() -> None:
    spec = _spec()
    spec['tools'] = None

    with pytest.raises(Exception, match='tools must be an array'):
        RuntimeSpecLoader().validate(spec)
