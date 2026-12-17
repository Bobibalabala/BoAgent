"""AICore 图片 provider 协议与规范化结果类型。"""

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class GeneratedImage:
    """表示图片 provider 返回的规范化栅格图片。"""

    content: bytes
    mime_type: str


class ImageProviderError(Exception):
    """表示图片 provider 操作的安全失败。"""


class ImageProviderUnsupportedError(ImageProviderError):
    """表示 provider 明确不支持请求的图片操作。"""


class ImageProvider(Protocol):
    """通过统一接口生成和编辑图片。"""

    async def agenerate(
        self,
        prompt: str,
        *,
        size: str | None = None,
        quality: str | None = None,
    ) -> GeneratedImage:
        """从文字提示生成一张图片。"""

    async def aedit(
        self,
        image: bytes,
        image_mime_type: str,
        prompt: str,
        *,
        size: str | None = None,
        quality: str | None = None,
    ) -> GeneratedImage:
        """根据文字提示编辑一张源图片。"""

    async def aclose(self) -> None:
        """关闭 provider 自己持有的客户端。"""


__all__ = [
    'GeneratedImage',
    'ImageProvider',
    'ImageProviderError',
    'ImageProviderUnsupportedError',
]
