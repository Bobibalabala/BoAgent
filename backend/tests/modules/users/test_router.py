"""用户模块 HTTP 路由测试。"""

from datetime import datetime
from datetime import timedelta
from datetime import timezone

from fastapi.testclient import TestClient
import jwt

from boagent.core.config.settings import settings


def test_register_then_login_and_get_me(client: TestClient) -> None:
    registered = client.post(
        '/api/v1/users/register',
        json={
            'username': ' Alice ',
            'password': 'secure-password',
            'email': ' ALICE@example.com ',
        },
    )
    assert registered.status_code == 200
    user = registered.json()['data']['user']
    assert user['username'] == 'alice'
    assert user['email'] == 'alice@example.com'
    assert user['nickname'] == 'alice'
    assert user['role'] == 'user'
    assert user['status'] == 1
    assert 'password_hash' not in str(registered.json())
    assert 'access_token' not in registered.json()['data']

    login = client.post(
        '/api/v1/users/login',
        json={'username': 'ALICE', 'password': 'secure-password'},
    )
    assert login.status_code == 200
    token = login.json()['data']['access_token']

    me = client.get(
        '/api/v1/users/me',
        headers={'Authorization': f'Bearer {token}'},
    )
    assert me.status_code == 200
    assert me.json()['data']['user_id'] == user['user_id']
    assert me.json()['data']['role'] == 'user'


def test_duplicate_username_returns_conflict(client: TestClient) -> None:
    payload = {'username': 'alice', 'password': 'secure-password'}
    assert client.post('/api/v1/users/register', json=payload).status_code == 200

    response = client.post('/api/v1/users/register', json=payload)
    assert response.status_code == 409
    assert response.json()['code'] == 40900


def test_duplicate_email_returns_conflict(client: TestClient) -> None:
    first = {
        'username': 'alice',
        'password': 'secure-password',
        'email': 'alice@example.com',
    }
    assert client.post('/api/v1/users/register', json=first).status_code == 200

    response = client.post(
        '/api/v1/users/register',
        json={
            'username': 'bob',
            'password': 'secure-password',
            'email': 'ALICE@example.com',
        },
    )
    assert response.status_code == 409
    assert response.json()['code'] == 40900


def test_register_rejects_oversized_password(client: TestClient) -> None:
    response = client.post(
        '/api/v1/users/register',
        json={'username': 'alice', 'password': 'a' * 73},
    )
    assert response.status_code == 422
    assert response.json()['code'] == 42200


def test_me_requires_a_valid_bearer_token(client: TestClient) -> None:
    response = client.get('/api/v1/users/me')
    assert response.status_code == 401
    assert response.json()['code'] == 40100

    invalid = client.get(
        '/api/v1/users/me',
        headers={'Authorization': 'Bearer not-a-jwt'},
    )
    assert invalid.status_code == 401
    assert invalid.json()['code'] == 40100


def test_me_rejects_expired_bearer_token(client: TestClient) -> None:
    expired = jwt.encode(
        {
            'sub': 'user.0123456789abcdef',
            'iat': int((datetime.now(timezone.utc) - timedelta(hours=2)).timestamp()),
            'exp': int((datetime.now(timezone.utc) - timedelta(hours=1)).timestamp()),
        },
        settings.jwt_secret,
        algorithm='HS256',
    )

    response = client.get(
        '/api/v1/users/me',
        headers={'Authorization': f'Bearer {expired}'},
    )
    assert response.status_code == 401
    assert response.json()['code'] == 40100


def test_role_guard_uses_current_database_role(client: TestClient) -> None:
    registered = client.post(
        '/api/v1/users/register',
        json={'username': 'alice', 'password': 'secure-password'},
    )
    login = client.post(
        '/api/v1/users/login',
        json={'username': 'alice', 'password': 'secure-password'},
    )
    token = login.json()['data']['access_token']

    response = client.get(
        '/_test/admin',
        headers={'Authorization': f'Bearer {token}'},
    )
    assert response.status_code == 403
    assert response.json()['code'] == 40300
    assert registered.json()['data']['user']['role'] == 'user'
