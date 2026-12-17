"""OpenAI-compatible 图片接口 provider。"""

from __future__ import annotations

import base64
import ipaddress
import re
import socket
from collections.abc import Mapping
from typing import Any
from urllib.parse import urlparse

from boagent.core.aicore.media.image.types import GeneratedImage
from boagent.core.aicore.media.image.types import ImageProviderError
from boagent.core.aicore.media.image.types import ImageProviderUnsupportedError
from boagent.core.infra.http_client import AsyncHttpClient
from boagent.core.infra.http_client import HttpAuth
from boagent.core.infra.http_client import HttpClientError
from boagent.core.infra.http_client import HttpTimeout


class OpenAICompatibleImageProvider:
    """Call OpenAI-compatible Images API endpoints."""

    def __init__(
        self,
        *,
        model_name: str,
        api_key: str | None,
        base_url: str,
        timeout: float,
        max_bytes: int = 10 * 1024 * 1024,
        http_client: AsyncHttpClient | None = None,
    ) -> None:
        """Initialize an OpenAI-compatible image adapter.

        :param model_name: Model name from model management.
        :param api_key: Decrypted credential from model management.
        :param base_url: Images API base URL from model management.
        :param timeout: Request timeout in seconds.
        """
        self._model_name = model_name
        self._api_key = api_key
        self._base_url = base_url.rstrip('/')
        self._timeout = HttpTimeout(total=timeout, connect=timeout, read=timeout, write=timeout)
        self._max_bytes = max_bytes
        self._owns_http = http_client is None
        self._http = http_client or AsyncHttpClient()

    async def aclose(self) -> None:
        """Close the HTTP client owned by this provider."""
        if self._owns_http:
            await self._http.ashutdown()

    async def agenerate(
        self,
        prompt: str,
        *,
        size: str | None = None,
        quality: str | None = None,
    ) -> GeneratedImage:
        """Generate one image through `/images/generations`."""
        if not prompt.strip():
            raise ImageProviderError('image generation prompt is required')
        payload: dict[str, str | int] = {
            'model': self._model_name,
            'prompt': prompt.strip(),
            'n': 1,
        }
        if size:
            payload['size'] = size
        if quality:
            payload['quality'] = quality
        try:
            response = await self._http.post(
                f'{self._base_url}/images/generations',
                json=payload,
                headers={'Accept': 'application/json'},
                auth=HttpAuth.bearer(self._api_key) if self._api_key else None,
                timeout=self._timeout,
                response_mode='json',
                retries=1,
                retry_non_idempotent=True,
            )
        except (HttpClientError, OSError) as exc:
            raise ImageProviderError('image generation request failed') from exc
        self._raise_for_status(response.status_code, response.body, operation='generation')
        return await self._parse_response(response.body)

    async def aedit(
        self,
        image: bytes,
        image_mime_type: str,
        prompt: str,
        *,
        size: str | None = None,
        quality: str | None = None,
    ) -> GeneratedImage:
        """Edit one image through `/images/edits`."""
        if not image:
            raise ImageProviderError('image editing source is required')
        if image_mime_type not in {'image/png', 'image/jpeg', 'image/webp'}:
            raise ImageProviderError('image editing source format is unsupported')
        if not prompt.strip():
            raise ImageProviderError('image editing prompt is required')
        extension = image_mime_type.removeprefix('image/').replace('jpeg', 'jpg')
        fields: dict[str, tuple[str | None, str | bytes, str | None]] = {
            'model': (None, self._model_name, None),
            'prompt': (None, prompt.strip(), None),
            'n': (None, '1', None),
            'image': (f'source.{extension}', image, image_mime_type),
        }
        if size:
            fields['size'] = (None, size, None)
        if quality:
            fields['quality'] = (None, quality, None)
        boundary = 'BoAgentImageEditBoundary'
        try:
            response = await self._http.post(
                f'{self._base_url}/images/edits',
                data=_encode_multipart(fields, boundary),
                headers={
                    'Accept': 'application/json',
                    'Content-Type': f'multipart/form-data; boundary={boundary}',
                },
                auth=HttpAuth.bearer(self._api_key) if self._api_key else None,
                timeout=self._timeout,
                response_mode='json',
                retries=0,
            )
        except (HttpClientError, OSError) as exc:
            raise ImageProviderError(
                f'image editing request failed ({type(exc).__name__})'
            ) from exc
        self._raise_for_status(response.status_code, response.body, operation='editing')
        return await self._parse_response(response.body)

    def _raise_for_status(self, status_code: int, body: Any, *, operation: str) -> None:
        if status_code in {404, 405, 501}:
            raise ImageProviderUnsupportedError(f'image {operation} is unsupported')
        if status_code < 200 or status_code >= 300:
            detail = _safe_provider_error(body)
            suffix = f': {detail}' if detail else ''
            raise ImageProviderError(
                f'image {operation} request failed with HTTP {status_code}{suffix}'
            )

    async def _parse_response(self, body: Any) -> GeneratedImage:
        if not isinstance(body, Mapping):
            raise ImageProviderError('image provider response is invalid')
        data = body.get('data')
        if not isinstance(data, list) or not data or not isinstance(data[0], Mapping):
            raise ImageProviderError('image provider returned no image')
        item = data[0]
        encoded = item.get('b64_json')
        if isinstance(encoded, str) and encoded:
            try:
                content = base64.b64decode(encoded, validate=True)
            except (ValueError, base64.binascii.Error) as exc:
                raise ImageProviderError('image provider returned invalid base64') from exc
            return _build_image(content, max_bytes=self._max_bytes)
        url = item.get('url')
        if isinstance(url, str) and url:
            return await self._download_image(url)
        raise ImageProviderError('image provider returned no supported image data')

    async def _download_image(self, url: str) -> GeneratedImage:
        if not _is_public_https_url(url):
            raise ImageProviderError('image result URL is not allowed')
        response = await self._http.get(
            url,
            timeout=self._timeout,
            response_mode='bytes',
            retries=0,
        )
        if response.status_code < 200 or response.status_code >= 300:
            raise ImageProviderError('image result download failed')
        if response.is_truncated:
            raise ImageProviderError('generated image is oversized')
        return _build_image(response.content, max_bytes=self._max_bytes)


