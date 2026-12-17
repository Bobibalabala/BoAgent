"""Provider-specific image adapters."""

from boagent.core.aicore.media.image.providers.google import GoogleImageProvider
from boagent.core.aicore.media.image.providers.openai import OpenAIImageProvider
from boagent.core.aicore.media.image.providers.openai_compatible import OpenAICompatibleImageProvider
from boagent.core.aicore.media.image.providers.xai import XaiImageProvider

__all__ = [
    'GoogleImageProvider',
    'OpenAIImageProvider',
    'OpenAICompatibleImageProvider',
    'XaiImageProvider',
]
