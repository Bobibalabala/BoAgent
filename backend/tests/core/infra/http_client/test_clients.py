"""同步和异步 HTTP 客户端测试。"""

import asyncio
from unittest.mock import AsyncMock
from unittest.mock import Mock

import httpx

from boagent.core.infra.http_client import AsyncHttpClient
from boagent.core.infra.http_client import HttpClient
from boagent.core.infra.http_client import HttpClientConfig
from boagent.core.infra.http_client import HttpRetryConfig
from boagent.core.infra.http_client import HttpTimeout
from boagent.core.infra.http_client.errors import HttpClientLifecycleError


def test_sync_client_sends_json_and_reuses_session() -> None:
    transport = httpx.MockTransport(
        lambda request: httpx.Response(
            200,
            json={'method': request.method, 'body': request.content.decode()},
            request=request,
        ),
    )
    client = HttpClient()
    client._client = httpx.Client(transport=transport)

    first = client.post('https://example.com', json={'ok': True})
    second = client.get('https://example.com')

    assert first.body == {'method': 'POST', 'body': '{"ok":true}'}
    assert second.status_code == 200
    client.shutdown()


def test_sync_client_blocks_post_retry_by_default() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(503, request=request)

    transport = httpx.MockTransport(handler)
    config = HttpClientConfig(
        retry=HttpRetryConfig(max_retries=2),
    )
    client = HttpClient(config)
    client._client = httpx.Client(transport=transport)

    response = client.post('https://example.com')

    assert response.status_code == 503
    assert calls == 1
    client.shutdown()


def test_sync_client_raises_after_shutdown() -> None:
    client = HttpClient()
    client.shutdown()

    try:
        client.get('https://example.com')
    except HttpClientLifecycleError:
        pass
    else:
        raise AssertionError('closed client must reject requests')


class _AsyncResponse:
    status = 200
    url = 'https://example.com'
    headers = {'content-type': 'application/json'}

    def __init__(self) -> None:
        self.content = Mock()
        self.content.iter_chunked = self._iter_chunked

    async def _iter_chunked(self, size: int):
        yield b'{"async": true}'

    async def __aenter__(self) -> '_AsyncResponse':
        return self

    async def __aexit__(self, *args: object) -> None:
        return None


async def _run_async_request() -> None:
    client = AsyncHttpClient(
        HttpClientConfig(timeout=HttpTimeout(total=5)),
    )
    await client.astartup()
    assert client._session is not None
    client._session.request = Mock(return_value=_AsyncResponse())

    response = await client.get('https://example.com')

    assert response.body == {'async': True}
    await client.ashutdown()


def test_async_client_sends_request_and_closes() -> None:
    asyncio.run(_run_async_request())
