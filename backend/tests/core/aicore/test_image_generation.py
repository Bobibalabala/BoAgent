"""图片生成适配器测试。"""

import base64
from types import SimpleNamespace

import pytest

from boagent.core.aicore.media.image_generation import ImageGenerationError
from boagent.core.aicore.media.image_generation import OpenAICompatibleImageGeneration


_PNG = (
    b'\x89PNG\r\n\x1a\n'
    b'\x00\x00\x00\x0dIHDR\x00\x00\x00\x01\x00\x00\x00\x01'
    b'\x08\x04\x00\x00\x00\xb5\x1c\x0c\x02'
    b'\x00\x00\x00\x00IEND\xaeB`\x82'
)


class FakeHttpClient:
    """记录 adapter 请求并返回预设响应。"""

    def __init__(self, response_body, *, response_content: bytes = b'', status_code: int = 200):
        self.response_body = response_body
        self.response_content = response_content
        self.status_code = status_code
        self.requests: list[tuple[str, str, dict]] = []

    async def post(self, url, **kwargs):
        self.requests.append(('POST', url, kwargs))
        return SimpleNamespace(
            status_code=self.status_code,
            body=self.response_body,
            content=self.response_content,
            is_truncated=False,
        )

    async def get(self, url, **kwargs):
        self.requests.append(('GET', url, kwargs))
        return SimpleNamespace(
            status_code=self.status_code,
            body=self.response_body,
            content=self.response_content,
            is_truncated=False,
        )


@pytest.mark.asyncio
async def test_adapter_decodes_base64_image() -> None:
    client = FakeHttpClient({'data': [{'b64_json': base64.b64encode(_PNG).decode()}]})
    adapter = OpenAICompatibleImageGeneration(
        base_url='https://example.com/v1',
        model_name='image-model',
        http_client=client,
    )

    result = await adapter.agenerate('a blue square')

    assert result.content == _PNG
    assert result.mime_type == 'image/png'
    assert client.requests[0][1] == 'https://example.com/v1/images/generations'
    assert client.requests[0][2]['json']['n'] == 1
    assert client.requests[0][2]['retries'] == 1
    assert client.requests[0][2]['retry_non_idempotent'] is True


@pytest.mark.asyncio
async def test_adapter_downloads_same_host_url_image(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        'boagent.core.aicore.media.image_generation.socket.getaddrinfo',
        lambda *_args, **_kwargs: [(None, None, None, None, ('93.184.216.34', 443))],
    )
    client = FakeHttpClient(
        {'data': [{'url': 'https://example.com/generated.png'}]},
        response_content=_PNG,
    )
    adapter = OpenAICompatibleImageGeneration(
        base_url='https://example.com/v1',
        model_name='image-model',
        http_client=client,
    )

    result = await adapter.agenerate('a blue square')

    assert result.mime_type == 'image/png'
    assert [request[0] for request in client.requests] == ['POST', 'GET']


@pytest.mark.asyncio
async def test_adapter_downloads_public_cdn_url(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        'boagent.core.aicore.media.image_generation.socket.getaddrinfo',
        lambda *_args, **_kwargs: [(None, None, None, None, ('93.184.216.34', 443))],
    )
    client = FakeHttpClient(
        {'data': [{'url': 'https://cdn.example.net/generated.png'}]},
        response_content=_PNG,
    )
    adapter = OpenAICompatibleImageGeneration(
        base_url='https://api.example.com/v1',
        model_name='image-model',
        http_client=client,
    )

    result = await adapter.agenerate('a blue square')

    assert result.mime_type == 'image/png'
    assert client.requests[1][1] == 'https://cdn.example.net/generated.png'


@pytest.mark.asyncio
async def test_adapter_rejects_private_cdn_address(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        'boagent.core.aicore.media.image_generation.socket.getaddrinfo',
        lambda *_args, **_kwargs: [(None, None, None, None, ('127.0.0.1', 443))],
    )
    client = FakeHttpClient({'data': [{'url': 'https://cdn.example.net/generated.png'}]})
    adapter = OpenAICompatibleImageGeneration(
        base_url='https://api.example.com/v1',
        model_name='image-model',
        http_client=client,
    )

    with pytest.raises(ImageGenerationError, match='URL is not allowed'):
        await adapter.agenerate('a blue square')
    assert [request[0] for request in client.requests] == ['POST']



@pytest.mark.asyncio
async def test_adapter_rejects_external_url_and_invalid_image() -> None:
    external = FakeHttpClient({'data': [{'url': 'https://other.example/image.png'}]})
    adapter = OpenAICompatibleImageGeneration(
        base_url='https://example.com/v1',
        model_name='image-model',
        http_client=external,
    )
    with pytest.raises(ImageGenerationError):
        await adapter.agenerate('a blue square')

    invalid = FakeHttpClient({'data': [{'b64_json': base64.b64encode(b'not image').decode()}]})
    invalid_adapter = OpenAICompatibleImageGeneration(
        base_url='https://example.com/v1',
        model_name='image-model',
        http_client=invalid,
    )
    with pytest.raises(ImageGenerationError):
        await invalid_adapter.agenerate('a blue square')
