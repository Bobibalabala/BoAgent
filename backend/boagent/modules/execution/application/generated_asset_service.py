"""模型生成图片资产服务。"""

from dataclasses import dataclass
from datetime import datetime

from boagent.core.common.clock import now
from boagent.core.common.ids import new_id
from boagent.core.infra.storage import S3Client
from boagent.modules.execution.domain.generated_assets import GeneratedAssetType
from boagent.modules.execution.domain.generated_assets import build_generated_image_object_key
from boagent.modules.attachments.domain.validator import validate_attachment


@dataclass(frozen=True, slots=True)
class GeneratedAssetMetadata:
    """可写入 Turn assets 的生成图片元数据。"""

    asset_id: str
    asset_type: GeneratedAssetType
    source: str
    owner_id: str
    agent_id: str
    filename: str
    mime_type: str
    size: int
    object_key: str
    source_asset_id: str | None = None

    def block(self) -> dict[str, str]:
        """返回不暴露 object key 的答案 block。"""
        return {
            'type': 'image',
            'asset_id': self.asset_id,
            'filename': self.filename,
            'mime_type': self.mime_type,
        }

    def asset_dict(self, *, block_index: int) -> dict[str, str | int]:
        """返回 Turn assets 内部记录。"""
        return {
            'asset_id': self.asset_id,
            'type': self.asset_type.value,
            'source': self.source,
            'owner_id': self.owner_id,
            'agent_id': self.agent_id,
            'filename': self.filename,
            'mime_type': self.mime_type,
            'size': self.size,
            'object_key': self.object_key,
            'block_index': block_index,
            **({'source_asset_id': self.source_asset_id} if self.source_asset_id else {}),
        }


class GeneratedAssetService:
    """将模型生成图片保存为私有独立资产。"""

    def __init__(self, storage: S3Client) -> None:
        self._storage = storage
        self._last_filename_second: datetime | None = None
        self._filename_sequence = 0

    def _next_filename(self, extension: str) -> str:
        """为当前 UTC 秒分配递增的图片文件名。"""
        current_second = now().replace(microsecond=0)
        if current_second != self._last_filename_second:
            self._last_filename_second = current_second
            self._filename_sequence = 1
        else:
            self._filename_sequence += 1
        timestamp = current_second.strftime('%Y-%m-%d_%H-%M-%S')
        return f'image-{timestamp}-{self._filename_sequence:03d}.{extension}'

    async def acreate_image(
        self,
        *,
        owner_id: str,
        agent_id: str,
        content: bytes,
        mime_type: str,
        source: str = 'image_generation',
        source_asset_id: str | None = None,
    ) -> GeneratedAssetMetadata:
        """校验并写入生成或编辑图片。"""
        extension = {
            'image/png': 'png',
            'image/jpeg': 'jpg',
            'image/webp': 'webp',
        }.get(mime_type)
        if extension is None:
            raise ValueError('generated image format is unsupported')
        filename = self._next_filename(extension)
        validated = validate_attachment(filename, content)
        asset_id = new_id('asset')
        object_key = build_generated_image_object_key(asset_id, extension)
        await self._storage.aput(object_key, validated.content, validated.mime_type)
        return GeneratedAssetMetadata(
            asset_id=asset_id,
            asset_type=GeneratedAssetType.IMAGE,
            source=source,
            source_asset_id=source_asset_id,
            owner_id=owner_id,
            agent_id=agent_id,
            filename=validated.filename,
            mime_type=validated.mime_type,
            size=validated.size,
            object_key=object_key,
        )


__all__ = ['GeneratedAssetMetadata', 'GeneratedAssetService']
