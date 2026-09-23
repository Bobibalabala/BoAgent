"""Ollama LangChain 模型 Builder。"""

from langchain_ollama import ChatOllama

from boagent.core.aicore.model.config import ModelConfig
from boagent.core.aicore.model.errors import ModelConfigError
from boagent.core.aicore.model.protocol import LangChainModel


def _generation_kwargs(config: ModelConfig) -> dict[str, object]:
    """将通用生成参数映射为 Ollama 构造参数。"""
    kwargs: dict[str, object] = {}
    if config.temperature is not None:
        kwargs['temperature'] = config.temperature
    if config.max_tokens is not None:
        kwargs['num_predict'] = config.max_tokens
    if config.top_p is not None:
        kwargs['top_p'] = config.top_p
    return kwargs


def build_chat(config: ModelConfig) -> LangChainModel:
    """创建 Ollama ChatModel。"""
    if config.model_kind != 'chat':
        raise ModelConfigError('ollama builder requires model_kind=chat')

    kwargs = dict(config.options)
    kwargs.update(_generation_kwargs(config))
    if config.thinking is not None and config.thinking.enabled:
        kwargs['reasoning'] = config.thinking.effort or True
    if config.retry_policy:
        raise ModelConfigError(
            'ollama builder does not support retry_policy options'
        )
    kwargs['model'] = config.model_name
    if config.base_url is not None:
        kwargs['base_url'] = config.base_url
    if config.timeout is not None:
        kwargs['timeout'] = config.timeout
    return ChatOllama(**kwargs)
