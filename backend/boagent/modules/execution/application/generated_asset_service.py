"""模型生成图片资产服务。"""

from dataclasses import dataclass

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
        }


class GeneratedAssetService:
    """将模型生成图片保存为私有独立资产。"""

    def __init__(self, storage: S3Client) -> None:
        self._storage = storage

    async def acreate_image(
        self,
        *,
        owner_id: str,
        agent_id: str,
        content: bytes,
        mime_type: str,
    ) -> GeneratedAssetMetadata:
        """校验并写入生成图片。"""
        filename = {
            'image/png': 'generated.png',
            'image/jpeg': 'generated.jpg',
            'image/webp': 'generated.webp',
        }.get(mime_type)
        if filename is None:
            raise ValueError('generated image format is unsupported')
        validated = validate_attachment(filename, content)
        asset_id = new_id('asset')
        extension = filename.rsplit('.', 1)[-1]
        object_key = build_generated_image_object_key(asset_id, extension)
        await self._storage.aput(object_key, validated.content, validated.mime_type)
        return GeneratedAssetMetadata(
            asset_id=asset_id,
            asset_type=GeneratedAssetType.IMAGE,
            source='image_generation',
            owner_id=owner_id,
            agent_id=agent_id,
            filename=validated.filename,
            mime_type=validated.mime_type,
            size=validated.size,
            object_key=object_key,
        )


__all__ = ['GeneratedAssetMetadata', 'GeneratedAssetService']
