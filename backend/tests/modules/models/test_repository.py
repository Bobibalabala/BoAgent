"""模型仓储查询测试。"""

from sqlalchemy.ext.asyncio import async_sessionmaker
import pytest

from boagent.modules.models.infrastructure.orm import ModelORM
from boagent.modules.models.infrastructure.repo import ModelRepository


@pytest.mark.asyncio
async def test_public_list_filters_disabled_and_deleted(
    async_session_factory: async_sessionmaker,
) -> None:
    async with async_session_factory() as session:
        session.add_all(
            [
                _model('model.visible', enabled=1),
                _model('model.disabled', enabled=0),
                _model('model.deleted', enabled=1, deleted_at=2),
            ]
        )
        await session.commit()
        models = await ModelRepository(session).alist_public()
    assert [model.model_id for model in models] == ['model.visible']


@pytest.mark.asyncio
async def test_public_list_filters_confirmed_vision(
    async_session_factory: async_sessionmaker,
) -> None:
    async with async_session_factory() as session:
        vision = _model('model.vision', enabled=1)
        vision.confirmed_capabilities = {
            'operations': [
                {
                    'name': 'chat',
                    'input_modalities': ['text', 'image'],
                    'output_modalities': ['text'],
                }
            ]
        }
        session.add_all([vision, _model('model.text', enabled=1)])
        await session.commit()
        models = await ModelRepository(session).alist_public(vision=True)
    assert [model.model_id for model in models] == ['model.vision']


def _model(
    model_id: str,
    *,
    enabled: int,
    deleted_at: int | None = None,
) -> ModelORM:
    return ModelORM(
        model_id=model_id,
        provider='openai_compatible',
        model_kind='chat',
        base_url='https://example.com/v1',
        model_name=model_id,
        model_alias=model_id,
        enabled=enabled,
        tags=[],
        probe_status='succeeded',
        confirmed_capabilities={
            'operations': [
                {
                    'name': 'chat',
                    'input_modalities': ['text'],
                    'output_modalities': ['text'],
                }
            ]
        },
        created_at=1,
        updated_at=1,
        deleted_at=deleted_at,
    )
