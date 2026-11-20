"""Validate supported text and image attachment payloads."""

from dataclasses import dataclass
from pathlib import PurePath
import struct

MAX_FILE_BYTES = 10 * 1024 * 1024
MAX_REQUEST_FILES = 5
MAX_TEXT_CHARS = 60_000
MAX_IMAGE_PIXELS = 25_000_000
_ALLOWED_TEXT_EXTENSIONS = {'.txt', '.md', '.csv'}


@dataclass(frozen=True, slots=True)
class ValidatedAttachment:
    """Normalized upload payload after content validation."""

    filename: str
    mime_type: str
    content: bytes
    extracted_text: str | None

    @property
    def size(self) -> int:
        return len(self.content)


def validate_attachment(filename: str, content: bytes) -> ValidatedAttachment:
    """Validate a supported UTF-8 text or raster image upload."""
    if not content:
        raise ValueError('empty attachment')
    if len(content) > MAX_FILE_BYTES:
        raise ValueError('attachment too large')
    safe_name = PurePath(filename.replace('\\', '/')).name[:255]
    suffix = PurePath(safe_name).suffix.lower()
    if suffix in _ALLOWED_TEXT_EXTENSIONS:
        try:
            text = content.decode('utf-8-sig')
        except UnicodeDecodeError as exc:
            raise ValueError('text attachment must be UTF-8') from exc
        if len(text) > MAX_TEXT_CHARS:
            raise ValueError('text attachment content is too large')
        mime_type = {
            '.txt': 'text/plain',
            '.md': 'text/markdown',
            '.csv': 'text/csv',
        }[suffix]
        return ValidatedAttachment(safe_name, mime_type, content, text)
    mime_type, width, height = _image_metadata(content)
    if width * height > MAX_IMAGE_PIXELS:
        raise ValueError('image dimensions are too large')
    expected_extension = {
        'image/png': {'.png'},
        'image/jpeg': {'.jpg', '.jpeg'},
        'image/webp': {'.webp'},
    }[mime_type]
    if suffix not in expected_extension:
        raise ValueError('image extension does not match content')
    return ValidatedAttachment(safe_name, mime_type, content, None)


def _image_metadata(content: bytes) -> tuple[str, int, int]:
    """Read image type and dimensions from standard format headers."""
    if content.startswith(b'\x89PNG\r\n\x1a\n') and len(content) >= 24:
        if content[12:16] != b'IHDR':
            raise ValueError('invalid PNG image')
        width, height = struct.unpack('>II', content[16:24])
        if not width or not height:
            raise ValueError('invalid PNG dimensions')
        _validate_png_chunks(content)
        return 'image/png', width, height
    if content.startswith(b'RIFF') and content[8:12] == b'WEBP':
        width, height = _webp_dimensions(content)
        return 'image/webp', width, height
    if content.startswith(b'\xff\xd8'):
        width, height = _jpeg_dimensions(content)
        return 'image/jpeg', width, height
    raise ValueError('unsupported attachment format')


def _validate_png_chunks(content: bytes) -> None:
    """Reject truncated PNG chunk streams and missing IEND markers."""
    offset = 8
    saw_header = False
    saw_end = False
    while offset + 12 <= len(content):
        chunk_size = int.from_bytes(content[offset:offset + 4], 'big')
        chunk_type = content[offset + 4:offset + 8]
        chunk_end = offset + 12 + chunk_size
        if chunk_end > len(content):
            break
        if chunk_type == b'IHDR':
            saw_header = chunk_size == 13 and offset == 8
        if chunk_type == b'IEND':
            saw_end = chunk_size == 0 and chunk_end == len(content)
            break
        offset = chunk_end
    if not saw_header or not saw_end:
        raise ValueError('invalid PNG image')


def _webp_dimensions(content: bytes) -> tuple[int, int]:
    """Read dimensions from VP8, VP8L, or VP8X WebP headers."""
    offset = 12
    while offset + 8 <= len(content):
        chunk_type = content[offset:offset + 4]
        chunk_size = int.from_bytes(content[offset + 4:offset + 8], 'little')
        data = content[offset + 8:offset + 8 + chunk_size]
        if len(data) < chunk_size:
            break
        if chunk_type == b'VP8X' and len(data) >= 10:
            width = int.from_bytes(data[4:7], 'little') + 1
            height = int.from_bytes(data[7:10], 'little') + 1
            return width, height
        if chunk_type == b'VP8L' and len(data) >= 5 and data[0] == 0x2F:
            width = 1 + data[1] + ((data[2] & 0x3F) << 8)
            height = 1 + (data[2] >> 6) + (data[3] << 2) + ((data[4] & 0x0F) << 10)
            return width, height
        if chunk_type == b'VP8 ' and len(data) >= 10 and data[3:6] == b'\x9d\x01\x2a':
            width = int.from_bytes(data[6:8], 'little') & 0x3FFF
            height = int.from_bytes(data[8:10], 'little') & 0x3FFF
            return width, height
        offset += 8 + chunk_size + (chunk_size & 1)
    raise ValueError('invalid WebP image')


def _jpeg_dimensions(content: bytes) -> tuple[int, int]:
    """Read dimensions from a JPEG start-of-frame marker."""
    offset = 2
    while offset + 4 <= len(content):
        if content[offset] != 0xFF:
            offset += 1
            continue
        marker = content[offset + 1]
        offset += 2
        if marker in {0xD8, 0xD9} or 0xD0 <= marker <= 0xD7:
            continue
        if offset + 2 > len(content):
            break
        segment_length = int.from_bytes(content[offset:offset + 2], 'big')
        if segment_length < 2 or offset + segment_length > len(content):
            break
        if marker in {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}:
            if segment_length < 7:
                break
            height, width = struct.unpack('>HH', content[offset + 3:offset + 7])
            return width, height
        offset += segment_length
    raise ValueError('invalid JPEG image')


__all__ = [
    'MAX_FILE_BYTES',
    'MAX_IMAGE_PIXELS',
    'MAX_REQUEST_FILES',
    'MAX_TEXT_CHARS',
    'ValidatedAttachment',
    'validate_attachment',
]
