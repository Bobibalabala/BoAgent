"""带会话上下文的图片生成 Agent 工具。"""

from collections.abc import Awaitable
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel
from pydantic import Field

from boagent.core.aicore.media.image.types import ImageProvider
from boagent.core.aicore.tool.base import BaseAgentTool
from boagent.core.infra.storage import S3Client
from boagent.modules.execution.application.generated_asset_service import GeneratedAssetService


@dataclass(frozen=True, slots=True)
class ImageGenerationContext:
    """为一次 Agent 执行提供生成资产归属和存储边界。"""

    owner_id: str
    agent_id: str
    storage: S3Client
    register_asset: Callable[[dict[str, str | int]], None]


@dataclass(frozen=True, slots=True)
class EditableImage:
    """由执行层验证后的图片编辑输入。"""

    content: bytes
    mime_type: str


@dataclass(frozen=True, slots=True)
class ImageEditingContext:
    """为图片编辑工具提供受控的历史图片解析能力。"""

    resolve_image: Callable[[str], Awaitable[EditableImage]]
    storage: S3Client
    owner_id: str
    agent_id: str
    register_asset: Callable[[dict[str, str | int]], None]


class ImageGenerationInput(BaseModel):
    """平台生图工具参数。"""

    prompt: str = Field(
        min_length=1,
        max_length=10_000,
        description='要生成的图片内容描述。',
    )
    size: str | None = Field(
        default=None,
        pattern=r'^\d{2,5}x\d{2,5}$',
        description='图片尺寸，例如 1024x1024。',
    )
    quality: str | None = Field(
        default=None,
        max_length=32,
        description='图片质量选项，例如 standard 或 hd。',
    )


class ImageEditingInput(BaseModel):
    """平台图片编辑工具参数。"""

    prompt: str = Field(
        min_length=1,
        max_length=10_000,
        description='图片修改要求。',
    )
    source_image_id: str = Field(
        min_length=1,
        max_length=255,
        description='历史上下文中可用的图片 file_id 或 asset_id。',
    )
    size: str | None = Field(
        default=None,
        pattern=r'^\d{2,5}x\d{2,5}$',
        description='图片尺寸，例如 1024x1024。',
    )
    quality: str | None = Field(
        default=None,
        max_length=32,
        description='图片质量选项，例如 standard 或 hd。',
    )


class ScopedImageEditingTool(BaseAgentTool):
    """解析受控历史图片并调用图片编辑 provider。"""

    tool_id = 'builtin.image_editing'
    name = 'image_editing'
    description = (
        '根据编辑要求修改会话历史中的一张图片。只能使用历史中已提供的 file_id 或 asset_id，'
        '无法确定目标时先向用户澄清。'
    )
    args_schema = ImageEditingInput
    return_direct = False

    def __init__(
        self,
        *,
        adapter: ImageProvider,
        context: ImageEditingContext,
        asset_service: GeneratedAssetService | None = None,
    ) -> None:
        self._adapter = adapter
        self._context = context
        self._asset_service = asset_service or GeneratedAssetService(context.storage)

    async def arun(
        self,
        *,
        prompt: str,
        source_image_id: str,
        size: str | None = None,
        quality: str | None = None,
    ) -> dict[str, Any]:
        """编辑历史图片、保存新资产并返回安全 image block。"""
        source = await self._context.resolve_image(source_image_id)
        image = await self._adapter.aedit(
            source.content,
            source.mime_type,
            prompt,
            size=size,
            quality=quality,
        )
        metadata = await self._asset_service.acreate_image(
            owner_id=self._context.owner_id,
            agent_id=self._context.agent_id,
            content=image.content,
            mime_type=image.mime_type,
            source='image_editing',
            source_asset_id=source_image_id,
        )
        self._context.register_asset(metadata.asset_dict(block_index=0))
        return metadata.block()


class ScopedImageGenerationTool(BaseAgentTool):
    """调用生图模型并将结果写入当前会话资产。"""

    tool_id = 'builtin.image_generation'
    name = 'image_generation'
    description = '根据文本提示生成一张图片，并返回当前会话中的图片资产引用。'
    args_schema = ImageGenerationInput
    return_direct = False

    def __init__(
        self,
        *,
        adapter: ImageProvider,
        storage: S3Client,
        owner_id: str,
        agent_id: str,
        register_asset: Callable[[dict[str, str | int]], None],
        asset_service: GeneratedAssetService | None = None,
    ) -> None:
        self._owner_id = owner_id
        self._agent_id = agent_id
        self._asset_service = asset_service or GeneratedAssetService(storage)
        self._register_asset = register_asset
        self._adapter = adapter

    async def arun(
        self,
        *,
        prompt: str,
        size: str | None = None,
        quality: str | None = None,
    ) -> dict[str, Any]:
        """生成图片、写入资产并返回安全 image block。"""
        image = await self._adapter.agenerate(prompt, size=size, quality=quality)
        metadata = await self._asset_service.acreate_image(
            owner_id=self._owner_id,
            agent_id=self._agent_id,
            content=image.content,
            mime_type=image.mime_type,
        )
        self._register_asset(metadata.asset_dict(block_index=0))
        return metadata.block()


__all__ = [
    'EditableImage',
    'ImageEditingContext',
    'ImageEditingInput',
    'ImageGenerationContext',
    'ImageGenerationInput',
    'ScopedImageEditingTool',
    'ScopedImageGenerationTool',
]
