"""Execution SSE schema 测试。"""

import json

from boagent.modules.execution.presentation.schemas import TurnEventEnvelope
from boagent.modules.execution.presentation.schemas import encode_sse


def test_encode_sse_uses_turn_chunk_and_matching_event_id() -> None:
    event = TurnEventEnvelope(
        event_id='run.one:1',
        run_id='run.one',
        session_id='session.one',
        seq=1,
        kind='message.delta',
        data={'content_delta': 'hello'},
        timestamp='2026-10-07T00:00:00.000+00:00',
    )

    encoded = encode_sse(event=event)
    lines = encoded.strip().splitlines()
    payload = json.loads(lines[2].removeprefix('data: '))

    assert lines[0] == 'event: turn.chunk'
    assert lines[1] == 'id: run.one:1'
    assert payload == {
        'schema_version': 1,
        'event_id': 'run.one:1',
        'run_id': 'run.one',
        'session_id': 'session.one',
        'seq': 1,
        'kind': 'message.delta',
        'data': {'content_delta': 'hello'},
        'timestamp': '2026-10-07T00:00:00.000+00:00',
    }
