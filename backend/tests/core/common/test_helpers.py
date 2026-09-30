"""ID 与时钟工具。"""

from contextlib import asynccontextmanager
from datetime import datetime
import re
import uuid

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from boagent.core.common.clock import current_date
from boagent.core.common.clock import current_time
from boagent.core.common.clock import now_iso
from boagent.core.common.clock import now_ms
from boagent.core.common.clock import now_ns
from boagent.core.common.ids import new_id
from boagent.core.infra.database import DatabaseManager
from boagent.main import create_app


_HEX = re.compile(r'^[0-9a-f]+$')
_TIME_MS = re.compile(r'^\d{2}:\d{2}:\d{2}\.\d{3}$')


def test_new_id_default_is_hyphenated_uuid4() -> None:
    """测试默认生成 16 位十六进制 ID（无中横线）。"""
    value = new_id()
    assert len(value) == 16
    assert '-' not in value
    assert '.' not in value
    # 验证是十六进制字符串
    assert all(c in '0123456789abcdef' for c in value)


def test_new_id_prefix_then_hyphenated_uuid4() -> None:
    """测试带前缀的 ID 生成（默认 16 位随机部分）。"""
    value = new_id('agt')
    assert value.startswith('agt.')
    random_part = value.removeprefix('agt.')
    assert len(random_part) == 16
    # 验证是十六进制字符串
    assert all(c in '0123456789abcdef' for c in random_part)


def test_new_id_without_hyphens() -> None:
    """测试完整 UUID（不带中横线）。"""
    value = new_id(hyphenated=False, length=None)
    assert '-' not in value
    assert len(value) == 32
    parsed = uuid.UUID(value)
    assert parsed.version == 4


def test_new_id_rejects_invalid_prefix() -> None:
    with pytest.raises(ValueError):
        new_id('')
    with pytest.raises(ValueError):
        new_id('a.b')


def test_new_id_length_12() -> None:
    value = new_id(length=12)
    assert len(value) == 12
    assert _HEX.match(value)


def test_new_id_length_24_with_prefix() -> None:
    value = new_id(
        'agt',
        length=24,
    )
    # 总长度 = 前缀(3) + 点(1) + 随机部分(24) = 28
    assert len(value) == 28
    assert value.startswith('agt.')
    assert _HEX.match(value.removeprefix('agt.'))
    # 随机部分长度应该是 24
    assert len(value.removeprefix('agt.')) == 24


def test_new_id_length_too_small_for_prefix() -> None:
    # length=4 表示随机部分长度为 4，总长度为 4 + 4 (agt.) = 8，这是合法的
    # 删除这个测试或者改为测试 length < 1
    with pytest.raises(ValueError):
        new_id(
            'agt',
            length=0,  # 随机部分长度必须 >= 1
        )


def test_current_date_is_iso_day() -> None:
    value = current_date()
    datetime.strptime(value, '%Y-%m-%d')


def test_current_time_has_milliseconds() -> None:
    assert _TIME_MS.match(current_time())


def test_now_iso_is_utc() -> None:
    parsed = datetime.fromisoformat(now_iso())
    assert parsed.tzinfo is not None
    assert parsed.utcoffset() is not None
    assert parsed.utcoffset().total_seconds() == 0


def test_now_ms_is_int_epoch() -> None:
    value = now_ms()
    assert isinstance(value, int)
    assert value > 1_000_000_000_000


def test_now_ns_is_int_epoch() -> None:
    value = now_ns()
    assert isinstance(value, int)
    assert value > now_ms()


def test_health_timestamp_still_iso(monkeypatch: pytest.MonkeyPatch) -> None:
    db = DatabaseManager(database_url='sqlite:///:memory:')
    db.startup()
    monkeypatch.setattr(DatabaseManager, '_instance', db)
    app = create_app()

    @asynccontextmanager
    async def test_lifespan(test_app: FastAPI):
        await db.astartup()
        try:
            yield
        finally:
            await db.ashutdown()

    app.router.lifespan_context = test_lifespan
    with TestClient(app) as client:
        body = client.get('/health').json()
        datetime.fromisoformat(body['timestamp'])
