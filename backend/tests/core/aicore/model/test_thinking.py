"""Thinking 配置和模型参数映射测试。"""

from unittest.mock import MagicMock

import pytest

from boagent.core.aicore.model.config import ModelConfig
from boagent.core.aicore.model.config import ThinkingConfig
from boagent.core.aicore.model.errors import ModelConfigError
from boagent.core.aicore.model.builders import openai
from boagent.core.aicore.model.builders import openai_compatible


def test_thinking_config_is_immutable_and_validated():
    """测试 thinking 配置校验和不可变性。"""
    config = ThinkingConfig(enabled=True, effort='high')

    with pytest.raises((AttributeError, TypeError)):
        config.enabled = False

    with pytest.raises(ModelConfigError, match='unsupported thinking effort'):
        ThinkingConfig(enabled=True, effort='extreme')


def test_openai_maps_thinking_effort_to_reasoning_effort(monkeypatch):
    """测试 OpenAI thinking 参数映射。"""
    constructor = MagicMock(return_value=object())
    monkeypatch.setattr(openai, 'ChatOpenAI', constructor)
    openai.build_chat(ModelConfig(
        provider='openai',
        model_kind='chat',
        model_name='o3',
        thinking=ThinkingConfig(enabled=True, effort='high'),
    ))
    constructor.assert_called_once_with(
        model='o3',
        reasoning_effort='high',
    )


def test_openai_does_not_add_reasoning_effort_when_disabled(monkeypatch):
    """测试关闭 thinking 时不传 reasoning_effort。"""
    constructor = MagicMock(return_value=object())
    monkeypatch.setattr(openai, 'ChatOpenAI', constructor)

    openai.build_chat(ModelConfig(
        provider='openai',
        model_kind='chat',
        model_name='gpt-test',
        thinking=ThinkingConfig(enabled=False, effort='high'),
    ))

    assert 'reasoning_effort' not in constructor.call_args.kwargs


def test_openai_compatible_builder_maps_thinking_without_options(monkeypatch):
    """测试 OpenAI-compatible Builder 自动生成 thinking 参数。"""
    constructor = MagicMock(return_value=object())
    monkeypatch.setattr(
        openai_compatible,
        'OpenAICompatibleChatModel',
        constructor,
    )

    openai_compatible.build_chat(ModelConfig(
        provider='openai_compatible',
        model_kind='chat',
        model_name='deepseek',
        base_url='https://example.test',
        thinking=ThinkingConfig(enabled=True, effort='high'),
    ))

    assert constructor.call_args.kwargs['extra_body'] == {
        'thinking': {
            'type': 'enabled',
        },
    }
    assert constructor.call_args.kwargs['reasoning_effort'] == 'high'


def test_openai_compatible_builder_disables_thinking(monkeypatch):
    """测试 OpenAI-compatible Builder 显式关闭 thinking。"""
    constructor = MagicMock(return_value=object())
    monkeypatch.setattr(
        openai_compatible,
        'OpenAICompatibleChatModel',
        constructor,
    )

    openai_compatible.build_chat(ModelConfig(
        provider='openai_compatible',
        model_kind='chat',
        model_name='deepseek-flash',
        base_url='https://api.deepseek.com',
        thinking=ThinkingConfig(enabled=False, effort='high'),
    ))

    assert constructor.call_args.kwargs['extra_body'] == {
        'thinking': {
            'type': 'disabled',
        },
    }
    assert 'reasoning_effort' not in constructor.call_args.kwargs


def test_openai_compatible_rejects_duplicate_thinking_options(monkeypatch):
    """测试 provider thinking 参数不能与统一配置重复。"""
    constructor = MagicMock(return_value=object())
    monkeypatch.setattr(
        openai_compatible,
        'OpenAICompatibleChatModel',
        constructor,
    )

    with pytest.raises(ModelConfigError, match='ModelConfig.thinking'):
        openai_compatible.build_chat(ModelConfig(
            provider='openai_compatible',
            model_kind='chat',
            model_name='deepseek',
            base_url='https://example.test',
            thinking=ThinkingConfig(enabled=True),
            options={
                'extra_body': {
                    'thinking': {
                        'type': 'enabled',
                    },
                },
            },
        ))
