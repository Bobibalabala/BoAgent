"""Model 创建入口和默认注册表。"""

from collections.abc import Callable
from typing import Final

from boagent.core.aicore.model.builders import build_anthropic_chat
from boagent.core.aicore.model.builders import build_compatible_chat
from boagent.core.aicore.model.builders import build_compatible_embedding
from boagent.core.aicore.model.builders import build_ollama_chat
from boagent.core.aicore.model.builders import build_openai_chat
from boagent.core.aicore.model.builders import build_openai_embedding
from boagent.core.aicore.model.config import ModelConfig
from boagent.core.aicore.model.errors import ModelError
from boagent.core.aicore.model.errors import ModelInitializationError
from boagent.core.aicore.model.protocol import LangChainModel
from boagent.core.aicore.model.registry import ModelBuilder
from boagent.core.aicore.model.registry import ModelRegistry

_DEFAULT_BUILDERS: Final[dict[tuple[str, str], ModelBuilder]] = {
    ('openai', 'chat'): build_openai_chat,
    ('openai', 'embedding'): build_openai_embedding,
    ('openai_compatible', 'chat'): build_compatible_chat,
    ('openai_compatible', 'embedding'): build_compatible_embedding,
    ('anthropic', 'chat'): build_anthropic_chat,
    ('ollama', 'chat'): build_ollama_chat,
}


class ModelFactory:
    """根据运行时配置创建 LangChain 模型。"""

    def __init__(self, registry: ModelRegistry | None = None) -> None:
        """初始化模型创建器。"""
        self.registry = registry or ModelRegistry(_DEFAULT_BUILDERS)

    def create(self, config: ModelConfig) -> LangChainModel:
        """创建模型并将底层初始化失败转换为 aicore 错误。"""
        try:
            return self.registry.create(config)
        except ModelError:
            raise
        except Exception as exc:
            raise ModelInitializationError(
                f'failed to initialize {config.safe_repr()}'
            ) from exc


_default_factory = ModelFactory()


def create(config: ModelConfig) -> LangChainModel:
    """使用默认 ModelFactory 创建 LangChain 模型。"""
    return _default_factory.create(config)
