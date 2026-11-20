"""Attachment validation tests."""

import struct

import pytest

from boagent.modules.attachments.domain.models import AttachmentStorageMode
from boagent.modules.attachments.domain.models import build_attachment_object_key
from boagent.modules.attachments.domain.validator import validate_attachment


def test_build_attachment_object_key_uses_session_and_file_ids() -> None:
    assert build_attachment_object_key('session_1', 'file_1') == (
        'sessions/session_1/attachments/file_1'
    )
def test_build_attachment_object_key_separates_debug_namespace() -> None:
    assert build_attachment_object_key(
        'debugsession_1',
        'file_1',
        mode=AttachmentStorageMode.DEBUG,
    ) == 'debug-sessions/debugsession_1/attachments/file_1'


    result = validate_attachment('report.txt', 'hello'.encode())
    assert result.mime_type == 'text/plain'
    assert result.extracted_text == 'hello'


def test_reject_non_utf8_text_attachment() -> None:
    with pytest.raises(ValueError, match='UTF-8'):
        validate_attachment('report.csv', b'\xff')


def test_reject_image_extension_that_does_not_match_signature() -> None:
    png_header = (
        b'\x89PNG\r\n\x1a\n'
        + struct.pack('>I', 13)
        + b'IHDR'
        + struct.pack('>II', 2, 2)
        + b'\x08\x06\x00\x00\x00'
        + b'\x00' * 4
        + struct.pack('>I', 0)
        + b'IEND'
        + struct.pack('>I', 0)
    )
    with pytest.raises(ValueError, match='extension'):
        validate_attachment('image.jpg', png_header)


def test_reject_truncated_png_with_only_a_signature_and_dimensions() -> None:
    truncated = b'\x89PNG\r\n\x1a\n' + b'\x00' * 8 + struct.pack('>II', 2, 2)
    with pytest.raises(ValueError, match='invalid PNG'):
        validate_attachment('image.png', truncated)


def test_reject_oversized_text_attachment() -> None:
    with pytest.raises(ValueError, match='too large'):
        validate_attachment('large.txt', b'x' * (10 * 1024 * 1024 + 1))
