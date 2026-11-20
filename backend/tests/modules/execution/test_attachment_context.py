"""Execution context multimodal attachment tests."""

from boagent.core.aicore.message import HumanMessage
from boagent.core.aicore.message import to_langchain_message
from boagent.modules.execution.application.context import ContextManager


def test_build_context_adds_text_attachment_as_text_block() -> None:
    messages = ContextManager().build(
        spec={},
        message='总结附件',
        session_id='session_1',
        attachments=(('notes.txt', b'hello', 'hello', 'text/plain'),),
    )
    human = messages[-1]
    assert isinstance(human, HumanMessage)
    assert human.content_blocks[-1]['text'] == '\n\n[附件：notes.txt]\nhello'


def test_langchain_message_keeps_image_as_standard_image_url_block() -> None:
    human = HumanMessage(
        content='看图',
        content_blocks=(
            {'type': 'text', 'text': '看图'},
            {'type': 'image', 'url': 'data:image/png;base64,AAAA'},
        ),
    )
    message = to_langchain_message(human)
    assert message.content == [
        {'type': 'text', 'text': '看图'},
        {'type': 'image_url', 'image_url': {'url': 'data:image/png;base64,AAAA'}},
    ]


def test_plain_human_message_remains_plain_text() -> None:
    message = to_langchain_message(HumanMessage(content='hello'))
    assert message.content == 'hello'
