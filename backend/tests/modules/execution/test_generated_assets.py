"""生成图片资产服务和工具测试。"""

from datetime import datetime
from datetime import timezone
from types import SimpleNamespace
from unittest.mock import patch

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
async def test_generated_asset_filename_uses_utc_timestamp_and_sequence() -> None:
    storage = FakeStorage()
    service = GeneratedAssetService(storage)
    fixed_time = datetime(2026, 11, 25, 12, 30, 10, tzinfo=timezone.utc)

    with patch(
        'boagent.modules.execution.application.generated_asset_service.now',
        return_value=fixed_time,
    ):
        first = await service.acreate_image(
            owner_id='user.1',
            agent_id='agent.1',
            content=_PNG,
            mime_type='image/png',
        )
        second = await service.acreate_image(
            owner_id='user.1',
            agent_id='agent.1',
            content=_PNG,
            mime_type='image/png',
        )

    assert first.filename == 'image-2026-11-25_12-30-10-001.png'
    assert second.filename == 'image-2026-11-25_12-30-10-002.png'


@pytest.mark.asyncio
async def test_generated_asset_filename_resets_sequence_for_new_second() -> None:
    storage = FakeStorage()
    service = GeneratedAssetService(storage)

    with patch(
        'boagent.modules.execution.application.generated_asset_service.now',
        side_effect=(
            datetime(2026, 11, 25, 12, 30, 10, 999000, tzinfo=timezone.utc),
            datetime(2026, 11, 25, 12, 30, 11, tzinfo=timezone.utc),
        ),
    ):
        first = await service.acreate_image(
            owner_id='user.1',
            agent_id='agent.1',
            content=_PNG,
            mime_type='image/png',
        )
        second = await service.acreate_image(
            owner_id='user.1',
            agent_id='agent.1',
            content=_PNG,
            mime_type='image/png',
        )

    assert first.filename.endswith('-001.png')
    assert second.filename == 'image-2026-11-25_12-30-11-001.png'


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ('mime_type', 'extension'),
    [('image/png', 'png'), ('image/jpeg', 'jpg'), ('image/webp', 'webp')],
)
async def test_generated_asset_filename_uses_image_format_extension(
    mime_type: str,
    extension: str,
) -> None:
    storage = FakeStorage()
    service = GeneratedAssetService(storage)

    with patch(
        'boagent.modules.execution.application.generated_asset_service.now',
        return_value=datetime(2026, 11, 25, 12, 30, 10, tzinfo=timezone.utc),
    ), patch(
        'boagent.modules.execution.application.generated_asset_service.validate_attachment',
        side_effect=lambda filename, content: SimpleNamespace(
            filename=filename,
            mime_type=mime_type,
            content=content,
            size=len(content),
        ),
    ):
        asset = await service.acreate_image(
            owner_id='user.1',
            agent_id='agent.1',
            content=_PNG,
            mime_type=mime_type,
        )

    assert asset.filename == f'image-2026-11-25_12-30-10-001.{extension}'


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
