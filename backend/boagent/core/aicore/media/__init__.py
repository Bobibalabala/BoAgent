"""AICore 多媒体 provider-neutral 能力。"""

from boagent.core.aicore.media.image.factory import create_image_provider
from boagent.core.aicore.media.image.types import GeneratedImage
from boagent.core.aicore.media.image.types import ImageProvider
from boagent.core.aicore.media.image.types import ImageProviderError
from boagent.core.aicore.media.image.types import ImageProviderUnsupportedError

__all__ = [
    'GeneratedImage',
    'ImageProvider',
    'ImageProviderError',
    'ImageProviderUnsupportedError',
    'create_image_provider',
]
