"""Execution 模块错误。"""


class ExecutionError(Exception):
    """Execution 运行时错误基类。"""


class SpecLoadError(ExecutionError):
    """Runtime spec 读取或解析失败。"""


class SpecValidationError(ExecutionError):
    """Runtime spec 结构无效。"""


class RuntimeConfigurationError(ExecutionError):
    """Runtime 装配配置无效。"""


class UnsupportedResourceError(RuntimeConfigurationError):
    """当前 execution 尚未支持配置的资源。"""


class TurnExecutionError(ExecutionError):
    """单轮执行失败。"""
