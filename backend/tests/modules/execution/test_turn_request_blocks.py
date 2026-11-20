"""Turn request ordered attachment block validation tests."""

import pytest
from pydantic import ValidationError

from boagent.modules.execution.presentation.schemas import TurnRequest


def test_turn_request_preserves_interleaved_block_order() -> None:
    request = TurnRequest.model_validate({
        'blocks': [
            {'type': 'text', 'text': 'first'},
            {'type': 'image', 'file_id': 'file_1'},
            {'type': 'text', 'text': 'second'},
        ],
    })
    assert [block['type'] for block in request.normalized_blocks()] == ['text', 'image', 'text']
    assert request.attachment_positions() == [('file_1', 1)]


def test_turn_request_accepts_five_attachments_among_many_text_blocks() -> None:
    request = TurnRequest.model_validate({
        'blocks': [
            *[{'type': 'text', 'text': f'text-{index}'} for index in range(8)],
            *[{'type': 'file', 'file_id': f'file_{index}'} for index in range(5)],
        ],
    })
    assert len(request.ordered_attachment_ids()) == 5


def test_turn_request_rejects_duplicate_attachment_ids() -> None:
    with pytest.raises(ValidationError, match='attachment IDs must be unique'):
        TurnRequest.model_validate({
            'blocks': [
                {'type': 'file', 'file_id': 'file_1'},
                {'type': 'image', 'file_id': 'file_1'},
            ],
        })


def test_turn_request_rejects_six_attachments() -> None:
    with pytest.raises(ValidationError, match='at most five'):
        TurnRequest.model_validate({
            'blocks': [{'type': 'image', 'file_id': f'file_{index}'} for index in range(6)],
        })


def test_legacy_message_request_normalizes_to_text_block() -> None:
    request = TurnRequest(message='legacy text')
    assert request.normalized_blocks() == [{'type': 'text', 'text': 'legacy text'}]


def test_turn_request_rejects_ambiguous_message_and_blocks() -> None:
    with pytest.raises(ValidationError, match='cannot be combined'):
        TurnRequest.model_validate({
            'message': 'legacy',
            'blocks': [{'type': 'text', 'text': 'new'}],
        })
