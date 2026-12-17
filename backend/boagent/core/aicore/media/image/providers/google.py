"""Google Gemini 图片生成与编辑 provider。"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from google import genai
from google.genai import types

from boagent.core.aicore.media.image.types import GeneratedImage
from boagent.core.aicore.media.image.types import ImageProviderError
from boagent.core.aicore.media.image.types import ImageProviderUnsupportedError


class GoogleImageProvider:
    """Use the official google-genai SDK for Gemini image operations."""

    def __init__(
        self,
        *,
        model_name: str,
        api_key: str,
        base_url: str | None,
        timeout: float,
        max_bytes: int = 10 * 1024 * 1024,
        client: Any | None = None,
    ) -> None:
        """Initialize Gemini SDK client.

        :param model_name: Gemini image model from model management.
        :param api_key: Decrypted credential from model management.
        :param base_url: Optional endpoint override from model management.
        :param timeout: Request timeout in seconds.
        """
        if not api_key:
            raise ImageProviderError('Google image API key is required')
        self._model_name = model_name
        self._max_bytes = max_bytes
        self._owns_client = client is None
        self._client = client or genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(
                base_url=base_url,
                timeout=int(timeout * 1000),
            ),
        )

    async def aclose(self) -> None:
        """Close the SDK client owned by this provider."""
        if self._owns_client:
            await self._client.aio.aclose()

    async def agenerate(
        self,
        prompt: str,
        *,
        size: str | None = None,
        quality: str | None = None,
    ) -> GeneratedImage:
        """Generate one image using Gemini multimodal generation."""
        if not prompt.strip():
            raise ImageProviderError('image generation prompt is required')
        return await self._generate([prompt.strip()], size=size, quality=quality)

    async def aedit(
        self,
        image: bytes,
        image_mime_type: str,
        prompt: str,
        *,
        size: str | None = None,
        quality: str | None = None,
    ) -> GeneratedImage:
        """Edit an image by sending the source image and prompt to Gemini."""
        if not image:
            raise ImageProviderError('image editing source is required')
        if image_mime_type not in {'image/png', 'image/jpeg', 'image/webp'}:
            raise ImageProviderError('image editing source format is unsupported')
        if not prompt.strip():
            raise ImageProviderError('image editing prompt is required')
        return await self._generate(
            [prompt.strip(), types.Part.from_bytes(data=image, mime_type=image_mime_type)],
            size=size,
            quality=quality,
        )

    async def _generate(
        self,
        contents: list[str | types.Part],
        *,
        size: str | None,
        quality: str | None,
    ) -> GeneratedImage:
        image_config: dict[str, str] = {}
        if size:
            image_config['aspect_ratio'] = _aspect_ratio(size)
            image_config['image_size'] = _image_size(quality)
        config = types.GenerateContentConfig(
            response_modalities=['TEXT', 'IMAGE'],
            image_config=types.ImageConfig(**image_config) if image_config else None,
        )
        try:
            response = await self._client.aio.models.generate_content(
                model=self._model_name,
                contents=contents,
                config=config,
            )
        except Exception as exc:
            message = _safe_google_error(exc)
            if _is_unsupported_error(message):
                raise ImageProviderUnsupportedError(
                    'Google image operation is unsupported'
                ) from exc
            raise ImageProviderError(f'Google image request failed: {message}') from exc
        return _extract_image(response, max_bytes=self._max_bytes)


def _extract_image(response: Any, *, max_bytes: int) -> GeneratedImage:
    candidates = getattr(response, 'candidates', None) or []
    for candidate in candidates:
        content = getattr(candidate, 'content', None)
        for part in getattr(content, 'parts', None) or []:
            inline_data = getattr(part, 'inline_data', None)
            image = _validated_image(
                getattr(inline_data, 'data', None),
                getattr(inline_data, 'mime_type', None),
                max_bytes=max_bytes,
                provider='Google',
            )
            if image is not None:
                return image
    raise ImageProviderError('Google returned no image data')


def _aspect_ratio(size: str) -> str:
    from math import gcd

    try:
        width_text, height_text = size.split('x', maxsplit=1)
        width = int(width_text)
        height = int(height_text)
    except (ValueError, TypeError) as exc:
        raise ImageProviderError('Google image size is invalid') from exc
    if width < 1 or height < 1:
        raise ImageProviderError('Google image size is invalid')
    ratios = {
        (1, 1): '1:1',
        (2, 3): '2:3',
        (3, 2): '3:2',
        (3, 4): '3:4',
        (4, 3): '4:3',
        (4, 5): '4:5',
        (5, 4): '5:4',
        (9, 16): '9:16',
        (16, 9): '16:9',
        (21, 9): '21:9',
    }
    divisor = gcd(width, height)
    ratio = (width // divisor, height // divisor)
    if ratio not in ratios:
        raise ImageProviderError('Google image size aspect ratio is unsupported')
    return ratios[ratio]


def _image_size(quality: str | None) -> str:
    if quality in {'hd', 'high', '2k', '4k'}:
        return '2K'
    return '1K'


def _safe_google_error(error: Exception) -> str:
    message = str(error)
    for marker in ('https://', 'http://'):
        if marker in message:
            message = message.split(marker, maxsplit=1)[0].rstrip(' :')
    lowered = message.lower()
    if '400' in lowered or 'invalid_argument' in lowered:
        return 'request rejected (invalid argument)'
    if '401' in lowered or '403' in lowered or 'unauthenticated' in lowered or 'permission_denied' in lowered:
        return 'authentication or permission denied'
    if '404' in lowered or 'not_found' in lowered:
        return 'model or endpoint not found'
    return message[:200] or 'provider request failed'


def _is_unsupported_error(message: str) -> bool:
    lowered = message.lower()
    return any(marker in lowered for marker in ('not found', 'unsupported', 'not supported'))


def _validated_image(
    content: object,
    mime_type: object,
    *,
    max_bytes: int,
    provider: str,
) -> GeneratedImage | None:
    if content is None or mime_type is None:
        return None
    if not isinstance(content, bytes) or not isinstance(mime_type, str):
        raise ImageProviderError(f'{provider} returned an invalid image block')
    if mime_type not in {'image/png', 'image/jpeg', 'image/webp'}:
        raise ImageProviderError(f'{provider} returned an unsupported image format')
    if not content or len(content) > max_bytes:
        raise ImageProviderError(f'{provider} returned an oversized image')
    return GeneratedImage(content=content, mime_type=mime_type)


__all__ = ['GoogleImageProvider']
