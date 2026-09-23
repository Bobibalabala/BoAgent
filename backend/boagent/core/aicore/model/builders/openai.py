"""OpenAI LangChain 模型 Builder。"""

from langchain_openai import ChatOpenAI
from langchain_openai import OpenAIEmbeddings

from boagent.core.aicore.model.config import ModelConfig
from boagent.core.aicore.model.errors import ModelConfigError
from boagent.core.aicore.model.protocol import LangChainModel


def _thinking_kwargs(config: ModelConfig) -> dict[str, object]:
    """将 OpenAI thinking 配置转换为构造参数。"""
    if config.thinking is None or not config.thinking.enabled:
        return {}
    if config.thinking.effort is None:
        return {}
    return {'reasoning_effort': config.thinking.effort}


def _generation_kwargs(config: ModelConfig) -> dict[str, object]:
    """将通用生成参数映射为 OpenAI 构造参数。"""
    kwargs: dict[str, object] = {}
    if config.temperature is not None:
        kwargs['temperature'] = config.temperature
    if config.max_tokens is not None:
        kwargs['max_tokens'] = config.max_tokens
    if config.top_p is not None:
        kwargs['top_p'] = config.top_p
    return kwargs


def _common_kwargs(config: ModelConfig) -> dict[str, object]:
    """提取 LangChain OpenAI 模型的通用参数。"""
    kwargs = dict(config.options)
    kwargs.update(_thinking_kwargs(config))
    kwargs['model'] = config.model_name
    if config.credential is not None:
        kwargs['api_key'] = config.credential
    if config.base_url is not None:
        kwargs['base_url'] = config.base_url
    if config.timeout is not None:
        kwargs['timeout'] = config.timeout
    if config.retry_policy:
        kwargs['max_retries'] = config.retry_policy['max_retries']
    return kwargs


def build_chat(config: ModelConfig) -> LangChainModel:
    """创建 OpenAI ChatModel。"""
    if config.model_kind != 'chat':
        raise ModelConfigError('openai chat builder requires model_kind=chat')
    kwargs = _common_kwargs(config)
    kwargs.update(_generation_kwargs(config))
    return ChatOpenAI(**kwargs)


def build_embedding(config: ModelConfig) -> LangChainModel:
    """创建 OpenAI Embeddings。"""
    if config.model_kind != 'embedding':
        raise ModelConfigError(
            'openai embedding builder requires model_kind=embedding'
        )
    return OpenAIEmbeddings(**_common_kwargs(config))
