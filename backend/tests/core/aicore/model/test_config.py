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
    with pytest.raises(TypeError):
        config.options['temperature'] = 0.5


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
