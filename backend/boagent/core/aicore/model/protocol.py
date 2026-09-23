"""Model Builder 协议和返回类型。"""

from typing import Protocol
from typing import TypeAlias

from langchain_core.embeddings import Embeddings
from langchain_core.language_models.chat_models import BaseChatModel

from boagent.core.aicore.model.config import ModelConfig

LangChainModel: TypeAlias = BaseChatModel | Embeddings


class ModelBuilder(Protocol):
    """根据运行时配置创建 LangChain 模型的协议。"""

    def __call__(self, config: ModelConfig) -> LangChainModel:
        """根据配置创建 LangChain 模型实例。"""
