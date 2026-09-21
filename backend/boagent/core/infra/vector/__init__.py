"""向量数据库层 - Milvus 和内存实现。

对外导出：
- BaseVectorStore: 抽象基类
- MilvusClient: Milvus 实现
- InMemoryVectorStore: 内存实现（测试用）
- get_vector_store(): 工厂函数，根据配置返回实例
"""

from boagent.core.config.settings import settings
from boagent.core.infra.vector.base import BaseVectorStore
from boagent.core.infra.vector.memory import InMemoryVectorStore
from boagent.core.infra.vector.milvus import MilvusClient

_vector_store: BaseVectorStore | None = None


def get_vector_store() -> BaseVectorStore:
    """获取向量存储客户端（单例）。

    根据 settings.vector_store_type 返回对应实现：
    - "milvus": MilvusClient
    - "memory": InMemoryVectorStore

    Returns:
        向量存储客户端实例
    """
    global _vector_store

    if _vector_store is None:
        vector_store_type = getattr(settings, "vector_store_type", "milvus")

        if vector_store_type == "milvus":
            milvus_host = getattr(settings, "milvus_host", "localhost")
            milvus_port = getattr(settings, "milvus_port", 19530)
            _vector_store = MilvusClient(host=milvus_host, port=milvus_port)
        else:
            _vector_store = InMemoryVectorStore()

    return _vector_store


__all__ = [
    "BaseVectorStore",
    "MilvusClient",
    "InMemoryVectorStore",
    "get_vector_store",
]
