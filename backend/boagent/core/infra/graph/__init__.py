"""图数据库层 - NebulaGraph 实现。

对外导出：
- BaseGraphStore: 抽象基类
- NebulaClient: NebulaGraph 实现
- get_graph_store(): 工厂函数，根据配置返回实例
"""

from boagent.core.config.settings import settings
from boagent.core.infra.graph.base import BaseGraphStore
from boagent.core.infra.graph.nebula import NebulaClient

_graph_store: BaseGraphStore | None = None


def get_graph_store() -> BaseGraphStore | None:
    """获取图存储客户端（单例）。

    根据 settings.graph_store_type 返回对应实现：
    - "nebula": NebulaClient
    - "none" 或未配置: None

    Returns:
        图存储客户端实例，或 None（未启用）
    """
    global _graph_store

    if _graph_store is None:
        graph_store_type = getattr(settings, "graph_store_type", "none")

        if graph_store_type == "nebula":
            nebula_host = getattr(settings, "nebula_host", "localhost")
            nebula_port = getattr(settings, "nebula_port", 9669)
            nebula_user = getattr(settings, "nebula_user", "root")
            nebula_password = getattr(settings, "nebula_password", "nebula")
            _graph_store = NebulaClient(
                host=nebula_host,
                port=nebula_port,
                user=nebula_user,
                password=nebula_password,
            )

    return _graph_store


__all__ = [
    "BaseGraphStore",
    "NebulaClient",
    "get_graph_store",
]