def _encode_multipart(
    fields: Mapping[str, tuple[str | None, str | bytes, str | None]],
    boundary: str,
) -> bytes:
    chunks: list[bytes] = []
    delimiter = boundary.encode('ascii')
    for name, (filename, value, mime_type) in fields.items():
        chunks.append(b'--' + delimiter + b'\r\n')
        disposition = f'form-data; name="{name}"'
        if filename is not None:
            disposition += f'; filename="{filename}"'
        chunks.append(f'Content-Disposition: {disposition}\r\n'.encode('ascii'))
        if mime_type is not None:
            chunks.append(f'Content-Type: {mime_type}\r\n'.encode('ascii'))
        chunks.append(b'\r\n')
        chunks.append(value.encode('utf-8') if isinstance(value, str) else value)
        chunks.append(b'\r\n')
    chunks.append(b'--' + delimiter + b'--\r\n')
    return b''.join(chunks)


def _build_image(content: bytes, *, max_bytes: int) -> GeneratedImage:
    if not content or len(content) > max_bytes:
        raise ImageProviderError('image provider returned an oversized image')
    mime_type = _detect_mime_type(content)
    if mime_type is None:
        raise ImageProviderError('image provider returned an unsupported image format')
    return GeneratedImage(content=content, mime_type=mime_type)


def _detect_mime_type(content: bytes) -> str | None:
    if content.startswith(b'\x89PNG\r\n\x1a\n'):
        return 'image/png'
    if content.startswith(b'\xff\xd8'):
        return 'image/jpeg'
    if content.startswith(b'RIFF') and content[8:12] == b'WEBP':
        return 'image/webp'
    return None


def _is_public_https_url(url: str) -> bool:
    parsed = urlparse(url)
    if parsed.scheme != 'https' or not parsed.hostname or parsed.username or parsed.password:
        return False
    if parsed.hostname.lower() in {'localhost', 'localhost.localdomain', 'metadata.google.internal'}:
        return False
    try:
        addresses = {item[4][0] for item in socket.getaddrinfo(parsed.hostname, parsed.port or 443)}
    except (OSError, socket.gaierror):
        return False
    return bool(addresses) and all(ipaddress.ip_address(address).is_global for address in addresses)


def _safe_provider_error(body: Any) -> str | None:
    if not isinstance(body, Mapping):
        return None
    error = body.get('error')
    if isinstance(error, Mapping):
        values = [
            str(error[key]).strip()
            for key in ('code', 'type', 'param', 'message')
            if isinstance(error.get(key), (str, int, float)) and str(error[key]).strip()
        ]
    elif isinstance(error, str) and error.strip():
        values = [error.strip()]
    else:
        return None
    detail = ': '.join(dict.fromkeys(values))
    detail = re.sub(r'https?://\S+', '[redacted-url]', detail)
    detail = re.sub(
        r'(?i)(api[_-]?key|authorization|bearer)\s*[:=]\s*[^\s,;]+',
        r'\1=[redacted]',
        detail,
    )
    detail = re.sub(r'(?i)sk-[a-z0-9_-]+', '[redacted-key]', detail)
    return detail[:500] or None


__all__ = ['OpenAICompatibleImageProvider']
