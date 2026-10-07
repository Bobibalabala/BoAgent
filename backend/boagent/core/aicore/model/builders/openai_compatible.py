"""OpenAI-compatible LangChain 模型 Builder。"""

from langchain_openai import OpenAIEmbeddings

from boagent.core.aicore.model.adapters.openai_compatible import OpenAICompatibleChatModel

from boagent.core.aicore.model.config import ModelConfig
from boagent.core.aicore.model.errors import ModelConfigError
from boagent.core.aicore.model.protocol import LangChainModel


def _generation_kwargs(config: ModelConfig) -> dict[str, object]:
    """将通用生成参数映射为 OpenAI-compatible 构造参数。"""
    kwargs: dict[str, object] = {}
    if config.temperature is not None:
        kwargs['temperature'] = config.temperature
    if config.max_tokens is not None:
        kwargs['max_tokens'] = config.max_tokens
    if config.top_p is not None:
        kwargs['top_p'] = config.top_p
    return kwargs


def _thinking_kwargs(config: ModelConfig) -> dict[str, object]:
    """将 OpenAI-compatible thinking 配置转换为服务参数。"""
    if config.thinking is None:
        return {}

    extra_body = config.options.get('extra_body', {})
    if not isinstance(extra_body, dict):
        raise ModelConfigError('extra_body must be a mapping')
    if 'thinking' in extra_body:
        raise ModelConfigError(
            'thinking must be configured through ModelConfig.thinking'
        )

    thinking_type = 'enabled' if config.thinking.enabled else 'disabled'
    kwargs: dict[str, object] = {
        'extra_body': {
            **extra_body,
            'thinking': {
                'type': thinking_type,
            },
        },
    }
    if config.thinking.enabled and config.thinking.effort is not None:
        kwargs['reasoning_effort'] = config.thinking.effort
    return kwargs


def _common_kwargs(config: ModelConfig) -> dict[str, object]:
    """提取 OpenAI-compatible 模型的通用参数。"""
    if not config.base_url:
        raise ModelConfigError('base_url is required for openai_compatible')

    kwargs = dict(config.options)
    kwargs.update(_thinking_kwargs(config))
    kwargs['model'] = config.model_name
    kwargs['base_url'] = config.base_url
    if config.credential is not None:
        kwargs['api_key'] = config.credential
    if config.timeout is not None:
        kwargs['timeout'] = config.timeout
    if config.retry_policy:
        kwargs['max_retries'] = config.retry_policy['max_retries']
    return kwargs


def build_chat(config: ModelConfig) -> LangChainModel:
    """创建 OpenAI-compatible ChatModel。"""
    if config.model_kind != 'chat':
        raise ModelConfigError(
            'openai_compatible chat builder requires model_kind=chat'
        )
    kwargs = _common_kwargs(config)
    kwargs.update(_generation_kwargs(config))
    return OpenAICompatibleChatModel(**kwargs)


def build_embedding(config: ModelConfig) -> LangChainModel:
    """创建 OpenAI-compatible Embeddings。"""
    if config.model_kind != 'embedding':
        raise ModelConfigError(
            'openai_compatible embedding builder requires model_kind=embedding'
        )
    return OpenAIEmbeddings(**_common_kwargs(config))
