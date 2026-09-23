"""AICore Model Builder 测试。"""

from unittest.mock import MagicMock

import pytest

from boagent.core.aicore.model import create
from boagent.core.aicore.model.builders import openai
from boagent.core.aicore.model.builders import openai_compatible
from boagent.core.aicore.model.config import ModelConfig
from boagent.core.aicore.model.errors import ModelConfigError
from boagent.core.aicore.model.errors import ModelInitializationError
from boagent.core.aicore.model.factory import ModelFactory
from boagent.core.aicore.model.registry import ModelRegistry


def test_openai_chat_builder_maps_common_options(monkeypatch):
    """测试 OpenAI ChatModel 参数映射。"""
    constructor = MagicMock(return_value=object())
    monkeypatch.setattr(openai, 'ChatOpenAI', constructor)

    result = openai.build_chat(
        ModelConfig(
            provider='openai',
            model_kind='chat',
            model_name='gpt-test',
            credential='secret',
            base_url='https://proxy.example/v1',
            options={'presence_penalty': 0.1},
            temperature=0.3,
            max_tokens=512,
            top_p=0.9,
            timeout=12,
            retry_policy={'max_retries': 5},
        )
    )

    assert result is constructor.return_value
    constructor.assert_called_once_with(
        model='gpt-test',
        api_key='secret',
        base_url='https://proxy.example/v1',
        presence_penalty=0.1,
        temperature=0.3,
        max_tokens=512,
        top_p=0.9,
        timeout=12,
        max_retries=5,
    )


def test_openai_chat_uses_default_base_url_when_not_configured(monkeypatch):
    """测试未设置 OpenAI base_url 时保留 SDK 默认地址。"""
    constructor = MagicMock(return_value=object())
    monkeypatch.setattr(openai, 'ChatOpenAI', constructor)

    openai.build_chat(ModelConfig(
        provider='openai',
        model_kind='chat',
        model_name='gpt-test',
    ))

    assert 'base_url' not in constructor.call_args.kwargs


def test_openai_embedding_passes_base_url_and_retry_policy(monkeypatch):
    """测试 OpenAI Embeddings 支持地址覆盖和重试次数。"""
    constructor = MagicMock(return_value=object())
    monkeypatch.setattr(openai, 'OpenAIEmbeddings', constructor)

    openai.build_embedding(ModelConfig(
        provider='openai',
        model_kind='embedding',
        model_name='embedding-test',
        base_url='https://proxy.example/v1',
        retry_policy={'max_retries': 4},
    ))

    constructor.assert_called_once_with(
        model='embedding-test',
        base_url='https://proxy.example/v1',
        max_retries=4,
    )


def test_openai_embedding_rejects_chat_generation_options(monkeypatch):
    """测试 OpenAI Embeddings Builder 拒绝聊天生成选项。"""
    constructor = MagicMock(return_value=object())
    monkeypatch.setattr(openai, 'OpenAIEmbeddings', constructor)

    with pytest.raises(ModelConfigError, match='generation options'):
        openai.build_embedding(ModelConfig(
            provider='openai',
            model_kind='embedding',
            model_name='embedding-test',
            temperature=0.2,
        ))

    constructor.assert_not_called()


def test_openai_compatible_chat_builder_maps_generation_options(monkeypatch):
    """测试 OpenAI-compatible Builder 映射统一生成配置。"""
    constructor = MagicMock(return_value=object())
    monkeypatch.setattr(
        openai_compatible,
        'OpenAICompatibleChatModel',
        constructor,
    )

    openai_compatible.build_chat(ModelConfig(
        provider='openai_compatible',
        model_kind='chat',
        model_name='qwen',
        credential='secret',
        base_url='https://gateway.example/v1',
        temperature=0.4,
        max_tokens=256,
        top_p=0.85,
        retry_policy={'max_retries': 7},
    ))

    constructor.assert_called_once_with(
        model='qwen',
        base_url='https://gateway.example/v1',
        api_key='secret',
        max_retries=7,
        temperature=0.4,
        max_tokens=256,
        top_p=0.85,
    )


def test_openai_compatible_omits_unset_generation_options(monkeypatch):
    """测试 OpenAI-compatible 未指定生成参数时保留集成默认值。"""
    constructor = MagicMock(return_value=object())
    monkeypatch.setattr(
        openai_compatible,
        'OpenAICompatibleChatModel',
        constructor,
    )

    openai_compatible.build_chat(ModelConfig(
        provider='openai_compatible',
        model_kind='chat',
        model_name='qwen',
        base_url='https://gateway.example/v1',
    ))

    kwargs = constructor.call_args.kwargs
    assert 'temperature' not in kwargs
    assert 'max_tokens' not in kwargs
    assert 'top_p' not in kwargs


def test_openai_compatible_embedding_rejects_chat_generation_options(monkeypatch):
    """测试 OpenAI-compatible Embeddings Builder 拒绝聊天生成选项。"""
    constructor = MagicMock(return_value=object())
    monkeypatch.setattr(openai_compatible, 'OpenAIEmbeddings', constructor)

    with pytest.raises(ModelConfigError, match='generation options'):
        openai_compatible.build_embedding(ModelConfig(
            provider='openai_compatible',
            model_kind='embedding',
            model_name='embedding-test',
            base_url='https://gateway.example/v1',
            top_p=0.8,
        ))

    constructor.assert_not_called()


def test_default_factory_wraps_initialization_error_without_secret(monkeypatch):
    """测试初始化异常转换并避免泄漏凭据。"""
    constructor = MagicMock(side_effect=RuntimeError('secret'))
    monkeypatch.setattr(openai, 'ChatOpenAI', constructor)

    with pytest.raises(ModelInitializationError) as error:
        create(ModelConfig(
            provider='openai',
            model_kind='chat',
            model_name='gpt-test',
            credential='secret',
        ))

    assert 'secret' not in str(error.value)


def test_factory_can_use_injected_registry():
    """测试 Factory 可以注入测试 Registry。"""
    builder = MagicMock()
    builder.build.return_value = object()
    factory = ModelFactory(ModelRegistry({('custom', 'chat'): builder}))

    config = ModelConfig(
        provider='custom',
        model_kind='chat',
        model_name='stub',
    )
    factory.create(config)

    builder.build.assert_called_once_with(config)


def test_openai_compatible_builder_rejects_wrong_kind():
    """测试 Builder 拒绝错误模型类型。"""
    with pytest.raises(ModelConfigError):
        openai_compatible.build_chat(ModelConfig(
            provider='openai_compatible',
            model_kind='embedding',
            model_name='embedding',
            base_url='https://gateway.example/v1',
        ))
