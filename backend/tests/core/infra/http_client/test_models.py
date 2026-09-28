"""HTTP 客户端公共模型和辅助函数测试。"""

import base64

import pytest

from boagent.core.infra.http_client import HttpAuth
from boagent.core.infra.http_client import HttpClientConfig
from boagent.core.infra.http_client import HttpTimeout
from boagent.core.infra.http_client.errors import HttpStatusError
from boagent.core.infra.http_client.helpers import build_headers
from boagent.core.infra.http_client.helpers import build_params
from boagent.core.infra.http_client.helpers import make_response
from boagent.core.infra.http_client.models import RequestOptions


def test_build_auth_headers() -> None:
    headers = build_headers(
        {'Accept': 'application/json'},
        HttpAuth.bearer('token'),
    )

    assert headers == {
        'Accept': 'application/json',
        'Authorization': 'Bearer token',
    }


def test_build_basic_auth_header() -> None:
    headers = build_headers(None, HttpAuth.basic('user', 'pass'))

    expected = base64.b64encode(b'user:pass').decode('ascii')
    assert headers['Authorization'] == f'Basic {expected}'


def test_query_api_key_is_added_to_params() -> None:
    params = build_params({'page': 1}, HttpAuth.api_key_query('key', 'value'))

    assert params == {'page': 1, 'key': 'value'}


def test_request_body_fields_are_mutually_exclusive() -> None:
    with pytest.raises(ValueError, match='mutually exclusive'):
        RequestOptions(
            method='POST',
            url='https://example.com',
            json={'a': 1},
            data={'b': 2},
        )


def test_json_response_is_parsed() -> None:
    response = make_response(
        url='https://example.com',
        status_code=200,
        headers={'content-type': 'application/json'},
        content=b'{"ok": true}',
        response_mode='auto',
        max_response_size=1024,
    )

    assert response.body == {'ok': True}


def test_raise_for_status_exposes_response() -> None:
    response = make_response(
        url='https://example.com',
        status_code=404,
        headers={},
        content=b'not found',
        response_mode='text',
        max_response_size=1024,
    )

    with pytest.raises(HttpStatusError) as error:
        response.raise_for_status()

    assert error.value.status_code == 404
    assert error.value.response is response


def test_http_client_config_has_expected_defaults() -> None:
    config = HttpClientConfig(timeout=HttpTimeout(total=5))

    assert config.timeout.total == 5
    assert config.retry.max_retries == 0
