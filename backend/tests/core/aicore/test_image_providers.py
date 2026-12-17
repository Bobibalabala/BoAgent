"""Provider-neutral image adapter and OpenAI-compatible provider tests."""

import base64
from types import SimpleNamespace

import pytest

from boagent.core.aicore.media.image.factory import create_image_provider
from boagent.core.aicore.media.image.providers.openai_compatible import OpenAICompatibleImageProvider
from boagent.core.aicore.media.image.types import ImageProviderError
from boagent.core.aicore.media.image.types import ImageProviderUnsupportedError


_PNG = (
    b'\x89PNG\r\n\x1a\n'
    b'\x00\x00\x00\x0dIHDR\x00\x00\x00\x01\x00\x00\x00\x01'
    b'\x08\x04\x00\x00\x00\xb5\x1c\x0c\x02'
    b'\x00\x00\x00\x00IEND\xaeB`\x82'
)


class FakeHttpClient:
    """Record adapter requests and return a configured response."""

    def __init__(
        self,
        response_body: object,
        *,
        response_content: bytes = b'',
        status_code: int = 200,
    ) -> None:
        self.response_body = response_body
        self.response_content = response_content
        self.status_code = status_code
        self.requests: list[tuple[str, str, dict[str, object]]] = []

    async def post(self, url: str, **kwargs: object) -> SimpleNamespace:
        self.requests.append(('POST', url, kwargs))
        return SimpleNamespace(
            status_code=self.status_code,
            body=self.response_body,
            content=self.response_content,
            is_truncated=False,
        )

    async def get(self, url: str, **kwargs: object) -> SimpleNamespace:
        self.requests.append(('GET', url, kwargs))
        return SimpleNamespace(
            status_code=self.status_code,
            body=self.response_body,
            content=self.response_content,
            is_truncated=False,
        )


@pytest.mark.asyncio
async def test_compatible_adapter_generates_and_decodes_base64_image() -> None:
    http = FakeHttpClient({'data': [{'b64_json': base64.b64encode(_PNG).decode()}]})
    adapter = OpenAICompatibleImageProvider(
        base_url='https://example.com/v1',
        model_name='image-model',
        api_key=None,
        timeout=30,
        http_client=http,
    )

    image = await adapter.agenerate('a blue square')

    assert image.content == _PNG
    assert image.mime_type == 'image/png'
    assert http.requests[0][1] == 'https://example.com/v1/images/generations'
    assert http.requests[0][2]['json']['n'] == 1


@pytest.mark.asyncio
async def test_compatible_adapter_edits_with_multipart_image() -> None:
    http = FakeHttpClient({'data': [{'b64_json': base64.b64encode(_PNG).decode()}]})
    adapter = OpenAICompatibleImageProvider(
        base_url='https://example.com/v1',
        model_name='image-model',
        api_key=None,
        timeout=30,
        http_client=http,
    )

    image = await adapter.aedit(
        _PNG,
        'image/png',
        'make it blue',
        size='1024x1024',
        quality='hd',
    )

    body = http.requests[0][2]['data']
    assert image.content == _PNG
    assert http.requests[0][1] == 'https://example.com/v1/images/edits'
    assert b'filename="source.png"' in body
    assert b'make it blue' in body
    assert _PNG in body


@pytest.mark.asyncio
async def test_compatible_adapter_accepts_safe_provider_image_url(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        'boagent.core.aicore.media.image.providers.openai_compatible.socket.getaddrinfo',
        lambda *_args, **_kwargs: [(None, None, None, None, ('93.184.216.34', 443))],
    )
    http = FakeHttpClient(
        {'data': [{'url': 'https://cdn.example.net/result.png'}]},
        response_content=_PNG,
    )
    adapter = OpenAICompatibleImageProvider(
        base_url='https://example.com/v1',
        model_name='image-model',
        api_key=None,
        timeout=30,
        http_client=http,
    )

    image = await adapter.agenerate('a blue square')

    assert image.mime_type == 'image/png'
    assert [request[0] for request in http.requests] == ['POST', 'GET']


@pytest.mark.asyncio
async def test_compatible_adapter_rejects_private_provider_image_url(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        'boagent.core.aicore.media.image.providers.openai_compatible.socket.getaddrinfo',
        lambda *_args, **_kwargs: [(None, None, None, None, ('127.0.0.1', 443))],
    )
    http = FakeHttpClient({'data': [{'url': 'https://cdn.example.net/result.png'}]})
    adapter = OpenAICompatibleImageProvider(
        base_url='https://example.com/v1',
        model_name='image-model',
        api_key=None,
        timeout=30,
        http_client=http,
    )

    with pytest.raises(ImageProviderError, match='URL is not allowed'):
        await adapter.agenerate('a blue square')
    assert len(http.requests) == 1


@pytest.mark.asyncio
async def test_compatible_adapter_redacts_provider_error() -> None:
    http = FakeHttpClient(
        {'error': {'code': 'invalid_request', 'message': 'api_key=secret https://internal.test/x'}},
        status_code=400,
    )
    adapter = OpenAICompatibleImageProvider(
        base_url='https://example.com/v1',
        model_name='image-model',
        api_key=None,
        timeout=30,
        http_client=http,
    )

    with pytest.raises(ImageProviderError) as error:
        await adapter.aedit(_PNG, 'image/png', 'edit')

    assert 'invalid_request' in str(error.value)
    assert 'secret' not in str(error.value)
    assert 'internal.test' not in str(error.value)


@pytest.mark.asyncio
async def test_compatible_adapter_reports_unsupported_edit_endpoint() -> None:
    adapter = OpenAICompatibleImageProvider(
        base_url='https://example.com/v1',
        model_name='image-model',
        api_key=None,
        timeout=30,
        http_client=FakeHttpClient({}, status_code=404),
    )

    with pytest.raises(ImageProviderUnsupportedError):
        await adapter.aedit(_PNG, 'image/png', 'edit')


def test_image_factory_requires_base_url_only_for_compatible_provider() -> None:
    with pytest.raises(ImageProviderError, match='base URL is required'):
        create_image_provider(
            provider='openai_compatible',
            model_name='image-model',
            api_key='test-key',
            base_url=None,
            timeout=30,
        )
