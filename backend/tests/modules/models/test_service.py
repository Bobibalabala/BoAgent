"""模型应用服务测试。"""

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker

from boagent.core.http.exceptions import ConflictError
from boagent.core.http.exceptions import NotFoundError
from boagent.core.security.crypto import decrypt
from boagent.modules.models.application.service import ModelService
from boagent.modules.models.infrastructure.orm import ModelORM


@pytest.mark.asyncio
async def test_create_encrypts_api_key_and_defaults_disabled(
    async_session_factory: async_sessionmaker,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def fake_probe(_self, model: ModelORM) -> None:
        model.probe_status = 'succeeded'
        model.probe_result = {
            'text': {'status': 'supported', 'supported': True},
            'vision': {'status': 'unsupported', 'supported': False},
        }

    monkeypatch.setattr(ModelService, '_aprobe', fake_probe)
    async with async_session_factory() as session:
        model = await ModelService(session).acreate(
            provider='openai_compatible',
            model_kind='chat',
            base_url='https://example.com/v1',
            model_name='model-a',
            model_alias='Model A',
            description=None,
            api_key='secret-value',
            tags=[' vision ', 'vision'],
        )
        await session.commit()
    assert model.enabled == 0
    assert model.api_key_ciphertext != 'secret-value'
    assert decrypt(model.api_key_ciphertext) == 'secret-value'
    assert model.tags == ['vision']


@pytest.mark.asyncio
async def test_duplicate_reuses_ciphertext_and_resets_lifecycle(
    async_session_factory: async_sessionmaker,
) -> None:
    async with async_session_factory() as session:
        source = _stored_model()
        source.enabled = 1
        session.add(source)
        await session.commit()
        duplicate = await ModelService(session).aduplicate(
            source.model_id,
            model_name='model-b',
        )
        await session.commit()

    assert duplicate.model_id != source.model_id
    assert duplicate.model_name == 'model-b'
    assert duplicate.api_key_ciphertext == source.api_key_ciphertext
    assert duplicate.enabled == 0
    assert duplicate.probe_status == 'unknown'
    assert duplicate.probe_result is None
    assert duplicate.last_probe_at is None
    assert duplicate.last_probe_error is None
    assert duplicate.confirmed_capabilities == {'operations': []}
    assert duplicate.deleted_at is None


@pytest.mark.asyncio
async def test_duplicate_rejects_soft_deleted_source(
    async_session_factory: async_sessionmaker,
) -> None:
    async with async_session_factory() as session:
        source = _stored_model()
        source.deleted_at = 10
        session.add(source)
        await session.commit()
        with pytest.raises(NotFoundError) as error:
            await ModelService(session).aduplicate(source.model_id, model_name='model-b')
    assert error.value.code == 40401
@pytest.mark.asyncio
async def test_update_without_api_key_keeps_ciphertext(
    async_session_factory: async_sessionmaker,
) -> None:
    async with async_session_factory() as session:
        model = _stored_model()
        session.add(model)
        await session.commit()
        original = model.api_key_ciphertext
        await ModelService(session).aupdate(model.model_id, model_alias='Renamed')
    assert model.api_key_ciphertext == original


@pytest.mark.asyncio
async def test_enable_does_not_require_confirmed_capability(
    async_session_factory: async_sessionmaker,
) -> None:
    async with async_session_factory() as session:
        model = _stored_model()
        model.confirmed_capabilities = {'operations': []}
        session.add(model)
        await session.commit()
        await ModelService(session).aset_enabled(model.model_id, True)
    assert model.enabled == 1


@pytest.mark.asyncio
async def test_confirm_updates_admin_capabilities(
    async_session_factory: async_sessionmaker,
) -> None:
    async with async_session_factory() as session:
        model = _stored_model()
        model.probe_result['vision'] = {'status': 'supported', 'supported': True}
        session.add(model)
        await session.commit()
        await ModelService(session).aconfirm(
            model.model_id,
            [
                {
                    'name': 'chat',
                    'input_modalities': ['text', 'image'],
                    'output_modalities': ['text'],
                }
            ],
            'user.admin',
            None,
        )
        assert model.confirmed_capabilities['operations'][0]['input_modalities'] == [
            'text',
            'image',
        ]

@pytest.mark.asyncio
async def test_confirm_rejects_unprobed_image_generation(
    async_session_factory: async_sessionmaker,
) -> None:
    async with async_session_factory() as session:
        model = _stored_model()
        session.add(model)
        await session.commit()
        with pytest.raises(ConflictError) as error:
            await ModelService(session).aconfirm(
                model.model_id,
                [
                    {
                        'name': 'image_generation',
                        'input_modalities': ['text'],
                        'output_modalities': ['image'],
                    }
                ],
                'user.admin',
                None,
            )
    assert error.value.code == 40902


def _stored_model() -> ModelORM:
    from boagent.core.security.crypto import encrypt

    return ModelORM(
        model_id='model.saved',
        provider='openai_compatible',
        model_kind='chat',
        base_url='https://example.com/v1',
        model_name='model-a',
        model_alias='Model A',
        api_key_ciphertext=encrypt('secret'),
        enabled=0,
        tags=[],
        probe_status='succeeded',
        probe_result={
            'text': {'status': 'supported', 'supported': True},
            'vision': {'status': 'unsupported', 'supported': False},
        },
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
