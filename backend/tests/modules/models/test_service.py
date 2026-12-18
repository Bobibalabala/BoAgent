"""模型应用服务测试。"""

from io import BytesIO

import pytest
from PIL import Image
from sqlalchemy.ext.asyncio import async_sessionmaker

from boagent.core.aicore.media.image.types import GeneratedImage
from boagent.core.http.exceptions import ConflictError
from boagent.core.http.exceptions import NotFoundError
from boagent.core.security.crypto import decrypt
from boagent.modules.models.application import service as service_module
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
async def test_probe_persists_supported_and_unsupported_capabilities(
    async_session_factory: async_sessionmaker,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def fake_probe(_self: ModelService, model: ModelORM) -> None:
        model.probe_status = 'partial'
        model.probe_result = {
            'text': {'status': 'supported', 'supported': True},
            'vision': {'status': 'skipped', 'supported': None},
            'image_generation': {'status': 'unsupported', 'supported': False},
            'image_editing': {'status': 'error', 'supported': None},
        }

    monkeypatch.setattr(ModelService, '_aprobe', fake_probe)
    async with async_session_factory() as session:
        model = _stored_model()
        model.confirmed_capabilities = {'operations': []}
        session.add(model)
        await session.commit()
        result = await ModelService(session).aprobe(model.model_id)
        await session.commit()
        assert result.confirmed_capabilities['operations'] == [{
            'name': 'chat',
            'input_modalities': ['text'],
            'output_modalities': ['text'],
        }]

    async with async_session_factory() as session:
        persisted = await ModelService(session).aget(model.model_id)
        assert persisted.probe_result['image_generation']['supported'] is False
        assert persisted.confirmed_capabilities['operations'][0]['name'] == 'chat'
@pytest.mark.asyncio
async def test_google_image_provider_is_created_from_model_record(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from boagent.modules.models.application import service as model_service_module

    captured: dict[str, object] = {}

    def fake_factory(**kwargs: object) -> object:
        captured.update(kwargs)
        return object()

    monkeypatch.setattr(model_service_module, 'create_image_provider', fake_factory)
    model = _stored_model()
    model.provider = 'google'
    model.model_kind = 'image'
    model.base_url = 'https://gemini-proxy.example/v1beta'
    model.model_name = 'gemini-3.1-flash-image-preview'

    adapter = model_service_module.create_image_provider(
        provider=model.provider,
        model_name=model.model_name,
        api_key='api-key',
        base_url=model.base_url,
        timeout=45,
    )

    assert adapter is not None
    assert captured == {
        'provider': 'google',
        'model_name': 'gemini-3.1-flash-image-preview',
        'api_key': 'api-key',
        'base_url': 'https://gemini-proxy.example/v1beta',
        'timeout': 45,
    }


@pytest.mark.asyncio
async def test_google_image_model_probe_uses_provider_factory(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from boagent.modules.models.application import service as model_service_module

    calls: list[dict[str, object]] = []

    class FakeProvider:
        def __init__(self, config: dict[str, object]) -> None:
            self.config = config

        async def agenerate(self, prompt: str, **kwargs: object) -> object:
            calls.append({'operation': 'image_generation', 'config': self.config, 'prompt': prompt})
            return object()

        async def aedit(self, *args: object, **kwargs: object) -> GeneratedImage:
            calls.append({'operation': 'image_editing', 'config': self.config, 'args': args})
            output = BytesIO()
            Image.new('RGB', (512, 512), color='black').save(output, format='PNG')
            return GeneratedImage(content=output.getvalue(), mime_type='image/png')

        async def aclose(self) -> None:
            return None

    def fake_factory(**kwargs: object) -> FakeProvider:
        return FakeProvider(kwargs)

    monkeypatch.setattr(model_service_module, 'create_image_provider', fake_factory)
    model = _stored_model()
    model.provider = 'google'
    model.model_kind = 'image'
    model.model_name = 'gemini-3.1-flash-image-preview'
    model.base_url = 'https://gemini-proxy.example/v1beta'
    generation = await ModelService(None)._probe_image_generation(model)  # type: ignore[arg-type]
    editing = await ModelService(None)._probe_image_editing(model)  # type: ignore[arg-type]

    assert generation['supported'] is True
    assert editing['supported'] is True
    assert [call['operation'] for call in calls] == ['image_generation', 'image_editing']
    assert all(call['config']['provider'] == 'google' for call in calls)
    assert all(call['config']['base_url'] == model.base_url for call in calls)


@pytest.mark.asyncio
async def test_image_editing_probe_sends_512_white_png_and_black_prompt(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[tuple[bytes, str, str, dict[str, object]]] = []

    class Provider:
        async def agenerate(self, prompt: str, **kwargs: object) -> object:
            return object()

        async def aedit(
            self,
            image: bytes,
            image_mime_type: str,
            prompt: str,
            **kwargs: object,
        ) -> GeneratedImage:
            calls.append((image, image_mime_type, prompt, kwargs))
            output = BytesIO()
            Image.new('RGB', (512, 512), color='black').save(output, format='PNG')
            return GeneratedImage(content=output.getvalue(), mime_type='image/png')

        async def aclose(self) -> None:
            return None

    monkeypatch.setattr(service_module, 'create_image_provider', lambda **kwargs: Provider())
    result = await ModelService(None)._probe_image_editing(_stored_model())  # type: ignore[arg-type]

    assert result['supported'] is True
    image, mime_type, prompt, kwargs = calls[0]
    with Image.open(BytesIO(image)) as source:
        assert source.size == (512, 512)
        assert source.getpixel((0, 0)) == (255, 255, 255)
    assert mime_type == 'image/png'
    assert 'pure black' in prompt
    assert kwargs == {}


@pytest.mark.parametrize(
    ('color', 'size', 'expected_error'),
    [
        ('white', (512, 512), 'not materially darkened'),
    ],
)
@pytest.mark.asyncio
async def test_image_editing_probe_rejects_invalid_edit_result(
    monkeypatch: pytest.MonkeyPatch,
    color: str,
    size: tuple[int, int],
    expected_error: str,
) -> None:
    class Provider:
        async def agenerate(self, prompt: str, **kwargs: object) -> object:
            return object()

        async def aedit(self, *args: object, **kwargs: object) -> GeneratedImage:
            output = BytesIO()
            Image.new('RGB', size, color=color).save(output, format='PNG')
            return GeneratedImage(content=output.getvalue(), mime_type='image/png')

        async def aclose(self) -> None:
            return None

    monkeypatch.setattr(service_module, 'create_image_provider', lambda **kwargs: Provider())
    result = await ModelService(None)._probe_image_editing(_stored_model())  # type: ignore[arg-type]

    assert result['status'] == 'error'
    assert result['supported'] is None
    assert expected_error in result['error']


@pytest.mark.parametrize('size', [(256, 256), (1024, 1024)])
@pytest.mark.asyncio
async def test_image_editing_probe_accepts_provider_output_size(
    monkeypatch: pytest.MonkeyPatch,
    size: tuple[int, int],
) -> None:
    class Provider:
        async def agenerate(self, prompt: str, **kwargs: object) -> object:
            return object()

        async def aedit(self, *args: object, **kwargs: object) -> GeneratedImage:
            output = BytesIO()
            Image.new('RGB', size, color='black').save(output, format='PNG')
            return GeneratedImage(content=output.getvalue(), mime_type='image/png')

        async def aclose(self) -> None:
            return None

    monkeypatch.setattr(service_module, 'create_image_provider', lambda **kwargs: Provider())
    result = await ModelService(None)._probe_image_editing(_stored_model())  # type: ignore[arg-type]

    assert result['status'] == 'supported'
    assert result['supported'] is True


@pytest.mark.asyncio
async def test_image_editing_probe_closes_provider_after_validation_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    closed = False

    class Provider:
        async def agenerate(self, prompt: str, **kwargs: object) -> object:
            return object()

        async def aedit(self, *args: object, **kwargs: object) -> GeneratedImage:
            return GeneratedImage(content=b'not-an-image', mime_type='image/png')

        async def aclose(self) -> None:
            nonlocal closed
            closed = True

    monkeypatch.setattr(service_module, 'create_image_provider', lambda **kwargs: Provider())
    result = await ModelService(None)._probe_image_editing(_stored_model())  # type: ignore[arg-type]

    assert result['status'] == 'error'
    assert closed is True


@pytest.mark.asyncio
async def test_image_editing_probe_keeps_unsupported_semantics(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class Provider:
        async def agenerate(self, prompt: str, **kwargs: object) -> object:
            return object()

        async def aedit(self, *args: object, **kwargs: object) -> GeneratedImage:
            raise service_module.ImageProviderUnsupportedError('editing is unsupported')

        async def aclose(self) -> None:
            return None

    monkeypatch.setattr(service_module, 'create_image_provider', lambda **kwargs: Provider())
    result = await ModelService(None)._probe_image_editing(_stored_model())  # type: ignore[arg-type]

    assert result['status'] == 'unsupported'
    assert result['supported'] is False


@pytest.mark.asyncio
async def test_probe_image_generation_model_also_probes_editing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[str] = []

    async def fake_generation(_self: ModelService, _model: ModelORM) -> dict[str, object]:
        calls.append('generation')
        return {'status': 'supported', 'supported': True}

    async def fake_editing(_self: ModelService, _model: ModelORM) -> dict[str, object]:
        calls.append('editing')
        return {'status': 'supported', 'supported': True}

    monkeypatch.setattr(ModelService, '_probe_image_generation', fake_generation)
    monkeypatch.setattr(ModelService, '_probe_image_editing', fake_editing)
    model = _stored_model()
    model.model_kind = 'image'

    await ModelService(None)._aprobe(model)  # type: ignore[arg-type]

    assert calls == ['generation', 'editing']
    assert model.probe_result['image_generation']['supported'] is True
    assert model.probe_result['image_editing']['supported'] is True
@pytest.mark.asyncio
async def test_probe_image_generation_model_records_success_when_editing_fails(
    async_session_factory: async_sessionmaker,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def fake_generation(_self: ModelService, _model: ModelORM) -> dict[str, object]:
        return {'status': 'supported', 'supported': True, 'latency_ms': 5, 'error': None}

    async def fake_editing(_self: ModelService, _model: ModelORM) -> dict[str, object]:
        return {'status': 'error', 'supported': None, 'latency_ms': 7, 'error': 'HTTP 403'}

    monkeypatch.setattr(ModelService, '_probe_image_generation', fake_generation)
    monkeypatch.setattr(ModelService, '_probe_image_editing', fake_editing)
    async with async_session_factory() as session:
        model = _stored_model()
        model.model_kind = 'image'
        session.add(model)
        await session.commit()
        probed = await ModelService(session).aprobe(model.model_id)

    assert probed.probe_status == 'partial'
    assert probed.probe_result['image_generation']['supported'] is True
    assert probed.probe_result['image_editing']['status'] == 'error'
    assert probed.confirmed_capabilities['operations'] == [
        {
            'name': 'chat',
            'input_modalities': ['text'],
            'output_modalities': ['text'],
        },
        {
            'name': 'image_generation',
            'input_modalities': ['text'],
            'output_modalities': ['image'],
        },
    ]
@pytest.mark.asyncio
async def test_probe_error_removes_previously_confirmed_image_generation(
    async_session_factory: async_sessionmaker,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def fake_generation(_self: ModelService, _model: ModelORM) -> dict[str, object]:
        return {'status': 'error', 'supported': None, 'latency_ms': None, 'error': 'network error'}

    async def fake_editing(_self: ModelService, _model: ModelORM) -> dict[str, object]:
        return {'status': 'error', 'supported': None, 'latency_ms': None, 'error': 'network error'}

    monkeypatch.setattr(ModelService, '_probe_image_generation', fake_generation)
    monkeypatch.setattr(ModelService, '_probe_image_editing', fake_editing)
    async with async_session_factory() as session:
        model = _stored_model()
        model.model_kind = 'image'
        model.confirmed_capabilities = {
            'operations': [{
                'name': 'image_generation',
                'input_modalities': ['text'],
                'output_modalities': ['image'],
            }],
        }
        session.add(model)
        await session.commit()
        probed = await ModelService(session).aprobe(model.model_id)

    assert probed.probe_status == 'partial'
    assert probed.confirmed_capabilities['operations'] == []
@pytest.mark.asyncio
async def test_image_probe_clears_editing_capability_when_edit_probe_fails(
    async_session_factory: async_sessionmaker,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def fake_generation(_self: ModelService, _model: ModelORM) -> dict[str, object]:
        return {'status': 'supported', 'supported': True, 'latency_ms': 4, 'error': None}

    async def fake_editing(_self: ModelService, _model: ModelORM) -> dict[str, object]:
        return {'status': 'error', 'supported': None, 'latency_ms': 8, 'error': 'temporary upstream failure'}

    monkeypatch.setattr(ModelService, '_probe_image_generation', fake_generation)
    monkeypatch.setattr(ModelService, '_probe_image_editing', fake_editing)
    async with async_session_factory() as session:
        model = _stored_model()
        model.model_kind = 'image'
        model.confirmed_capabilities = {
            'operations': [
                {'name': 'image_generation', 'input_modalities': ['text'], 'output_modalities': ['image']},
                {'name': 'image_editing', 'input_modalities': ['text', 'image'], 'output_modalities': ['image']},
            ],
        }
        session.add(model)
        await session.commit()
        probed = await ModelService(session).aprobe(model.model_id)

    assert probed.probe_status == 'partial'
    assert [operation['name'] for operation in probed.confirmed_capabilities['operations']] == [
        'image_generation',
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
