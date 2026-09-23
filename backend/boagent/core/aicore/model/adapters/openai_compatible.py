"""OpenAI-compatible ChatOpenAI 响应适配。"""

from typing import Any

from langchain_core.outputs import ChatGenerationChunk
from langchain_core.outputs import ChatResult
from langchain_openai import ChatOpenAI


def _get_value(value: Any, key: str, default: Any = None) -> Any:
    """同时读取字典和 OpenAI 响应对象字段。"""
    if isinstance(value, dict):
        return value.get(key, default)
    return getattr(value, key, default)


class OpenAICompatibleChatModel(ChatOpenAI):
    """保留 OpenAI-compatible provider 的 reasoning_content。"""

    def _create_chat_result(
        self,
        response: dict | Any,
        generation_info: dict | None = None,
    ) -> ChatResult:
        """将 reasoning_content 写入 LangChain AIMessage。"""
        result = super()._create_chat_result(response, generation_info)
        choices = _get_value(response, 'choices', ()) or ()
        for generation, choice in zip(result.generations, choices):
            message = _get_value(choice, 'message', {})
            reasoning = _get_value(message, 'reasoning_content')
            if isinstance(reasoning, str) and reasoning:
                generation.message.additional_kwargs['reasoning_content'] = reasoning
        return result

    def _convert_chunk_to_generation_chunk(
        self,
        chunk: dict,
        default_chunk_class: type,
        base_generation_info: dict | None,
    ) -> ChatGenerationChunk | None:
        """将流式 reasoning_content 写入 AIMessageChunk。"""
        result = super()._convert_chunk_to_generation_chunk(
            chunk,
            default_chunk_class,
            base_generation_info,
        )
        if result is None:
            return None

        choices = chunk.get('choices', ()) or ()
        if not choices:
            return result
        delta = _get_value(choices[0], 'delta', {}) or {}
        reasoning = _get_value(delta, 'reasoning_content')
        if isinstance(reasoning, str) and reasoning:
            result.message.additional_kwargs['reasoning_content'] = reasoning
        return result
