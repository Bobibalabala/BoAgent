from collections.abc import Mapping
from typing import cast

from boagent.core.aicore.model.config import ModelConfig
from boagent.core.aicore.model.errors import UnsupportedModelError
from boagent.core.aicore.model.protocol import LangChainModel
from boagent.core.aicore.model.protocol import ModelBuilder


class ModelRegistry:
    """维护 Model Builder 注册表，不保存模型实例。"""

    def __init__(
        self,
        builders: Mapping[tuple[str, str], ModelBuilder],
    ) -> None:
        """初始化 Builder 注册表。"""
        self._builders: Mapping[tuple[str, str], ModelBuilder] = dict(builders)

    def get(self, key: tuple[str, str]) -> ModelBuilder:
        """根据 provider 和 model kind 获取 Builder。"""
        try:
            return self._builders[key]
        except KeyError as exc:
            provider, model_kind = key
            raise UnsupportedModelError(
                f'unsupported model combination: {provider}/{model_kind}'
            ) from exc

    def create(self, config: ModelConfig) -> LangChainModel:
        """根据配置查找 Builder 并创建 LangChain 模型。"""
        builder = self.get(config.registry_key)
        if hasattr(builder, 'build'):
            return cast(LangChainModel, builder.build(config))
        return builder(config)

    @property
    def keys(self) -> tuple[tuple[str, str], ...]:
        """返回已注册的组合。"""
        return tuple(self._builders)
