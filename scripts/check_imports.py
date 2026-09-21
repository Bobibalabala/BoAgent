#!/usr/bin/env python3
"""全面检查后端代码的导入问题。

检查项：
1. 模块路径是否存在
2. 导入的名称是否真实存在
3. 常见错误模式（如 .errors vs .exceptions）
4. 语法错误
"""
import ast
import importlib
import os
import sys
from pathlib import Path
from typing import List, Tuple

# 设置临时环境变量，避免配置验证警告
os.environ.setdefault('DATABASE_URL', 'postgresql://dummy:dummy@localhost/dummy')
os.environ.setdefault('REDIS_URL', 'redis://localhost:6379/0')
os.environ.setdefault('JWT_SECRET', 'dummy-jwt-secret-for-import-check-only')
os.environ.setdefault('CRYPTO_KEY', 'dummy-crypto-key-for-import-check-only-32bytes')
os.environ.setdefault('S3_ENDPOINT', 'http://localhost:9000')
os.environ.setdefault('S3_ACCESS_KEY', 'dummy-access-key')
os.environ.setdefault('S3_SECRET_KEY', 'dummy-secret-key')
os.environ.setdefault('S3_BUCKET', 'dummy-bucket')


class ImportChecker:
    """导入检查器。"""

    def __init__(self, backend_root: Path):
        self.backend_root = backend_root
        self.errors: List[str] = []
        self.warnings: List[str] = []

        # 已知的错误模式
        self.known_patterns = {
            'boagent.core.http.errors': 'boagent.core.http.exceptions',
        }

    def check_file(self, file_path: Path) -> None:
        """检查单个文件。"""
        try:
            with open(file_path, encoding='utf-8') as f:
                content = f.read()
                tree = ast.parse(content, filename=str(file_path))

            # 检查所有导入语句
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    self._check_import(file_path, node)
                elif isinstance(node, ast.ImportFrom):
                    self._check_import_from(file_path, node)

        except SyntaxError as e:
            self.errors.append(
                f"❌ {file_path.relative_to(self.backend_root.parent)}:{e.lineno} - 语法错误: {e.msg}"
            )
        except Exception as e:
            self.errors.append(
                f"❌ {file_path.relative_to(self.backend_root.parent)} - 无法解析: {e}"
            )

    def _check_import(self, file_path: Path, node: ast.Import) -> None:
        """检查 import 语句。"""
        for alias in node.names:
            module_name = alias.name

            # 跳过标准库和第三方库的检查（只检查 boagent 内部）
            if not module_name.startswith('boagent'):
                continue

            # 尝试导入模块
            try:
                importlib.import_module(module_name)
            except ImportError as e:
                self.errors.append(
                    f"❌ {file_path.relative_to(self.backend_root.parent)}:{node.lineno} - "
                    f"无法导入模块 '{module_name}': {e}"
                )

    def _check_import_from(self, file_path: Path, node: ast.ImportFrom) -> None:
        """检查 from ... import ... 语句。"""
        # 检查相对导入（level > 0 表示使用了 . 或 ..）
        if node.level and node.level > 0:
            dots = '.' * node.level
            module_part = node.module if node.module else ''
            imported = ', '.join(alias.name for alias in node.names)

            self.errors.append(
                f"❌ {file_path.relative_to(self.backend_root.parent)}:{node.lineno} - "
                f"使用了相对导入 'from {dots}{module_part} import {imported}'\n"
                f"   应该改为: 'from boagent.xxx import {imported}'"
            )
            return

        if node.module is None:
            return  # 相对导入 from . import ...

        module_name = node.module

        # 跳过标准库和第三方库的检查
        if not module_name.startswith('boagent'):
            return

        # 检查已知错误模式
        if module_name in self.known_patterns:
            correct_module = self.known_patterns[module_name]
            self.errors.append(
                f"❌ {file_path.relative_to(self.backend_root.parent)}:{node.lineno} - "
                f"错误的模块路径 '{module_name}'\n"
                f"   应该改为: 'from {correct_module} import ...'"
            )
            return

        # 尝试导入模块
        try:
            module = importlib.import_module(module_name)

            # 检查导入的名称是否存在
            for alias in node.names:
                if alias.name == '*':
                    continue  # 跳过 import *

                name = alias.name
                if not hasattr(module, name):
                    self.errors.append(
                        f"❌ {file_path.relative_to(self.backend_root.parent)}:{node.lineno} - "
                        f"模块 '{module_name}' 中不存在 '{name}'"
                    )

        except ImportError as e:
            self.errors.append(
                f"❌ {file_path.relative_to(self.backend_root.parent)}:{node.lineno} - "
                f"无法导入模块 '{module_name}': {e}"
            )
        except Exception as e:
            self.warnings.append(
                f"⚠️  {file_path.relative_to(self.backend_root.parent)}:{node.lineno} - "
                f"检查 '{module_name}' 时出错: {e}"
            )

    def check_all(self) -> Tuple[int, int]:
        """检查所有 Python 文件。

        Returns:
            (错误数, 警告数)
        """
        python_files = list(self.backend_root.rglob("*.py"))
        python_files = [
            f for f in python_files
            if "__pycache__" not in str(f) and ".venv" not in str(f)
        ]

        print(f"🔍 检查 {len(python_files)} 个 Python 文件...\n")

        for file_path in python_files:
            self.check_file(file_path)

        return len(self.errors), len(self.warnings)

    def report(self) -> bool:
        """输出检查报告。

        Returns:
            是否有错误
        """
        if self.errors:
            print("=" * 70)
            print("❌ 发现导入错误:")
            print("=" * 70)
            for error in self.errors:
                print(error)
                print()

        if self.warnings:
            print("=" * 70)
            print("⚠️  警告:")
            print("=" * 70)
            for warning in self.warnings:
                print(warning)
                print()

        # 总结
        print("=" * 70)
        print("📊 检查结果:")
        print("=" * 70)
        print(f"❌ 错误: {len(self.errors)}")
        print(f"⚠️  警告: {len(self.warnings)}")

        if not self.errors and not self.warnings:
            print("\n✅ 所有导入检查通过！")

        return len(self.errors) > 0


def main():
    # 获取项目根目录
    script_dir = Path(__file__).parent
    project_root = script_dir.parent
    backend_root = project_root / "backend"

    if not backend_root.exists():
        print(f"❌ 找不到 backend 目录: {backend_root}")
        sys.exit(1)

    # 添加 backend 到 Python 路径
    sys.path.insert(0, str(backend_root))

    # 执行检查
    checker = ImportChecker(backend_root)
    error_count, warning_count = checker.check_all()
    has_errors = checker.report()

    # 返回适当的退出码
    sys.exit(1 if has_errors else 0)


if __name__ == "__main__":
    main()
