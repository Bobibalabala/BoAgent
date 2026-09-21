"""图数据库抽象基类。"""

from abc import ABC, abstractmethod
from typing import Any


class BaseGraphStore(ABC):
    """图数据库抽象基类。

    业务模块可以继承此类添加业务语义方法，
    但核心的图操作在这里定义。
    """

    @abstractmethod
    def connect(self) -> None:
        """建立连接。"""
        pass

    @abstractmethod
    def disconnect(self) -> None:
        """关闭连接。"""
        pass

    @abstractmethod
    def execute_query(
        self,
        query: str,
        params: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """执行原始查询。

        Args:
            query: 查询语句（如 nGQL, Cypher）
            params: 查询参数

        Returns:
            查询结果列表
        """
        pass

    @abstractmethod
    def execute_batch(
        self,
        queries: list[str],
    ) -> None:
        """批量执行查询（事务）。

        Args:
            queries: 查询语句列表
        """
        pass

    @abstractmethod
    def create_vertex_type(
        self,
        name: str,
        properties: dict[str, str],
    ) -> None:
        """创建顶点类型。

        Args:
            name: 顶点类型名称
            properties: 属性定义（属性名 -> 类型）
        """
        pass

    @abstractmethod
    def create_edge_type(
        self,
        name: str,
        from_type: str,
        to_type: str,
        properties: dict[str, str] | None = None,
    ) -> None:
        """创建边类型。

        Args:
            name: 边类型名称
            from_type: 起点顶点类型
            to_type: 终点顶点类型
            properties: 可选的属性定义
        """
        pass

    @abstractmethod
    def insert_vertex(
        self,
        vertex_type: str,
        properties: dict[str, Any],
    ) -> str:
        """插入顶点。

        Args:
            vertex_type: 顶点类型
            properties: 属性值

        Returns:
            顶点 ID
        """
        pass

    @abstractmethod
    def insert_edge(
        self,
        edge_type: str,
        from_id: str,
        to_id: str,
        properties: dict[str, Any] | None = None,
    ) -> None:
        """插入边。

        Args:
            edge_type: 边类型
            from_id: 起点顶点 ID
            to_id: 终点顶点 ID
            properties: 可选的属性值
        """
        pass

    @abstractmethod
    def get_neighbors(
        self,
        vertex_id: str,
        edge_type: str,
        direction: str = "out",
    ) -> list[dict[str, Any]]:
        """获取邻居顶点。

        Args:
            vertex_id: 顶点 ID
            edge_type: 边类型
            direction: 方向（"out", "in", "both"）

        Returns:
            邻居顶点列表
        """
        pass
