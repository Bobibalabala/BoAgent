"""Ollama thinking 参数映射测试。"""

from unittest.mock import MagicMock

import pytest

from boagent.core.aicore.model.builders import ollama
from boagent.core.aicore.model.config import ModelConfig
from boagent.core.aicore.model.config import ThinkingConfig
from boagent.core.aicore.model.errors import ModelConfigError


def test_ollama_maps_enabled_thinking_to_reasoning(monkeypatch):
    """测试 Ollama Builder 开启 reasoning。"""
    constructor = MagicMock(return_value=object())
    monkeypatch.setattr(ollama, 'ChatOllama', constructor)

    ollama.build_chat(ModelConfig(
        provider='ollama',
        model_kind='chat',
        model_name='deepseek-r1',
        thinking=ThinkingConfig(enabled=True, effort='high'),
    ))

    assert constructor.call_args.kwargs['reasoning'] == 'high'


def test_ollama_rejects_retry_policy(monkeypatch):
    """测试 Ollama 明确拒绝当前不支持的重试策略。"""
    constructor = MagicMock(return_value=object())
    monkeypatch.setattr(ollama, 'ChatOllama', constructor)

    with pytest.raises(ModelConfigError, match='does not support retry_policy'):
        ollama.build_chat(ModelConfig(
            provider='ollama',
            model_kind='chat',
            model_name='llama3',
            retry_policy={'max_retries': 2},
        ))

    constructor.assert_not_called()


    """测试 Ollama 关闭 thinking 时不传 reasoning。"""
    constructor = MagicMock(return_value=object())
    monkeypatch.setattr(ollama, 'ChatOllama', constructor)

    ollama.build_chat(ModelConfig(
        provider='ollama',
        model_kind='chat',
        model_name='llama3',
        thinking=ThinkingConfig(enabled=False),
    ))

    assert 'reasoning' not in constructor.call_args.kwargs
