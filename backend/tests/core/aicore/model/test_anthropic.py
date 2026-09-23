"""Anthropic 参数映射测试。"""

from unittest.mock import MagicMock

from boagent.core.aicore.model.builders import anthropic
from boagent.core.aicore.model.config import ModelConfig
from boagent.core.aicore.model.config import ThinkingConfig


def test_anthropic_maps_thinking_and_generation_config(monkeypatch):
    """测试 Anthropic Builder 映射 thinking 和生成参数。"""
    constructor = MagicMock(return_value=object())
    monkeypatch.setattr(anthropic, 'ChatAnthropic', constructor)

    anthropic.build_chat(ModelConfig(
        provider='anthropic',
        model_kind='chat',
        model_name='claude-test',
        thinking=ThinkingConfig(enabled=True, effort='high'),
        temperature=0.6,
        max_tokens=1000,
        top_p=0.9,
    ))

    kwargs = constructor.call_args.kwargs
    assert kwargs['thinking'] == {'type': 'enabled'}
    assert kwargs['effort'] == 'high'
    assert kwargs['temperature'] == 0.6
    assert kwargs['max_tokens'] == 1000
    assert kwargs['top_p'] == 0.9


def test_anthropic_omits_unset_generation_options(monkeypatch):
    """测试 Anthropic 未指定生成参数时保留集成默认值。"""
    constructor = MagicMock(return_value=object())
    monkeypatch.setattr(anthropic, 'ChatAnthropic', constructor)

    anthropic.build_chat(ModelConfig(
        provider='anthropic',
        model_kind='chat',
        model_name='claude-test',
    ))

    kwargs = constructor.call_args.kwargs
    assert 'temperature' not in kwargs
    assert 'max_tokens' not in kwargs
    assert 'top_p' not in kwargs


def test_anthropic_maps_retry_policy(monkeypatch):
    """测试 Anthropic 重试次数映射到 max_retries。"""
    constructor = MagicMock(return_value=object())
    monkeypatch.setattr(anthropic, 'ChatAnthropic', constructor)

    anthropic.build_chat(ModelConfig(
        provider='anthropic',
        model_kind='chat',
        model_name='claude-test',
        retry_policy={'max_retries': 4},
    ))

    assert constructor.call_args.kwargs['max_retries'] == 4


def test_anthropic_omits_disabled_thinking(monkeypatch):
    """测试关闭 thinking 时不传 thinking 参数。"""
    constructor = MagicMock(return_value=object())
    monkeypatch.setattr(anthropic, 'ChatAnthropic', constructor)

    anthropic.build_chat(ModelConfig(
        provider='anthropic',
        model_kind='chat',
        model_name='claude-test',
        thinking=ThinkingConfig(enabled=False),
    ))

    kwargs = constructor.call_args.kwargs
    assert 'thinking' not in kwargs
    assert 'effort' not in kwargs
