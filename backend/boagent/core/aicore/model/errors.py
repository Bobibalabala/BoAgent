"""Model 运行时错误。"""


class ModelError(Exception):
    """Model 运行时错误基类。"""


class ModelConfigError(ModelError):
    """ModelConfig 无效。"""


class UnsupportedModelError(ModelError):
    """没有注册对应 provider 和 model kind。"""


class ModelInitializationError(ModelError):
    """LangChain 模型初始化失败。"""
