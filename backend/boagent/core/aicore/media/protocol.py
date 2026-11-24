"""AICore 多媒体 provider 协议。"""

from typing import Protocol

from boagent.core.aicore.media.types import GeneratedMedia


class ImageGenerationProvider(Protocol):
    """定义同步图片生成 provider 的最小异步协议。"""

    async def agenerate(
        self,
        prompt: str,
        *,
        size: str | None = None,
        quality: str | None = None,
    ) -> GeneratedMedia:
        """根据提示词生成一张图片。"""


__all__ = ['ImageGenerationProvider']
