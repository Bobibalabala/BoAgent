"""Anthropic LangChain 模型 Builder。"""

from langchain_anthropic import ChatAnthropic

from boagent.core.aicore.model.config import ModelConfig
from boagent.core.aicore.model.errors import ModelConfigError
from boagent.core.aicore.model.protocol import LangChainModel


def build_chat(config: ModelConfig) -> LangChainModel:
    """创建 Anthropic ChatModel。"""
    if config.model_kind != 'chat':
        raise ModelConfigError('anthropic builder requires model_kind=chat')

    kwargs = dict(config.options)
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
