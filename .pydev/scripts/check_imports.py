#!/usr/bin/env python3
"""检查 Python 导入问题

检查项：
1. 相对导入（禁止使用）
2. 导入的模块是否存在
3. 导入路径是否正确

使用白名单机制：只检查配置文件中指定的目录。
配置文件：.pydev/config.yaml
"""
import ast
import sys
import importlib.util
from pathlib import Path
from typing import List, Tuple
import yaml


def load_config() -> dict:
    """加载配置文件。"""
    config_path = Path.cwd() / ".pydev" / "config.yaml"

    if not config_path.exists():
        print("⚠️  配置文件不存在：.pydev/config.yaml")
        print("   请先运行 /pydev:init 初始化配置")
        sys.exit(1)

    try:
        with open(config_path, "r", encoding="utf-8") as f:
            config = yaml.safe_load(f)
        return config
    except Exception as e:
        print(f"❌ 读取配置文件失败: {e}")
        sys.exit(1)


def should_exclude(file_path: Path, exclude_dirs: set) -> bool:
    """判断文件是否应该被排除。"""
    return any(excluded in file_path.parts for excluded in exclude_dirs)


def check_relative_imports(file_path: Path) -> List[Tuple[int, str, str]]:
    """检查相对导入。"""
    issues = []
    try:
        content = file_path.read_text(encoding="utf-8")
        tree = ast.parse(content, filename=str(file_path))

        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.level > 0:
                dots = "." * node.level
                module = node.module if node.module else ""
                names = ", ".join(alias.name for alias in node.names)
                import_stmt = f"from {dots}{module} import {names}"
                issues.append((node.lineno, "relative_import", import_stmt))
    except SyntaxError as e:
        issues.append((e.lineno or 0, "syntax_error", str(e)))
    except Exception as e:
        issues.append((0, "parse_error", str(e)))

    return issues


def check_module_exists(file_path: Path, project_root: Path) -> List[Tuple[int, str, str]]:
    """检查导入的模块是否存在。"""
    issues = []

    try:
        content = file_path.read_text(encoding="utf-8")
        tree = ast.parse(content, filename=str(file_path))

        for node in ast.walk(tree):
            # 检查 import xxx
            if isinstance(node, ast.Import):
                for alias in node.names:
                    module_name = alias.name
                    if not module_exists(module_name, project_root):
                        issues.append((
                            node.lineno,
                            "module_not_found",
                            f"import {module_name}"
                        ))

            # 检查 from xxx import yyy
            elif isinstance(node, ast.ImportFrom):
                # 跳过相对导入（已在 check_relative_imports 中检查）
                if node.level > 0:
                    continue

                if node.module:
                    module_name = node.module
                    if not module_exists(module_name, project_root):
                        names = ", ".join(alias.name for alias in node.names)
                        issues.append((
                            node.lineno,
                            "module_not_found",
                            f"from {module_name} import {names}"
                        ))

    except SyntaxError:
        # 语法错误已在 check_relative_imports 中捕获
        pass
    except Exception:
        pass

    return issues


