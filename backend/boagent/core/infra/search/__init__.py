"""全文搜索层。

对外导出基础搜索接口和 Elasticsearch 实现。
"""

from boagent.core.infra.search.base import BaseSearchClient
from boagent.core.infra.search.elasticsearch import ElasticsearchClient

__all__ = [
    "BaseSearchClient",
    "ElasticsearchClient",
]
