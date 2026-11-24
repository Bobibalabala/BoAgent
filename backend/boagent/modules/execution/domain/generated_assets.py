"""模型生成图片资产的私有存储规则。"""

from enum import StrEnum


class GeneratedAssetType(StrEnum):
    """生成资产类型。"""

    IMAGE = 'image'


def build_generated_image_object_key(asset_id: str, extension: str) -> str:
    """构造生成图片对象 key。"""
    if not asset_id or '/' in asset_id or not extension or extension.startswith('.'):
        raise ValueError('invalid generated asset identity')
    return f'boagent/images/{asset_id}.{extension}'


__all__ = ['GeneratedAssetType', 'build_generated_image_object_key']
