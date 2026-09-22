"""向量数据库过滤条件转换器。

将统一的过滤对象转换为不同向量库的过滤格式：
- Milvus: 表达式字符串
- ChromaDB: 过滤字典
"""

from typing import Any


class FilterConverter:
    """过滤条件转换器：统一对象 → 各向量库格式。

    支持的操作符：
        比较: $eq, $ne, $gt, $gte, $lt, $lte
        集合: $in, $nin
        逻辑: $and, $or, $not

    Examples:
        >>> # Milvus 表达式
        >>> FilterConverter.to_milvus_expr({"age": {"$gte": 18}})
        'age >= 18'

        >>> # ChromaDB 过滤
        >>> FilterConverter.to_chroma_filter({"age": {"$gte": 18}})
        {'age': {'$gte': 18}}
    """

    # 操作符映射（Milvus）
    MILVUS_OPERATORS = {
        "$eq": "==",
        "$ne": "!=",
        "$gt": ">",
        "$gte": ">=",
        "$lt": "<",
        "$lte": "<=",
        "$in": "in",
        "$nin": "not in",
    }

    # 逻辑操作符
    LOGIC_OPERATORS = {"$and", "$or", "$not"}

    # ==================== Milvus 表达式转换 ====================

    @classmethod
    def to_milvus_expr(cls, filter_dict: dict[str, Any]) -> str:
        """转换为 Milvus 表达式字符串。

        Args:
            filter_dict: 统一过滤对象

        Returns:
            Milvus 表达式字符串

        Raises:
            ValueError: 过滤对象格式错误
        """
        if not filter_dict:
            raise ValueError("Filter cannot be empty")

        return cls._parse_milvus(filter_dict)

    @classmethod
    def _parse_milvus(cls, obj: Any) -> str:
        """递归解析过滤对象为 Milvus 表达式。"""
        if not isinstance(obj, dict):
            raise ValueError(f"Filter must be dict, got {type(obj).__name__}")

        # 检查逻辑操作符
        logic_ops = [op for op in cls.LOGIC_OPERATORS if op in obj]

        if len(logic_ops) > 1:
            raise ValueError(f"Cannot mix multiple logic operators in one level: {logic_ops}")

        # 处理逻辑操作符
        if "$and" in obj:
            return cls._parse_milvus_and(obj["$and"])

        if "$or" in obj:
            return cls._parse_milvus_or(obj["$or"])

        if "$not" in obj:
            return cls._parse_milvus_not(obj["$not"])

        # 处理字段条件（隐式 and）
        return cls._parse_milvus_fields(obj)

    @classmethod
    def _parse_milvus_and(cls, conditions: list) -> str:
        """解析 $and 操作符。"""
        if not isinstance(conditions, list):
            raise ValueError(f"$and requires a list, got {type(conditions).__name__}")

        if len(conditions) == 0:
            raise ValueError("$and requires at least one condition")

        exprs = [cls._parse_milvus(cond) for cond in conditions]

        if len(exprs) == 1:
            return exprs[0]

        return f"({' and '.join(exprs)})"

    @classmethod
    def _parse_milvus_or(cls, conditions: list) -> str:
        """解析 $or 操作符。"""
        if not isinstance(conditions, list):
            raise ValueError(f"$or requires a list, got {type(conditions).__name__}")

        if len(conditions) == 0:
            raise ValueError("$or requires at least one condition")

        exprs = [cls._parse_milvus(cond) for cond in conditions]

        if len(exprs) == 1:
            return exprs[0]

        return f"({' or '.join(exprs)})"

    @classmethod
    def _parse_milvus_not(cls, condition: dict) -> str:
        """解析 $not 操作符。"""
        if not isinstance(condition, dict):
            raise ValueError(f"$not requires a dict, got {type(condition).__name__}")

        expr = cls._parse_milvus(condition)
        return f"not ({expr})"

    @classmethod
    def _parse_milvus_fields(cls, obj: dict[str, Any]) -> str:
        """解析字段条件（隐式 and）。"""
        conditions = []

        for field, value in obj.items():
            if field.startswith("$"):
                raise ValueError(f"Unknown operator: {field}")

            conditions.append(cls._parse_milvus_field(field, value))

        if len(conditions) == 0:
            raise ValueError("No field conditions found")

        if len(conditions) == 1:
            return conditions[0]

        return " and ".join(conditions)

    @classmethod
    def _parse_milvus_field(cls, field: str, value: Any) -> str:
        """解析单个字段条件。"""
        # 简单相等
        if not isinstance(value, dict):
            return f"{field} == {cls._format_milvus_value(value)}"

        # 操作符
        if len(value) != 1:
            raise ValueError(
                f"Field condition must have exactly one operator, "
                f"got {len(value)} operators: {list(value.keys())}"
            )

        op_key, op_value = next(iter(value.items()))

        if op_key not in cls.MILVUS_OPERATORS:
            raise ValueError(f"Unknown operator: {op_key}")

        milvus_op = cls.MILVUS_OPERATORS[op_key]

        # in/not in 特殊处理
        if op_key in ("$in", "$nin"):
            return cls._format_milvus_in_expr(field, milvus_op, op_value)

        # 普通比较
        return f"{field} {milvus_op} {cls._format_milvus_value(op_value)}"

    @classmethod
    def _format_milvus_in_expr(cls, field: str, operator: str, values: Any) -> str:
        """格式化 in/not in 表达式。"""
        if not isinstance(values, list):
            raise ValueError(f"in/not in requires a list, got {type(values).__name__}")

        if len(values) == 0:
            raise ValueError("in/not in requires at least one value")

        formatted_values = [cls._format_milvus_value(v) for v in values]
        return f"{field} {operator} [{', '.join(formatted_values)}]"

    @classmethod
    def _format_milvus_value(cls, value: Any) -> str:
        """格式化值为 Milvus 表达式。"""
        if isinstance(value, str):
            # 字符串需要转义引号并用双引号包裹
            escaped = value.replace('"', '\\"')
            return f'"{escaped}"'

        elif isinstance(value, bool):
            # 布尔值用小写
            return "true" if value else "false"

        elif isinstance(value, (int, float)):
            # 数字直接转字符串
            return str(value)

        elif value is None:
            raise ValueError("Milvus does not support null values in filters")

        else:
            raise ValueError(
                f"Unsupported value type: {type(value).__name__}. "
                f"Supported types: str, bool, int, float"
            )

    # ==================== ChromaDB 过滤转换 ====================

    @classmethod
    def to_chroma_filter(cls, filter_dict: dict[str, Any]) -> dict[str, Any]:
        """转换为 ChromaDB where 条件。

        ChromaDB 本身使用类似 MongoDB 的语法，大部分情况直接返回。
        需要处理：
        1. 简单相等需要转换为 {"$eq": value}
        2. 嵌套逻辑需要递归处理

        Args:
            filter_dict: 统一过滤对象

        Returns:
            ChromaDB where 条件字典

        Raises:
            ValueError: 过滤对象格式错误
        """
        if not filter_dict:
            raise ValueError("Filter cannot be empty")

        return cls._parse_chroma(filter_dict)

    @classmethod
    def _parse_chroma(cls, obj: Any) -> dict[str, Any]:
        """递归解析过滤对象为 ChromaDB 格式。"""
        if not isinstance(obj, dict):
            raise ValueError(f"Filter must be dict, got {type(obj).__name__}")

        result = {}

        for key, value in obj.items():
            if key in cls.LOGIC_OPERATORS:
                # 逻辑操作符：递归处理
                if key == "$not":
                    result[key] = cls._parse_chroma(value)
                else:  # $and, $or
                    if not isinstance(value, list):
                        raise ValueError(f"{key} requires a list")
                    result[key] = [cls._parse_chroma(v) for v in value]
            elif key.startswith("$"):
                raise ValueError(f"Unknown operator: {key}")
            else:
                # 字段条件
                if isinstance(value, dict):
                    # 已经是操作符格式，直接使用
                    result[key] = value
                else:
                    # 简单相等，转换为 $eq
                    result[key] = {"$eq": value}

        return result
