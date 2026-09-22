"""向量存储单例模式测试。"""

from unittest.mock import patch

import pytest

from boagent.core.infra.vector import (
    BaseVectorStore,
    MilvusClient,
    ChromaClient,
)


class TestMilvusClientSingleton:
    """测试 MilvusClient 单例模式。"""

    def teardown_method(self):
        """每个测试后重置单例。"""
        MilvusClient.reset_singleton()

    def test_singleton_behavior(self):
        """测试单例行为。"""
        client1 = MilvusClient()
        client2 = MilvusClient()

        assert client1 is client2

    def test_non_singleton_behavior(self):
        """测试非单例行为。"""
        client1 = MilvusClient(singleton=False)
        client2 = MilvusClient(singleton=False)

        assert client1 is not client2

    def test_reset_singleton(self):
        """测试重置单例。"""
        client1 = MilvusClient()
        MilvusClient.reset_singleton()
        client2 = MilvusClient()

        assert client1 is not client2

    def test_instance_type(self):
        """测试实例类型。"""
        client = MilvusClient()

        assert isinstance(client, MilvusClient)
        assert isinstance(client, BaseVectorStore)

    def test_custom_config(self):
        """测试自定义配置。"""
        client = MilvusClient(
            host="custom-host",
            port=19530,
            user="admin",
            password="password",
            secure=True,
            timeout=60,
        )

        assert client._host == "custom-host"
        assert client._port == 19530
        assert client._user == "admin"
        assert client._password == "password"
        assert client._secure is True
        assert client._timeout == 60


class TestChromaClientSingleton:
    """测试 ChromaClient 单例模式。"""

    def teardown_method(self):
        """每个测试后重置单例。"""
        ChromaClient.reset_singleton()

    def test_singleton_behavior(self):
        """测试单例行为。"""
        client1 = ChromaClient()
        client2 = ChromaClient()

        assert client1 is client2

    def test_non_singleton_behavior(self):
        """测试非单例行为。"""
        client1 = ChromaClient(singleton=False)
        client2 = ChromaClient(singleton=False)

        assert client1 is not client2

    def test_reset_singleton(self):
        """测试重置单例。"""
        client1 = ChromaClient()
        ChromaClient.reset_singleton()
        client2 = ChromaClient()

        assert client1 is not client2

    def test_instance_type(self):
        """测试实例类型。"""
        client = ChromaClient()

        assert isinstance(client, ChromaClient)
        assert isinstance(client, BaseVectorStore)

    def test_custom_config(self):
        """测试自定义配置。"""
        client = ChromaClient(persist_directory="/tmp/custom_chroma")

        assert client.persist_directory == "/tmp/custom_chroma"


class TestMixedSingleton:
    """测试混合单例场景。"""

    def teardown_method(self):
        """每个测试后重置单例。"""
        MilvusClient.reset_singleton()
        ChromaClient.reset_singleton()

    def test_different_client_types(self):
        """测试不同类型的客户端互不影响。"""
        milvus1 = MilvusClient()
        chroma1 = ChromaClient()
        milvus2 = MilvusClient()
        chroma2 = ChromaClient()

        # 同类型是单例
        assert milvus1 is milvus2
        assert chroma1 is chroma2

        # 不同类型不是单例
        assert milvus1 is not chroma1

    def test_singleton_and_non_singleton_mix(self):
        """测试单例和非单例混合使用。"""
        singleton1 = MilvusClient(singleton=True)
        singleton2 = MilvusClient(singleton=True)
        non_singleton1 = MilvusClient(singleton=False)
        non_singleton2 = MilvusClient(singleton=False)

        # 单例实例相同
        assert singleton1 is singleton2

        # 非单例实例不同
        assert non_singleton1 is not non_singleton2

        # 单例和非单例不同
        assert singleton1 is not non_singleton1
        assert singleton1 is not non_singleton2
