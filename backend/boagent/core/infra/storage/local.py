"""本地文件系统存储客户端（测试/开发用）。"""

import os
from pathlib import Path

from boagent.core.infra.storage.base import BaseStorageClient


class LocalStorageClient(BaseStorageClient):
    """本地文件系统存储客户端实现。

    用于测试和开发环境，将对象存储在本地目录。
    """

    def __init__(self, base_dir: str = ".local_storage"):
        """初始化本地存储客户端。

        Args:
            base_dir: 本地存储根目录
        """
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def _get_file_path(self, key: str) -> Path:
        """获取文件的完整路径。

        Args:
            key: 对象键

        Returns:
            文件路径
        """
        file_path = self.base_dir / key
        file_path.parent.mkdir(parents=True, exist_ok=True)
        return file_path

    def put_object(
        self,
        key: str,
        body: bytes,
        content_type: str,
        metadata: dict[str, str] | None = None,
    ) -> None:
        """上传对象（写入本地文件）。"""
        file_path = self._get_file_path(key)
        file_path.write_bytes(body)

        # 可选：保存元数据到 .meta 文件
        if metadata:
            meta_path = file_path.with_suffix(file_path.suffix + ".meta")
            meta_content = f"content_type: {content_type}\n"
            for k, v in metadata.items():
                meta_content += f"{k}: {v}\n"
            meta_path.write_text(meta_content)

    def get_object(self, key: str) -> bytes:
        """下载对象（读取本地文件）。"""
        file_path = self._get_file_path(key)
        if not file_path.exists():
            raise FileNotFoundError(f"Object not found: {key}")
        return file_path.read_bytes()

    def delete_object(self, key: str) -> None:
        """删除对象（删除本地文件）。"""
        file_path = self._get_file_path(key)
        if file_path.exists():
            file_path.unlink()

        # 删除元数据文件（如果存在）
        meta_path = file_path.with_suffix(file_path.suffix + ".meta")
        if meta_path.exists():
            meta_path.unlink()

    def exists(self, key: str) -> bool:
        """检查对象是否存在。"""
        file_path = self._get_file_path(key)
        return file_path.exists()
