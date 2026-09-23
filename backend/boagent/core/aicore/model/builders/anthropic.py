"""Anthropic LangChain 模型 Builder。"""

from langchain_anthropic import ChatAnthropic

from boagent.core.aicore.model.config import ModelConfig
from boagent.core.aicore.model.errors import ModelConfigError
from boagent.core.aicore.model.protocol import LangChainModel


def _generation_kwargs(config: ModelConfig) -> dict[str, object]:
    """将通用生成参数映射为 Anthropic 构造参数。"""
    kwargs: dict[str, object] = {}
    if config.temperature is not None:
        kwargs['temperature'] = config.temperature
    if config.max_tokens is not None:
        kwargs['max_tokens'] = config.max_tokens
    if config.top_p is not None:
        kwargs['top_p'] = config.top_p
    return kwargs


def build_chat(config: ModelConfig) -> LangChainModel:
    """创建 Anthropic ChatModel。"""
    if config.model_kind != 'chat':
        raise ModelConfigError('anthropic builder requires model_kind=chat')

    kwargs = dict(config.options)
    kwargs.update(_generation_kwargs(config))
    if config.thinking is not None and config.thinking.enabled:
        kwargs['thinking'] = {
            'type': 'enabled',
        }
        if config.thinking.effort is not None:
            kwargs['effort'] = config.thinking.effort
    kwargs['model'] = config.model_name
    if config.credential is not None:
        kwargs['api_key'] = config.credential
    if config.timeout is not None:
        kwargs['timeout'] = config.timeout
    if config.retry_policy:
        kwargs['max_retries'] = config.retry_policy['max_retries']
    return ChatAnthropic(**kwargs)
