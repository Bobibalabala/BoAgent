"""模型公开能力测试。"""

from sqlalchemy.ext.asyncio import async_sessionmaker
import pytest

from boagent.modules.models.infrastructure.orm import ModelORM
from boagent.modules.models.public import PublicModelsCapability


@pytest.mark.asyncio
async def test_public_capability_rechecks_enabled_state(
    async_session_factory: async_sessionmaker,
) -> None:
    async with async_session_factory() as session:
        model = _model(enabled=1)
        session.add(model)
        await session.commit()
        assert await PublicModelsCapability.ais_usable(session, model.model_id)
        model.enabled = 0
        await session.flush()
        assert not await PublicModelsCapability.ais_usable(session, model.model_id)


@pytest.mark.asyncio
async def test_public_capability_requires_confirmed_vision(
    async_session_factory: async_sessionmaker,
) -> None:
    async with async_session_factory() as session:
        model = _model(enabled=1)
        session.add(model)
        await session.commit()
        assert not await PublicModelsCapability.ais_usable(
            session,
            model.model_id,
            input_modalities=('text', 'image'),
        )


def _model(*, enabled: int) -> ModelORM:
    return ModelORM(
        model_id='model.public',
        provider='openai_compatible',
        model_kind='chat',
        base_url='https://example.com/v1',
        model_name='model-a',
        model_alias='Model A',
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
    )
