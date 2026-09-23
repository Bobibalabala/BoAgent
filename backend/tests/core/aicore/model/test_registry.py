"""AICore Model Registry 测试。"""

import pytest

from boagent.core.aicore.model.config import ModelConfig
from boagent.core.aicore.model.errors import UnsupportedModelError
from boagent.core.aicore.model.registry import ModelRegistry


class StubBuilder:
    """返回固定值的测试 Builder。"""

    def build(self, config: ModelConfig) -> str:
        """返回模型类型。"""
        return f'{config.provider}:{config.model_kind}'


def test_registry_finds_builder_by_provider_and_kind():
    """测试 Registry 使用 provider 和 model kind 查找。"""
    builder = StubBuilder()
    registry = ModelRegistry({('test', 'chat'): builder})

    assert registry.get(('test', 'chat')) is builder
    assert registry.create(
        ModelConfig(
            provider='test',
            model_kind='chat',
            model_name='stub',
        )
    ) == 'test:chat'


def test_registry_rejects_unknown_combination():
    """测试 Registry 不对未知组合隐式回退。"""
    registry = ModelRegistry({})

    with pytest.raises(UnsupportedModelError, match='unsupported model'):
        registry.get(('unknown', 'chat'))
