"""AICore 多媒体基础类型。

本层只描述 provider 返回的媒体内容和技术元数据，不包含用户、Agent、Session、Turn、权限或资产存储语义。
"""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class GeneratedMedia:
    """由媒体 provider 归一化后的二进制结果。"""

    content: bytes
    mime_type: str
    filename: str | None = None


__all__ = ['GeneratedMedia']
