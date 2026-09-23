"""AICore Model 配置测试。"""

import pytest

from boagent.core.aicore.model.config import ModelConfig
from boagent.core.aicore.model.errors import ModelConfigError


def test_model_config_normalizes_values_and_freezes_options():
    """测试配置标准化并冻结可变字段。"""
    config = ModelConfig(
        provider=' OpenAI ',
        model_kind='chat',
        model_name=' gpt-test ',
        options={'temperature': 0.2},
    )

    assert config.provider == 'openai'
    assert config.model_name == 'gpt-test'
    assert config.registry_key == ('openai', 'chat')
    assert config.temperature is None
    assert config.max_tokens is None
    assert config.top_p is None
    with pytest.raises(TypeError):
        config.options['temperature'] = 0.5


def test_model_config_rejects_generation_options_for_embeddings():
    """测试 Embeddings 配置拒绝聊天生成参数。"""
    for name, value in (
        ('temperature', 0.2),
        ('max_tokens', 100),
        ('top_p', 0.8),
    ):
        with pytest.raises(ModelConfigError, match=name):
            ModelConfig(
                provider='openai',
                model_kind='embedding',
                model_name='embedding-test',
                **{name: value},
            )


def test_model_config_rejects_duplicate_generation_options():
    """测试显式生成字段与 options 重复时拒绝配置。"""
    with pytest.raises(ModelConfigError, match='temperature'):
        ModelConfig(
            provider='openai',
            model_kind='chat',
            model_name='gpt-test',
            temperature=0.3,
            options={'temperature': 0.2},
        )


def test_model_config_validates_generation_option_values():
    """测试生成参数取值校验。"""
    with pytest.raises(ModelConfigError, match='temperature'):
        ModelConfig(
            provider='openai',
            model_kind='chat',
            model_name='gpt-test',
            temperature=-0.1,
        )

    with pytest.raises(ModelConfigError, match='max_tokens'):
        ModelConfig(
            provider='openai',
            model_kind='chat',
            model_name='gpt-test',
            max_tokens=0,
        )

    with pytest.raises(ModelConfigError, match='max_tokens'):
        ModelConfig(
            provider='openai',
            model_kind='chat',
            model_name='gpt-test',
            max_tokens=True,
        )

    with pytest.raises(ModelConfigError, match='top_p'):
        ModelConfig(
            provider='openai',
            model_kind='chat',
            model_name='gpt-test',
            top_p=1.1,
        )


def test_model_config_rejects_invalid_retry_policy():
    """测试重试策略只接受非负 max_retries。"""
    with pytest.raises(ModelConfigError, match='max_retries'):
        ModelConfig(
            provider='openai',
            model_kind='chat',
            model_name='gpt-test',
            retry_policy={'max_retries': -1},
        )

    with pytest.raises(ModelConfigError, match='unsupported retry policy'):
        ModelConfig(
            provider='openai',
            model_kind='chat',
            model_name='gpt-test',
            retry_policy={'backoff': 2},
        )


def test_model_config_rejects_missing_model_name():
    """测试缺少模型名称时在构造阶段失败。"""
    with pytest.raises(ModelConfigError, match='model_name is required'):
        ModelConfig(
            provider='openai',
            model_kind='chat',
            model_name=' ',
        )


def test_model_config_requires_base_url_for_openai_compatible():
    """测试 OpenAI-compatible 必须提供服务地址。"""
    with pytest.raises(ModelConfigError, match='base_url'):
        ModelConfig(
            provider='openai_compatible',
            model_kind='chat',
            model_name='qwen',
        )
