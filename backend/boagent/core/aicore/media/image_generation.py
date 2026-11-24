"""OpenAI-compatible 图片生成 HTTP 适配器。"""

from __future__ import annotations

import base64
import ipaddress
import socket
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlparse

from boagent.core.infra.http_client import AsyncHttpClient
from boagent.core.infra.http_client import HttpAuth
from boagent.core.infra.http_client import HttpClientError
from boagent.core.infra.http_client import HttpTimeout


class ImageGenerationError(Exception):
    """图片生成请求或响应无效。"""


class ImageGenerationUnsupportedError(ImageGenerationError):
    """下游明确不支持图片生成。"""


@dataclass(frozen=True, slots=True)
class GeneratedImage:
    """由供应商响应归一化后的图片数据。"""

    content: bytes
    mime_type: str


class OpenAICompatibleImageGeneration:
    """调用 OpenAI-compatible Images API 并归一化图片结果。"""

    def __init__(
        self,
        *,
        base_url: str,
        model_name: str,
        credential: str | None = None,
        timeout: float = 30.0,
        max_bytes: int = 10 * 1024 * 1024,
        http_client: AsyncHttpClient | None = None,
    ) -> None:
        """初始化生图适配器。"""
        self._base_url = base_url.rstrip('/')
        self._model_name = model_name
        self._credential = credential
        self._timeout = HttpTimeout(total=timeout, connect=timeout, read=timeout, write=timeout)
        self._max_bytes = max_bytes
        self._owns_http = http_client is None
        self._http = http_client or AsyncHttpClient()

    async def aclose(self) -> None:
        """关闭 adapter 自己创建的 HTTP 客户端。"""
        if self._owns_http:
            await self._http.ashutdown()

    async def agenerate(
        self,
        prompt: str,
        *,
        size: str | None = None,
        quality: str | None = None,
    ) -> GeneratedImage:
        """根据提示词生成并返回一张图片。"""
        if not prompt.strip():
            raise ImageGenerationError('image generation prompt is required')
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
                auth=HttpAuth.bearer(self._credential) if self._credential else None,
                timeout=self._timeout,
                response_mode='json',
                retries=1,
                retry_non_idempotent=True,
            )
        except (HttpClientError, OSError) as exc:
            raise ImageGenerationError('image generation request failed') from exc
        if response.status_code in {404, 405, 501}:
            raise ImageGenerationUnsupportedError('image generation is unsupported')
        if response.status_code < 200 or response.status_code >= 300:
            raise ImageGenerationError('image generation request failed')
        return await self._parse_response(response.body)

    async def _parse_response(self, body: Any) -> GeneratedImage:
        if not isinstance(body, Mapping):
            raise ImageGenerationError('image generation response is invalid')
        data = body.get('data')
        if not isinstance(data, list) or not data or not isinstance(data[0], Mapping):
            raise ImageGenerationError('image generation returned no image')
        item = data[0]
        encoded = item.get('b64_json')
        if isinstance(encoded, str) and encoded:
            try:
                content = base64.b64decode(encoded, validate=True)
            except (ValueError, base64.binascii.Error) as exc:
                raise ImageGenerationError('image generation returned invalid base64') from exc
            return self._build_image(content)
        url = item.get('url')
        if isinstance(url, str) and url:
            return await self._download_image(url)
        raise ImageGenerationError('image generation returned no supported image data')

    async def _download_image(self, url: str) -> GeneratedImage:
        parsed = urlparse(url)
        if not _is_public_image_url(parsed):
            raise ImageGenerationError('image result URL is not allowed')
        response = await self._http.get(
            url,
            timeout=self._timeout,
            response_mode='bytes',
            retries=0,
        )
        if response.status_code < 200 or response.status_code >= 300:
            raise ImageGenerationError('image result download failed')
        if response.is_truncated or len(response.content) > self._max_bytes:
            raise ImageGenerationError('generated image is too large')
        return self._build_image(response.content)

    def _build_image(self, content: bytes) -> GeneratedImage:
        if not content or len(content) > self._max_bytes:
            raise ImageGenerationError('generated image is too large')
        mime_type = _detect_mime_type(content)
        if mime_type is None:
            raise ImageGenerationError('generated image format is unsupported')
        return GeneratedImage(content=content, mime_type=mime_type)


def _is_public_image_url(parsed: Any) -> bool:
    """只允许通过 HTTPS 下载公网图片，避免供应商响应触发 SSRF。"""
    if parsed.scheme != 'https' or not parsed.hostname or parsed.username or parsed.password:
        return False
    hostname = parsed.hostname.lower()
    if hostname in {'localhost', 'localhost.localdomain', 'metadata.google.internal'}:
        return False
    try:
        addresses = {
            item[4][0]
            for item in socket.getaddrinfo(hostname, parsed.port or 443)
        }
    except (OSError, socket.gaierror):
        return False
    return bool(addresses) and all(ipaddress.ip_address(address).is_global for address in addresses)


def _detect_mime_type(content: bytes) -> str | None:
    if content.startswith(b'\x89PNG\r\n\x1a\n'):
        return 'image/png'
    if content.startswith(b'\xff\xd8'):
        return 'image/jpeg'
    if content.startswith(b'RIFF') and content[8:12] == b'WEBP':
        return 'image/webp'
    return None


__all__ = [
    'GeneratedImage',
    'ImageGenerationError',
    'ImageGenerationUnsupportedError',
    'OpenAICompatibleImageGeneration',
]
