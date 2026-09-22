"""向量数据库模块。

提供统一的向量存储接口，支持：
- Milvus（生产环境）
- ChromaDB（本地开发）

使用示例：
    from boagent.core.infra.vector import MilvusClient, ChromaClient

    # 直接实例化（默认单例）
    milvus = MilvusClient()
    chroma = ChromaClient()

    # 创建独立实例
    milvus2 = MilvusClient(singleton=False)

    # 使用
    await milvus.astartup()
    results = await milvus.asimilarity_search(...)
"""

from boagent.core.infra.vector.base import BaseVectorStore
from boagent.core.infra.vector.chroma import ChromaClient
from boagent.core.infra.vector.milvus import MilvusClient

__all__ = [
    "BaseVectorStore",
    "MilvusClient",
    "ChromaClient",
]
