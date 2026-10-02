"""模型文本和视觉探测测试。"""

from types import SimpleNamespace

import pytest

from boagent.modules.models.application import service as service_module
from boagent.modules.models.application.service import ModelService
from boagent.modules.models.infrastructure.orm import ModelORM


@pytest.mark.parametrize(
    ('vision_content', 'expected_status', 'expected_supported'),
    [
        ('an image', 'supported', True),
        (RuntimeError('temporary upstream failure'), 'error', None),
    ],
)
@pytest.mark.asyncio
async def test_probe_records_vision_result(
    async_session_factory,
    monkeypatch: pytest.MonkeyPatch,
    vision_content,
    expected_status: str,
    expected_supported: bool | None,
) -> None:
    calls = 0

    class Runtime:
        async def ainvoke(self, _messages):
            nonlocal calls
            calls += 1
            if calls == 2 and isinstance(vision_content, Exception):
                raise vision_content
            return SimpleNamespace(content='OK' if calls == 1 else vision_content)

    monkeypatch.setattr(service_module, 'create_runtime_model', lambda _config: Runtime())
    async with async_session_factory() as session:
        model = _model()
        session.add(model)
        await session.flush()
        await ModelService(session)._aprobe(model)
    assert model.probe_result['vision']['status'] == expected_status
    assert model.probe_result['vision']['supported'] is expected_supported


@pytest.mark.asyncio
async def test_probe_redacts_api_key_from_error(
    async_session_factory,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class Runtime:
        async def ainvoke(self, _messages):
            raise RuntimeError('request failed Bearer top-secret-value')

    monkeypatch.setattr(service_module, 'create_runtime_model', lambda _config: Runtime())
    async with async_session_factory() as session:
        model = _model()
        session.add(model)
        await session.flush()
        await ModelService(session)._aprobe(model)
    assert 'top-secret-value' not in (model.last_probe_error or '')


def _model() -> ModelORM:
    return ModelORM(
        model_id='model.probe',
        provider='openai_compatible',
        model_kind='chat',
        base_url='https://example.com/v1',
        model_name='model-a',
        model_alias='Model A',
        enabled=0,
        tags=[],
        probe_status='unknown',
        confirmed_capabilities={'operations': []},
        created_at=1,
        updated_at=1,
    )
