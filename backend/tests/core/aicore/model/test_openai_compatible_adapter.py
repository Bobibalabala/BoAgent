"""OpenAI-compatible reasoning 响应适配测试。"""

from langchain_core.messages import AIMessageChunk

from boagent.core.aicore.message import from_langchain_chunk
from boagent.core.aicore.message import from_langchain_message
from boagent.core.aicore.model.adapters.openai_compatible import OpenAICompatibleChatModel


def test_adapter_preserves_reasoning_content():
    """测试非流式响应保留 provider 的 reasoning_content。"""
    model = OpenAICompatibleChatModel(model='deepseek-test', api_key='test-key')
    result = model._create_chat_result({
        'choices': [{
            'message': {
                'role': 'assistant',
                'content': '2',
                'reasoning_content': '先计算两个数的和。',
            },
            'finish_reason': 'stop',
        }],
        'model': 'deepseek-test',
    })

    message = from_langchain_message(result.generations[0].message)

    assert message.content == '2'
    assert message.reasoning == '先计算两个数的和。'


def test_adapter_preserves_streaming_reasoning_content():
    """测试流式响应保留 reasoning_content 增量。"""
    model = OpenAICompatibleChatModel(model='deepseek-test', api_key='test-key')
    result = model._convert_chunk_to_generation_chunk(
        {
            'choices': [{
                'delta': {
                    'role': 'assistant',
                    'content': '',
                    'reasoning_content': '先分析。',
                },
                'finish_reason': None,
            }],
        },
        AIMessageChunk,
        None,
    )

    assert result is not None
    chunk = from_langchain_chunk(result.message)

    assert chunk.content_delta == ''
    assert chunk.reasoning_delta == '先分析。'


def test_adapter_keeps_standard_response_unchanged():
    """测试没有 reasoning_content 时不伪造 reasoning。"""
    model = OpenAICompatibleChatModel(model='deepseek-test', api_key='test-key')
    result = model._create_chat_result({
        'choices': [{
            'message': {
                'role': 'assistant',
                'content': '普通回答',
            },
            'finish_reason': 'stop',
        }],
        'model': 'deepseek-test',
    })

    message = from_langchain_message(result.generations[0].message)

    assert message.content == '普通回答'
    assert message.reasoning == ''
