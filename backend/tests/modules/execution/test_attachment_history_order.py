"""History attachment block ordering tests."""

from types import SimpleNamespace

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
    assert history_human.content_blocks[2]['text'] == '再读结论'
