"""Anthropic thinking 参数映射测试。"""

from unittest.mock import MagicMock

from boagent.core.aicore.model.builders import anthropic
from boagent.core.aicore.model.config import ModelConfig
from boagent.core.aicore.model.config import ThinkingConfig


def test_anthropic_maps_thinking_config(monkeypatch):
    """测试 Anthropic Builder 根据统一配置开启 thinking。"""
    constructor = MagicMock(return_value=object())
    monkeypatch.setattr(anthropic, 'ChatAnthropic', constructor)

    anthropic.build_chat(ModelConfig(
        provider='anthropic',
        model_kind='chat',
        model_name='claude-test',
        thinking=ThinkingConfig(enabled=True, effort='high'),
    ))

    assert constructor.call_args.kwargs['thinking'] == {'type': 'enabled'}
    assert constructor.call_args.kwargs['effort'] == 'high'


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


    """测试 Anthropic 关闭 thinking 时不传 thinking 参数。"""
    constructor = MagicMock(return_value=object())
    monkeypatch.setattr(anthropic, 'ChatAnthropic', constructor)

    anthropic.build_chat(ModelConfig(
        provider='anthropic',
        model_kind='chat',
        model_name='claude-test',
        thinking=ThinkingConfig(enabled=False),
    ))

    assert 'thinking' not in constructor.call_args.kwargs
    assert 'effort' not in constructor.call_args.kwargs
