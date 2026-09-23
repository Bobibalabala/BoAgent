"""平台消息类型测试。"""

from langchain_core.messages import AIMessage as LangChainAIMessage
from langchain_core.messages import AIMessageChunk as LangChainAIMessageChunk
from langchain_core.messages import HumanMessage as LangChainHumanMessage

from boagent.core.aicore.message import AIMessage
from boagent.core.aicore.message import AIMessageChunk
from boagent.core.aicore.message import HumanMessage
from boagent.core.aicore.message import from_langchain_chunk
from boagent.core.aicore.message import from_langchain_message
from boagent.core.aicore.message import to_langchain_message


def test_ai_message_separates_reasoning_and_content():
    """测试 reasoning 与最终文本保持独立。"""
    message = from_langchain_message(LangChainAIMessage(
        content=[
            {'type': 'reasoning', 'text': '先分析'},
            {'type': 'text', 'text': '最终答案'},
        ],
        additional_kwargs={'reasoning_content': '补充分析'},
        response_metadata={'finish_reason': 'stop', 'secret': 'do-not-copy'},
    ))

    assert isinstance(message, AIMessage)
    assert message.content == '最终答案'
    assert message.reasoning == '先分析补充分析'
    assert message.finish_reason == 'stop'
    assert 'secret' not in message.metadata


def test_ai_message_chunk_separates_streaming_reasoning():
    """测试流式 reasoning 和文本增量分离。"""
    chunk = from_langchain_chunk(LangChainAIMessageChunk(
        content=[
            {'type': 'thinking', 'text': '正在分析'},
            {'type': 'text', 'text': '回答片段'},
        ],
    ))

    assert isinstance(chunk, AIMessageChunk)
    assert chunk.reasoning_delta == '正在分析'
    assert chunk.content_delta == '回答片段'


def test_usage_reads_nested_reasoning_tokens():
    """测试读取 LangChain 嵌套的 reasoning token 用量。"""
    message = from_langchain_message(LangChainAIMessage(
        content='答案',
        usage_metadata={
            'input_tokens': 3,
            'output_tokens': 8,
            'total_tokens': 11,
            'output_token_details': {'reasoning': 6},
        },
    ))

    assert message.usage is not None
    assert message.usage.reasoning_tokens == 6


    """测试没有 reasoning 时不伪造内容。"""
    message = from_langchain_message(LangChainAIMessage(content='普通回答'))

    assert message.reasoning == ''
    assert message.content == '普通回答'


def test_human_message_round_trip():
    """测试平台用户消息可回传 LangChain。"""
    message = from_langchain_message(LangChainHumanMessage(content='你好'))
    result = to_langchain_message(message)

    assert isinstance(message, HumanMessage)
    assert result.content == '你好'
