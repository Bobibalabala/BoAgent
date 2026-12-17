"""根据模型管理 provider 创建图片适配器。"""

from boagent.core.aicore.media.image.providers.google import GoogleImageProvider
from boagent.core.aicore.media.image.providers.openai import OpenAIImageProvider
from boagent.core.aicore.media.image.providers.openai_compatible import OpenAICompatibleImageProvider
from boagent.core.aicore.media.image.providers.xai import XaiImageProvider
from boagent.core.aicore.media.image.types import ImageProvider
from boagent.core.aicore.media.image.types import ImageProviderError


def create_image_provider(
    *,
    provider: str,
    model_name: str,
    api_key: str | None,
    base_url: str | None,
    timeout: float,
) -> ImageProvider:
    """Create an image adapter from a model-management record.

    :param provider: Provider identifier stored in model management.
    :param model_name: Image model name stored in model management.
    :param api_key: Decrypted API key from the model-management record.
    :param base_url: Optional custom endpoint from the model-management record.
    :param timeout: Request timeout in seconds.
    """
    if provider == 'openai':
        return OpenAIImageProvider(
            model_name=model_name,
            api_key=api_key,
            base_url=base_url,
            timeout=timeout,
        )
    if provider == 'openai_compatible':
        if not base_url:
            raise ImageProviderError('image provider base URL is required')
        return OpenAICompatibleImageProvider(
            model_name=model_name,
            api_key=api_key,
            base_url=base_url,
            timeout=timeout,
        )
    if provider == 'google':
        if not api_key:
            raise ImageProviderError('Google image API key is required')
        return GoogleImageProvider(
            model_name=model_name,
            api_key=api_key,
            base_url=base_url,
            timeout=timeout,
        )
    if provider == 'xai':
        if not base_url:
            raise ImageProviderError('xAI image provider base URL is required')
        return XaiImageProvider(
            model_name=model_name,
            api_key=api_key,
            base_url=base_url,
            timeout=timeout,
        )
    raise ImageProviderError('image provider is unsupported')


__all__ = ['create_image_provider']
