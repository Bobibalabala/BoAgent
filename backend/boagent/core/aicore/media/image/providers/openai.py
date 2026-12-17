"""官方 OpenAI 图片生成与编辑 provider。"""

from __future__ import annotations

import base64
from io import BytesIO

from openai import AsyncOpenAI

from boagent.core.aicore.media.image.types import GeneratedImage
from boagent.core.aicore.media.image.types import ImageProviderError
from boagent.core.aicore.media.image.types import ImageProviderUnsupportedError


class OpenAIImageProvider:
    """Call the official OpenAI Images API using the official async SDK."""

    def __init__(
        self,
        *,
        model_name: str,
        api_key: str | None,
        base_url: str | None,
        timeout: float,
        max_bytes: int = 10 * 1024 * 1024,
        client: AsyncOpenAI | None = None,
    ) -> None:
        """Initialize an OpenAI image provider.

        :param model_name: Image model name from model management.
        :param api_key: Decrypted credential from model management.
        :param base_url: Optional OpenAI endpoint override.
        :param timeout: Request timeout in seconds.
        """
        if not api_key:
            raise ImageProviderError('OpenAI image API key is required')
        self._model_name = model_name
        self._max_bytes = max_bytes
        self._owns_client = client is None
        self._client = client or AsyncOpenAI(
            api_key=api_key,
            base_url=base_url,
            timeout=timeout,
            max_retries=0,
        )

    async def aclose(self) -> None:
        """Close the SDK client owned by this provider."""
        if self._owns_client:
            await self._client.close()

    async def agenerate(
        self,
        prompt: str,
        *,
        size: str | None = None,
        quality: str | None = None,
    ) -> GeneratedImage:
        """Generate one image through the official OpenAI Images API."""
        if not prompt.strip():
            raise ImageProviderError('image generation prompt is required')
        try:
            response = await self._client.images.generate(
                model=self._model_name,
                prompt=prompt.strip(),
                n=1,
                size=size,
                quality=quality,
                response_format='b64_json',
            )
        except Exception as exc:
            raise ImageProviderError('OpenAI image generation request failed') from exc
        return self._parse_response(response)

    async def aedit(
        self,
        image: bytes,
        image_mime_type: str,
        prompt: str,
        *,
        size: str | None = None,
        quality: str | None = None,
    ) -> GeneratedImage:
        """Edit an image through the official OpenAI Images API."""
        if not image:
            raise ImageProviderError('image editing source is required')
        if image_mime_type not in {'image/png', 'image/jpeg', 'image/webp'}:
            raise ImageProviderError('image editing source format is unsupported')
        if not prompt.strip():
            raise ImageProviderError('image editing prompt is required')
        filename = {
            'image/png': 'source.png',
            'image/jpeg': 'source.jpg',
            'image/webp': 'source.webp',
        }[image_mime_type]
        image_file = BytesIO(image)
        image_file.name = filename
        try:
            response = await self._client.images.edit(
                model=self._model_name,
                image=image_file,
                prompt=prompt.strip(),
                n=1,
                size=size,
                quality=quality,
                response_format='b64_json',
            )
        except Exception as exc:
            raise ImageProviderError('OpenAI image editing request failed') from exc
        return self._parse_response(response)

    def _parse_response(self, response: object) -> GeneratedImage:
        """Decode and validate one base64 image from an SDK response."""
        data = getattr(response, 'data', None)
        if not data:
            raise ImageProviderError('OpenAI returned no image data')
        encoded = getattr(data[0], 'b64_json', None)
        if not isinstance(encoded, str) or not encoded:
            raise ImageProviderError('OpenAI returned no base64 image data')
        try:
            content = base64.b64decode(encoded, validate=True)
        except (ValueError, base64.binascii.Error) as exc:
            raise ImageProviderError('OpenAI returned invalid base64 image data') from exc
        if not content or len(content) > self._max_bytes:
            raise ImageProviderError('OpenAI returned an oversized image')
        mime_type = _detect_mime_type(content)
        if mime_type is None:
            raise ImageProviderError('OpenAI returned an unsupported image format')
        return GeneratedImage(content=content, mime_type=mime_type)


def _detect_mime_type(content: bytes) -> str | None:
    if content.startswith(b'\x89PNG\r\n\x1a\n'):
        return 'image/png'
    if content.startswith(b'\xff\xd8'):
        return 'image/jpeg'
    if content.startswith(b'RIFF') and content[8:12] == b'WEBP':
        return 'image/webp'
    return None


__all__ = ['OpenAIImageProvider']
