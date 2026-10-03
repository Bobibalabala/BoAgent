"""模型 HTTP 路由测试。"""

from fastapi.testclient import TestClient
import jwt
import pytest

from boagent.core.config.settings import settings
from boagent.modules.models.application.service import ModelService
from boagent.modules.models.infrastructure.orm import ModelORM


def _token(user_id: str) -> str:
    return jwt.encode(
        {'sub': user_id},
        settings.jwt_secret,
        algorithm='HS256',
    )


def test_admin_route_rejects_normal_user(client: TestClient) -> None:
    response = client.get(
        '/api/v1/models/admin',
        headers={'Authorization': f'Bearer {_token("user.normal")}'},
    )
    assert response.status_code == 403


def test_duplicate_requires_admin(client: TestClient) -> None:
    response = client.post(
        '/api/v1/models/admin/model.saved/duplicate',
        headers={'Authorization': f'Bearer {_token("user.normal")}'},
        json={'model_name': 'model-b'},
    )
    assert response.status_code == 403


def test_duplicate_model_reuses_credential_without_exposing_ciphertext(
    client: TestClient,
    db_manager,
) -> None:
    from boagent.core.security.crypto import encrypt

    import asyncio

    ciphertext = encrypt('secret')

    async def seed() -> None:
        async with db_manager.acreate_session() as session:
            session.add(
                ModelORM(
                    model_id='model.source',
                    provider='openai_compatible',
                    model_kind='chat',
                    base_url='https://example.com/v1',
                    model_name='model-a',
                    model_alias='Model A',
                    api_key_ciphertext=ciphertext,
                    enabled=1,
                    tags=['vision'],
                    probe_status='succeeded',
                    probe_result={'text': {'status': 'supported', 'supported': True}},
                    confirmed_capabilities={'operations': [{'name': 'chat'}]},
                    last_probe_at=5,
                    last_probe_error='old error',
                    created_at=1,
                    updated_at=1,
                )
            )
            await session.commit()

    asyncio.run(seed())
    response = client.post(
        '/api/v1/models/admin/model.source/duplicate',
        headers={'Authorization': f'Bearer {_token("user.admin")}'},
        json={'model_name': 'model-b'},
    )

    assert response.status_code == 200
    body = response.json()['data']
    assert body['model_id'] != 'model.source'
    assert body['model_name'] == 'model-b'
    assert body['credential_configured'] is True
    assert body['enabled'] is False
    assert body['probe_status'] == 'unknown'
    assert body['probe_result'] is None
    assert body['last_probe_error'] is None
    assert body['confirmed_capabilities']['operations'] == []
    assert ciphertext not in response.text
    assert 'secret' not in response.text


def test_create_never_returns_api_key(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def fake_probe(_self, model: ModelORM) -> None:
        model.probe_status = 'succeeded'
        model.probe_result = {
            'text': {'status': 'supported', 'supported': True},
            'vision': {'status': 'unsupported', 'supported': False},
        }
        model.last_probe_at = 1

    monkeypatch.setattr(ModelService, '_aprobe', fake_probe)
    response = client.post(
        '/api/v1/models/admin',
        headers={'Authorization': f'Bearer {_token("user.admin")}'},
        json={
            'provider': 'openai_compatible',
            'base_url': 'https://example.com/v1',
            'model_name': 'model-a',
            'model_alias': 'Model A',
            'api_key': 'top-secret-value',
            'tags': ['vision'],
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert 'top-secret-value' not in str(body)
    assert body['data']['credential_configured'] is True


def test_public_list_supports_keyword_search_and_only_lists_enabled_models(
    client: TestClient,
    db_manager,
) -> None:
    import asyncio

    async def seed() -> None:
        async with db_manager.acreate_session() as session:
            session.add_all(
                [
                    ModelORM(
                        model_id='model.match-name',
                        provider='custom',
                        model_kind='chat',
                        base_url='https://example.com/v1',
                        model_name='image-model',
                        model_alias='Model A',
                        description=None,
                        enabled=1,
                        tags=[],
                        probe_status='unknown',
                        confirmed_capabilities={'operations': []},
                        created_at=1,
                        updated_at=1,
                    ),
                    ModelORM(
                        model_id='model.match-alias',
                        provider='custom',
                        model_kind='chat',
                        base_url='https://example.com/v1',
                        model_name='text-model',
                        model_alias='Image model',
                        description=None,
                        enabled=1,
                        tags=[],
                        probe_status='unknown',
                        confirmed_capabilities={'operations': []},
                        created_at=2,
                        updated_at=2,
                    ),
                    ModelORM(
                        model_id='model.match-description',
                        provider='custom',
                        model_kind='chat',
                        base_url='https://example.com/v1',
                        model_name='another-model',
                        model_alias='Model C',
                        description='for image processing',
                        enabled=1,
                        tags=[],
                        probe_status='unknown',
                        confirmed_capabilities={'operations': []},
                        created_at=3,
                        updated_at=3,
                    ),
                    ModelORM(
                        model_id='model.disabled',
                        provider='custom',
                        model_kind='chat',
                        base_url='https://example.com/v1',
                        model_name='image-disabled-model',
                        model_alias='Disabled',
                        description=None,
                        enabled=0,
                        tags=[],
                        probe_status='unknown',
                        confirmed_capabilities={'operations': []},
                        created_at=4,
                        updated_at=4,
                    ),
                ]
            )
            await session.commit()

    asyncio.run(seed())
    response = client.get(
        '/api/v1/models/?keyword=image',
        headers={'Authorization': f'Bearer {_token("user.normal")}'},
    )

    assert response.status_code == 200
    assert {item['model_id'] for item in response.json()['data']['items']} == {
        'model.match-name',
        'model.match-alias',
        'model.match-description',
    }


    response = client.get('/api/v1/models/')
    assert response.status_code == 401
