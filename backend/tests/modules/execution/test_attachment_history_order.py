"""History attachment block ordering tests."""

from types import SimpleNamespace

from boagent.core.aicore.message import AIMessage
from boagent.core.aicore.message import ToolMessage
from boagent.modules.execution.application.context import ContextManager


def test_build_published_context_preserves_interleaved_block_order() -> None:
    turn = SimpleNamespace(
        turn_id='turn_1',
        query={'blocks': [
            {'type': 'text', 'text': '先读文字'},
            {'type': 'image', 'file_id': 'file_1'},
            {'type': 'text', 'text': '再读结论'},
        ]},
        answer={'blocks': [{'type': 'text', 'text': '回答'}]},
    )
    messages = ContextManager().build_published(
        spec={},
        history=[turn],
        message='下一问',
        session_id='session_1',
        attachments_by_turn={
            'turn_1': [(
                1,
                SimpleNamespace(filename='chart.png'),
                b'image-bytes',
                None,
                'image/png',
            )],
        },
        current_attachments=(),
    )

    history_human = messages[-3]
    assert [block['type'] for block in history_human.content_blocks] == [
        'text',
        'image',
        'text',
    ]
    assert history_human.content_blocks[0]['text'] == '先读文字'


def test_build_published_context_restores_sanitized_tool_asset_metadata() -> None:
    turn = SimpleNamespace(
        turn_id='turn_tools',
        query={'blocks': [{'type': 'text', 'text': '生成图片'}]},
        answer={
            'blocks': [{'type': 'text', 'text': '已完成'}],
            'tool_calls': [{
                'call_id': 'call_image',
                'name': 'image_generation',
                'arguments': {'prompt': '一座城市', 'api_key': 'secret'},
                'result': {
                    'type': 'image',
                    'asset_id': 'asset_1',
                    'filename': 'city.png',
                    'mime_type': 'image/png',
                    'object_key': 'boagent/images/asset_1.png',
                    'api_key': 'secret',
                },
            }],
        },
    )

    messages = ContextManager().build_published(
        spec={},
        history=[turn],
        message='编辑刚才的图片',
        session_id='session_1',
        attachments_by_turn={},
        current_attachments=(),
    )

    restored = messages[1:3]
    assert isinstance(restored[0], AIMessage)
    assert restored[0].tool_calls[0].name == 'image_generation'
    assert isinstance(restored[1], ToolMessage)
    assert 'asset_1' in restored[1].content
    assert 'object_key' not in restored[1].content
    assert 'api_key' not in restored[1].content