def module_exists(module_name: str, project_root: Path) -> bool:
    """检查模块是否存在。"""
    # 标准库和常见第三方库，跳过检查
    stdlib_and_common = {
        # 标准库（部分）
        'os', 'sys', 'pathlib', 'typing', 'abc', 'collections', 'datetime',
        'json', 'yaml', 'logging', 're', 'time', 'uuid', 'hashlib', 'base64',
        'pickle', 'contextlib', 'functools', 'itertools', 'asyncio', 'enum',
        # 常见第三方库
        'fastapi', 'pydantic', 'sqlalchemy', 'redis', 'pytest', 'alembic',
        'uvicorn', 'starlette', 'httpx', 'jwt', 'bcrypt', 'cryptography',
        'pydantic_settings', 'click', 'ecdsa',
    }

    # 获取顶层模块名
    top_level = module_name.split('.')[0]

    # 标准库或常见第三方库
    if top_level in stdlib_and_common:
        return True

    # 检查是否是项目内部模块
    # 假设项目根目录下有一个主包（如 boagent）
    project_packages = []
    for item in project_root.iterdir():
        if item.is_dir() and (item / "__init__.py").exists():
            if item.name not in ['.venv', 'venv', 'tests', '__pycache__']:
                project_packages.append(item.name)

    # 检查是否是项目包
    if top_level in project_packages:
        # 尝试将模块路径转换为文件路径
        parts = module_name.split('.')
        module_path = project_root / Path(*parts)

        # 检查是否是包（目录 + __init__.py）
        if module_path.is_dir() and (module_path / "__init__.py").exists():
            return True

        # 检查是否是模块文件
        if (module_path.parent / f"{module_path.name}.py").exists():
            return True

    # 尝试使用 importlib 检查（可能会导入模块，谨慎使用）
    try:
        spec = importlib.util.find_spec(top_level)
        return spec is not None
    except (ImportError, ModuleNotFoundError, ValueError):
        return False
    except Exception:
        # 其他异常，假设模块存在（避免误报）
        return True


def main():
    root = Path.cwd()
    config = load_config()

    # 获取白名单路径
    check_paths = config.get("check_paths", [])
    if not check_paths:
        print("⚠️  配置文件中未指定 check_paths")
        print("   请编辑 .pydev/config.yaml 添加检查路径")
        sys.exit(1)

    # 获取排除目录
    exclude_dirs = set(config.get("exclude_dirs", []))

    print(f"检查路径: {', '.join(check_paths)}")
    print(f"排除目录: {', '.join(sorted(exclude_dirs))}\n")

    all_issues = []
    checked_count = 0

    # 只检查白名单中的路径
    for check_path in check_paths:
        path = root / check_path
        if not path.exists():
            print(f"⚠️  路径不存在: {check_path}")
            continue

        for file in path.rglob("*.py"):
            if should_exclude(file, exclude_dirs):
                continue

            checked_count += 1

            # 检查相对导入
            relative_issues = check_relative_imports(file)
            for line_no, issue_type, detail in relative_issues:
                all_issues.append((file, line_no, issue_type, detail))

            # 检查模块是否存在
            module_issues = check_module_exists(file, root)
            for line_no, issue_type, detail in module_issues:
                all_issues.append((file, line_no, issue_type, detail))

    print(f"已检查 {checked_count} 个文件\n")

    if all_issues:
        print("❌ 发现问题:\n")

        # 按问题类型分组
        by_type = {}
        for file, line_no, issue_type, detail in all_issues:
            if issue_type not in by_type:
                by_type[issue_type] = []
            by_type[issue_type].append((file, line_no, detail))

        # 显示相对导入问题
        if "relative_import" in by_type:
            print("📌 相对导入（禁止使用）:")
            for file, line_no, detail in by_type["relative_import"]:
                rel_path = file.relative_to(root)
                print(f"  {rel_path}:{line_no} - {detail}")
            print()

        # 显示模块不存在问题
        if "module_not_found" in by_type:
            print("📌 模块不存在:")
            for file, line_no, detail in by_type["module_not_found"]:
                rel_path = file.relative_to(root)
                print(f"  {rel_path}:{line_no} - {detail}")
            print()

        # 显示语法错误
        if "syntax_error" in by_type:
            print("📌 语法错误:")
            for file, line_no, detail in by_type["syntax_error"]:
                rel_path = file.relative_to(root)
                print(f"  {rel_path}:{line_no} - {detail}")
            print()

        # 显示解析错误
        if "parse_error" in by_type:
            print("📌 解析错误:")
            for file, line_no, detail in by_type["parse_error"]:
                rel_path = file.relative_to(root)
                print(f"  {rel_path} - {detail}")
            print()

        print(f"共 {len(all_issues)} 处问题")
        sys.exit(1)
    else:
        print("✓ 未发现问题")
        sys.exit(0)


if __name__ == "__main__":
    main()
