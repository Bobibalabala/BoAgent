"""xAI Grok Imagine image provider adapter."""

from __future__ import annotations

import base64
from collections.abc import Mapping
from typing import Any

from boagent.core.aicore.media.image.providers.openai_compatible import _build_image
from boagent.core.aicore.media.image.providers.openai_compatible import _encode_multipart
from boagent.core.aicore.media.image.types import GeneratedImage
from boagent.core.aicore.media.image.types import ImageProviderError
from boagent.core.aicore.media.image.types import ImageProviderUnsupportedError
from boagent.core.infra.http_client import AsyncHttpClient
from boagent.core.infra.http_client import HttpAuth
from boagent.core.infra.http_client import HttpClientError
from boagent.core.infra.http_client import HttpTimeout


class XaiImageProvider:
    """Call the xAI image generation and editing endpoints."""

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
        """Initialize xAI image provider from model-management settings."""
        if not api_key:
            raise ImageProviderError('xAI image API key is required')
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
        """Generate one image through xAI's image generation endpoint."""
        if not prompt.strip():
            raise ImageProviderError('image generation prompt is required')
        fields = {
            'model': (None, self._model_name, None),
            'prompt': (None, prompt.strip(), None),
        }
        if size:
            fields['aspect_ratio'] = (None, size, None)
        if quality:
            fields['quality'] = (None, quality, None)
        return await self._request_multipart('/images/generations', fields)

    async def aedit(
        self,
        image: bytes,
        image_mime_type: str,
        prompt: str,
        *,
        size: str | None = None,
        quality: str | None = None,
    ) -> GeneratedImage:
        """Edit one image using xAI's exact model/prompt/image contract."""
        if not image:
            raise ImageProviderError('image editing source is required')
        if image_mime_type not in {'image/png', 'image/jpeg', 'image/webp'}:
            raise ImageProviderError('image editing source format is unsupported')
        if not prompt.strip():
            raise ImageProviderError('image editing prompt is required')
        extension = image_mime_type.removeprefix('image/').replace('jpeg', 'jpg')
        fields = {
            'model': (None, self._model_name, None),
            'prompt': (None, prompt.strip(), None),
            'image': (f'source.{extension}', image, image_mime_type),
        }
        return await self._request_multipart('/images/edits', fields)

    async def _request_multipart(
        self,
        path: str,
        fields: Mapping[str, tuple[str | None, str | bytes, str | None]],
    ) -> GeneratedImage:
        boundary = 'BoAgentXaiImageBoundary'
        try:
            response = await self._http.post(
                f'{self._base_url}{path}',
                data=_encode_multipart(fields, boundary),
                headers={
                    'Accept': 'application/json',
                    'Content-Type': f'multipart/form-data; boundary={boundary}',
                },
                auth=HttpAuth.bearer(self._api_key),
                timeout=self._timeout,
                response_mode='json',
                retries=0,
            )
        except (HttpClientError, OSError) as exc:
            raise ImageProviderError('xAI image request failed') from exc
        if response.status_code in {404, 405, 501}:
            raise ImageProviderUnsupportedError('xAI image operation is unsupported')
        if response.status_code < 200 or response.status_code >= 300:
            raise ImageProviderError(
                f'xAI image request failed with HTTP {response.status_code}: '
                f'{_safe_error(response.body)}'
            )
        return _parse_response(response.body, max_bytes=self._max_bytes)


def _parse_response(body: Any, *, max_bytes: int) -> GeneratedImage:
    if not isinstance(body, Mapping):
        raise ImageProviderError('xAI image response is invalid')
    data = body.get('data')
    if not isinstance(data, list) or not data or not isinstance(data[0], Mapping):
        raise ImageProviderError('xAI image response contains no image')
    item = data[0]
    encoded = item.get('b64_json')
    if isinstance(encoded, str) and encoded:
        try:
            content = base64.b64decode(encoded, validate=True)
        except (ValueError, base64.binascii.Error) as exc:
            raise ImageProviderError('xAI returned invalid base64 image') from exc
        return _build_image(content, max_bytes=max_bytes)
    url = item.get('url')
    if isinstance(url, str) and url:
        raise ImageProviderError('xAI image URL responses are not supported by this adapter')
    raise ImageProviderError('xAI image response contains no supported image data')


def _safe_error(body: Any) -> str:
    if isinstance(body, Mapping):
        error = body.get('error')
        if isinstance(error, Mapping):
            message = str(error.get('message') or error.get('code') or 'provider rejected request')
        else:
            message = str(error or body.get('message') or 'provider rejected request')
    else:
        message = 'provider rejected request'
    return message[:300]


__all__ = ['XaiImageProvider']
