"""xAI provider adapter tests."""

import base64
from types import SimpleNamespace

import pytest

from boagent.core.aicore.media.image.providers.xai import XaiImageProvider


_PNG = (
    b'\x89PNG\r\n\x1a\n'
    b'\x00\x00\x00\x0dIHDR\x00\x00\x00\x01\x00\x00\x00\x01'
    b'\x08\x04\x00\x00\x00\xb5\x1c\x0c\x02'
    b'\x00\x00\x00\x00IEND\xaeB`\x82'
)


class FakeHttpClient:
    def __init__(self) -> None:
        self.requests: list[tuple[str, str, dict[str, object]]] = []

    async def post(self, url: str, **kwargs: object) -> SimpleNamespace:
        self.requests.append(('POST', url, kwargs))
        return SimpleNamespace(
            status_code=200,
            body={'data': [{'b64_json': base64.b64encode(_PNG).decode()}]},
            content=b'',
            is_truncated=False,
        )


@pytest.mark.asyncio
async def test_xai_edit_sends_only_xai_supported_fields() -> None:
    http = FakeHttpClient()
    provider = XaiImageProvider(
        model_name='grok-imagine-image-pro',
        api_key='xai-key',
        base_url='https://api.x.ai/v1',
        timeout=30,
        http_client=http,
    )

    result = await provider.aedit(
        _PNG,
        'image/png',
        'replace the background',
        size='1024x1024',
        quality='hd',
    )

    body = http.requests[0][2]['data']
    assert result.content == _PNG
    assert http.requests[0][1] == 'https://api.x.ai/v1/images/edits'
    assert b'name="model"' in body
    assert b'name="prompt"' in body
    assert b'filename="source.png"' in body
    assert b'name="n"' not in body
    assert b'name="size"' not in body
    assert b'name="quality"' not in body


@pytest.mark.asyncio
async def test_xai_generation_uses_generation_endpoint() -> None:
    http = FakeHttpClient()
    provider = XaiImageProvider(
        model_name='grok-imagine-image-pro',
        api_key='xai-key',
        base_url='https://api.x.ai/v1',
        timeout=30,
        http_client=http,
    )

    await provider.agenerate('a mountain')

    assert http.requests[0][1] == 'https://api.x.ai/v1/images/generations'