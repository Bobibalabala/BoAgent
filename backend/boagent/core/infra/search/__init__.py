"""全文搜索层 - Elasticsearch 实现。

对外导出：
- BaseSearchClient: 抽象基类
- ElasticsearchClient: Elasticsearch 实现
- get_search_client(): 工厂函数，根据配置返回实例
"""

from boagent.core.config.settings import settings
from boagent.core.infra.search.base import BaseSearchClient
from boagent.core.infra.search.elasticsearch import ElasticsearchClient

_search_client: BaseSearchClient | None = None


def get_search_client() -> BaseSearchClient | None:
    """获取搜索客户端（单例）。

    根据 settings.search_client_type 返回对应实现：
    - "elasticsearch": ElasticsearchClient
    - "none" 或未配置: None

    Returns:
        搜索客户端实例，或 None（未启用）
    """
    global _search_client

    if _search_client is None:
        search_client_type = getattr(settings, "search_client_type", "none")

        if search_client_type == "elasticsearch":
            elasticsearch_url = getattr(
                settings, "elasticsearch_url", "http://localhost:9200"
            )
            _search_client = ElasticsearchClient(elasticsearch_url)

    return _search_client


__all__ = [
    "BaseSearchClient",
    "ElasticsearchClient",
    "get_search_client",
]
