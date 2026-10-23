"""AICore Agent Creator 测试。"""

from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest

from boagent.core.aicore.agent import AgentFactory
from boagent.core.aicore.agent import AgentInitializationError
from boagent.core.aicore.agent import AgentRegistry
from boagent.core.aicore.agent import AgentType
from boagent.core.aicore.agent import UnsupportedAgentTypeError
from boagent.core.aicore.agent import get_creator
from boagent.core.aicore.workspace import LocalWorkspace
from boagent.modules.execution.infrastructure.workspace import WorkspacePathResolver


def test_agent_type_contains_platform_behavior_types() -> None:
    """测试 Agent 类型为平台行为标识。"""
    assert AgentType.REACT.value == 'react'
    assert AgentType.PLANNING.value == 'planning'


def test_react_creator_delegates_to_langchain_factory(monkeypatch: pytest.MonkeyPatch) -> None:
    """测试 React Creator 透传依赖并返回 LangChain factory 结果。"""
    captured: dict[str, Any] = {}
    expected = object()

    def fake_create_agent(**kwargs: Any) -> object:
        captured.update(kwargs)
        return expected

    monkeypatch.setattr(
        'boagent.core.aicore.agent.factory.create_agent',
        fake_create_agent,
    )
    model = object()
    tools = [object()]
    creator = get_creator('react')

    result = creator(model=model, tools=tools, system_prompt='assistant')

    assert result is expected
    assert captured == {
        'model': model,
        'tools': tools,
        'system_prompt': 'assistant',
    }


def test_planning_creator_delegates_to_deepagents_factory(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """测试 Planning Creator 透传依赖并返回 DeepAgents factory 结果。"""
    captured: dict[str, Any] = {}
    expected = object()

    def fake_create_deep_agent(
        model: object,
        tools: Sequence[object] | None = None,
        **options: Any,
    ) -> object:
        captured.update(model=model, tools=tools, **options)
        return expected

    monkeypatch.setattr(
        'boagent.core.aicore.agent.factory.create_deep_agent',
        fake_create_deep_agent,
    )
    model = object()
    tools = [object()]
    creator = get_creator(AgentType.PLANNING)

    result = creator(model=model, tools=tools, system_prompt='planner')

    assert result is expected
    assert captured == {
        'model': model,
        'tools': tools,
        'system_prompt': 'planner',
    }


def test_react_creator_with_workspace_calls_only_agent_factory(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured: dict[str, Any] = {}
    expected = object()

    def fake_create_agent(**kwargs: Any) -> object:
        captured.update(kwargs)
        return expected

    monkeypatch.setattr('boagent.core.aicore.agent.factory.create_agent', fake_create_agent)
    workspace = LocalWorkspace(tmp_path)
    result = get_creator('react')(model=object(), tools=[], workspace=workspace)

    assert result is expected
    assert len(captured['tools']) == 6
    assert all(tool.name.startswith('workspace_') for tool in captured['tools'])


def test_planning_creator_replaces_workspace_filesystem_tools(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured: dict[str, Any] = {}
    expected = object()

    def fake_create_deep_agent(**kwargs: Any) -> object:
        captured.update(kwargs)
        return expected

    monkeypatch.setattr(
        'boagent.core.aicore.agent.factory.create_deep_agent',
        fake_create_deep_agent,
    )
    workspace = LocalWorkspace(tmp_path)
    result = get_creator('planning')(model=object(), tools=[], workspace=workspace)

    assert result is expected
    assert {tool.name for tool in captured['middleware'][0].tools} == {
        'ls', 'read_file', 'write_file', 'edit_file', 'glob', 'grep',
    }
    assert not {'delete', 'execute'} & {tool.name for tool in captured['middleware'][0].tools}


def test_planning_creator_rejects_compiled_subagent_with_workspace(
    tmp_path: Path,
) -> None:
    with pytest.raises(AgentInitializationError, match='failed to initialize planning agent'):
        get_creator('planning')(
            model=object(),
            workspace=LocalWorkspace(tmp_path),
            subagents=[{
                'name': 'compiled',
                'description': 'compiled graph',
                'runnable': object(),
            }],
        )


def test_registry_rejects_unknown_agent_type() -> None:
    """测试未注册类型抛出稳定错误。"""
    registry = AgentRegistry({AgentType.REACT: get_creator('react')})

    with pytest.raises(UnsupportedAgentTypeError, match='unsupported agent type: unknown'):
        registry.get('unknown')


def test_registry_requires_callable_creators() -> None:
    """测试注册表拒绝空类型描述对象。"""
    with pytest.raises(ValueError, match='must be callable'):
        AgentRegistry({AgentType.REACT: object()})  # type: ignore[dict-item]


def test_factory_uses_custom_creator_registry() -> None:
    """测试 Factory 委托给自定义注册表。"""
    creator = lambda model, tools=None, **options: (model, tools, options)
    factory = AgentFactory(AgentRegistry({AgentType.REACT: creator}))

    assert factory.get_creator('react') is creator


def test_react_factory_failure_is_wrapped_without_input_values(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """测试底层 factory 异常转换且错误消息不暴露调用参数。"""
    secret = 'sensitive-value'

    def fail_create_agent(**kwargs: Any) -> None:
        raise RuntimeError(secret)

    monkeypatch.setattr(
        'boagent.core.aicore.agent.factory.create_agent',
        fail_create_agent,
    )

    with pytest.raises(AgentInitializationError) as exc_info:
        get_creator('react')(model=object(), tools=[])

    assert secret not in str(exc_info.value)
    assert isinstance(exc_info.value.__cause__, RuntimeError)


def test_creator_invocations_delegate_each_time_without_instance_cache(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """测试每次 Creator 调用都会委托工厂，不缓存创建结果。"""
    results = [object(), object()]
    calls = 0

    def fake_create_agent(**kwargs: Any) -> object:
        nonlocal calls
        result = results[calls]
        calls += 1
        return result

    monkeypatch.setattr(
        'boagent.core.aicore.agent.factory.create_agent',
        fake_create_agent,
    )
    creator = get_creator('react')

    first = creator(model=object())
    second = creator(model=object())

    assert first is results[0]
    assert second is results[1]
    assert first is not second
    assert calls == 2
