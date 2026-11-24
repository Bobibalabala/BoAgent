"""生成图片资产服务和工具测试。"""

from types import SimpleNamespace

import pytest

from boagent.modules.execution.application.generated_asset_service import GeneratedAssetService
from boagent.modules.execution.application.image_generation import ScopedImageGenerationTool


_PNG = (
    b'\x89PNG\r\n\x1a\n'
    b'\x00\x00\x00\x0dIHDR\x00\x00\x00\x01\x00\x00\x00\x01'
    b'\x08\x04\x00\x00\x00\xb5\x1c\x0c\x02'
    b'\x00\x00\x00\x00IEND\xaeB`\x82'
)


class FakeStorage:
    def __init__(self) -> None:
        self.objects: dict[str, bytes] = {}

    async def aput(self, key: str, data: bytes, _content_type: str) -> None:
        self.objects[key] = data


class FakeAdapter:
    async def agenerate(self, _prompt: str, *, size=None, quality=None):
        return SimpleNamespace(content=_PNG, mime_type='image/png')


@pytest.mark.asyncio
async def test_generated_asset_service_writes_private_image_prefix() -> None:
    storage = FakeStorage()
    asset = await GeneratedAssetService(storage).acreate_image(
        owner_id='user.1',
        agent_id='agent.1',
        content=_PNG,
        mime_type='image/png',
    )

    assert asset.object_key.startswith('boagent/images/')
    assert asset.asset_dict(block_index=0)['object_key'] == asset.object_key
    assert storage.objects[asset.object_key] == _PNG


@pytest.mark.asyncio
async def test_image_tool_returns_asset_id_without_object_key() -> None:
    storage = FakeStorage()
    registered: list[dict[str, str | int]] = []
    tool = ScopedImageGenerationTool(
        adapter=FakeAdapter(),
        storage=storage,
        owner_id='user.1',
        agent_id='agent.1',
        register_asset=registered.append,
    )

    block = await tool.arun(prompt='a blue square')

    assert block['type'] == 'image'
    assert block['asset_id']
    assert 'object_key' not in block
    assert registered[0]['asset_id'] == block['asset_id']
    assert 'boagent/images/' in str(registered[0]['object_key'])
