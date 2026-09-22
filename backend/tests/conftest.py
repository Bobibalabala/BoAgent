"""全局测试配置和 fixtures。"""

import pytest
import fakeredis

from boagent.core.infra.cache import RedisClient


@pytest.fixture(autouse=True)
def mock_redis(monkeypatch):
    """自动 mock Redis 客户端为 fakeredis。"""
    # 重置单例
    RedisClient._instance = None

    # 创建 fakeredis 客户端
    fake_client = fakeredis.FakeStrictRedis(decode_responses=True)
    fake_async_client = fakeredis.FakeAsyncRedis(decode_responses=True)

    # 创建实例并替换客户端
    cache = RedisClient()
    monkeypatch.setattr(cache, "_client", fake_client)
    monkeypatch.setattr(cache, "_async_client", fake_async_client)

    yield cache

    # 清理
    fake_client.flushdb()
    RedisClient._instance = None
