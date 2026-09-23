"""Ollama 参数映射测试。"""

from unittest.mock import MagicMock

import pytest

from boagent.core.aicore.model.builders import ollama
from boagent.core.aicore.model.config import ModelConfig
from boagent.core.aicore.model.config import ThinkingConfig
from boagent.core.aicore.model.errors import ModelConfigError


def test_ollama_maps_thinking_and_generation_config(monkeypatch):
    """测试 Ollama Builder 映射 reasoning 和生成参数。"""
    constructor = MagicMock(return_value=object())
    monkeypatch.setattr(ollama, 'ChatOllama', constructor)

    ollama.build_chat(ModelConfig(
        provider='ollama',
        model_kind='chat',
        model_name='deepseek-r1',
        thinking=ThinkingConfig(enabled=True, effort='high'),
        temperature=0.5,
        max_tokens=2048,
        top_p=0.95,
    ))

    kwargs = constructor.call_args.kwargs
    assert kwargs['reasoning'] == 'high'
    assert kwargs['temperature'] == 0.5
    assert kwargs['num_predict'] == 2048
    assert kwargs['top_p'] == 0.95


def test_ollama_omits_unset_generation_options(monkeypatch):
    """测试 Ollama 未指定生成参数时保留集成默认值。"""
    constructor = MagicMock(return_value=object())
    monkeypatch.setattr(ollama, 'ChatOllama', constructor)

    ollama.build_chat(ModelConfig(
        provider='ollama',
        model_kind='chat',
        model_name='llama3',
    ))

    kwargs = constructor.call_args.kwargs
    assert 'temperature' not in kwargs
    assert 'num_predict' not in kwargs
    assert 'top_p' not in kwargs


def test_ollama_rejects_duplicate_generation_options():
    """测试显式生成字段与 options 重复时拒绝配置。"""
    with pytest.raises(ModelConfigError, match='top_p'):
        ModelConfig(
            provider='ollama',
            model_kind='chat',
            model_name='llama3',
            top_p=0.8,
            options={'top_p': 0.5},
        )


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


def test_ollama_omits_disabled_thinking(monkeypatch):
    """测试关闭 thinking 时不传 reasoning。"""
    constructor = MagicMock(return_value=object())
    monkeypatch.setattr(ollama, 'ChatOllama', constructor)

    ollama.build_chat(ModelConfig(
        provider='ollama',
        model_kind='chat',
        model_name='llama3',
        thinking=ThinkingConfig(enabled=False),
    ))

    assert 'reasoning' not in constructor.call_args.kwargs
