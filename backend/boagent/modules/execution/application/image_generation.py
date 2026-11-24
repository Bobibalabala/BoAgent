"""带会话上下文的图片生成 Agent 工具。"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel
from pydantic import Field

from boagent.core.aicore.media.image_generation import OpenAICompatibleImageGeneration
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


class ScopedImageGenerationTool(BaseAgentTool):
    """调用生图模型并将结果写入当前会话附件。"""

    tool_id = 'builtin.image_generation'
    name = 'image_generation'
    description = '根据文本提示生成一张图片，并返回当前会话中的图片附件引用。'
    args_schema = ImageGenerationInput
    return_direct = False

    def __init__(
        self,
        *,
        adapter: OpenAICompatibleImageGeneration,
        storage: S3Client,
        owner_id: str,
        agent_id: str,
        register_asset: Callable[[dict[str, str | int]], None],
        asset_service: GeneratedAssetService | None = None,
    ) -> None:
        self._adapter = adapter
        self._storage = storage
        self._owner_id = owner_id
        self._agent_id = agent_id
        self._asset_service = asset_service or GeneratedAssetService(storage)
        self._register_asset = register_asset

    async def arun(
        self,
        *,
        prompt: str,
        size: str | None = None,
        quality: str | None = None,
    ) -> dict[str, Any]:
        """生成图片、写入附件并返回安全 image block。"""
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
    'ImageGenerationContext',
    'ImageGenerationInput',
    'ScopedImageGenerationTool',
]
