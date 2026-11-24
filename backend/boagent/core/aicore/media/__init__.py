"""AICore 多媒体适配器。"""

from boagent.core.aicore.media.image_generation import GeneratedImage
from boagent.core.aicore.media.image_generation import ImageGenerationError
from boagent.core.aicore.media.image_generation import ImageGenerationUnsupportedError
from boagent.core.aicore.media.image_generation import OpenAICompatibleImageGeneration
from boagent.core.aicore.media.protocol import ImageGenerationProvider
from boagent.core.aicore.media.types import GeneratedMedia

__all__ = [
    'GeneratedImage',
    'GeneratedMedia',
    'ImageGenerationError',
    'ImageGenerationProvider',
    'ImageGenerationUnsupportedError',
    'OpenAICompatibleImageGeneration',
]
