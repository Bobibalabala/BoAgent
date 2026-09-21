# PyDev 初始化报告

生成时间：2026-09-21

## 扫描的规则文档

- ✓ CLAUDE.md (173 行)
- ✓ .cursor/rules/backend.mdc (400+ 行)
- ✓ backend/boagent/modules/modules.md (200 行)
- ✓ docs/architecture.md
- ✓ docs/stack.md

## 项目信息

- **项目名称**: BoAgent
- **项目类型**: FastAPI
- **Python 版本**: 3.12
- **架构模式**: 模块化单体 + 整洁架构

## 提取的规则

### 代码风格 (8 条)

- 禁止相对导入，必须使用绝对导入
- 异步方法以 'a' 开头命名
- 公开函数必须有类型注解
- 使用 Python 3.12 新式语法（`list[str]`, `str | None`）
- 模块、函数、变量用 `snake_case`
- 类用 `PascalCase`
- 常量用 `UPPER_SNAKE_CASE`
- 使用 `__all__` 明确导出

### 架构约束 (12 条)

- 模块化单体架构：单个 FastAPI 进程，按业务竖切模块
- 整洁架构分层：presentation → application → domain → infrastructure
- 依赖只朝里，外层可以调内层
- 模块间不直接导入，通过 `public.py` + `shared.py`
- 仓储继承 `BaseRepository`，只操作单表
- Service 层组合仓储，使用 `UnitOfWork`
- 推荐使用异步方法
- 只读查询可以跨表 JOIN
- 核心层直接使用，不要重新封装
- CRUD 不必硬造 `domain/`
- 没有表就不建 `infrastructure/`
- 不要预建空模块

### 项目资源 (3 个)

- **DatabaseManager** (`boagent.core.infra.database`) - 数据库引擎和连接池管理
- **UnitOfWork** (`boagent.core.infra.database`) - 事务边界管理
- **BaseRepository** (`boagent.core.infra.database`) - 仓储基类
- **RedisClient** (`boagent.core.infra.cache`) - Redis 缓存管理器
- **JWT/加密工具** (`boagent.core.security`) - 认证相关

### 检查规则 (2 条)

- 完成后端开发后必须运行 `python3 scripts/check_imports.py`
- 预期退出码 0，只修复 ❌ 错误

### 工作流规范 (4 条)

- 所有功能开发必须编写测试用例
- 测试与代码同一份提交
- Git 提交格式：`type(scope): 摘要`
- 不要包含 `Co-Authored-By:`

## 检查白名单

用户确认的检查路径：
- `backend/boagent` (58 个 Python 文件)
- `backend/tests` (测试文件)

排除目录：
- .venv, venv, __pycache__, .git, node_modules, dist, build

## 已生成的配置

- ✓ `.pydev/config.yaml` - 核心配置（检查白名单）
- ✓ `.pydev/style/python-style.md` - 代码风格规范
- ✓ `.pydev/arch/framework.md` - 架构约束
- ✓ `.pydev/resources/database.md` - 数据库资源
- ✓ `.pydev/resources/cache.md` - Redis 缓存资源
- ✓ `.pydev/guides/getting-started.md` - 快速开始
- ✓ `.pydev/guides/best-practices.md` - 最佳实践
- ✓ `.pydev/scripts/check_relative_imports.py` - 导入检查脚本

## 下一步

运行以下命令开始使用 PyDev：

```bash
/pydev:style       # 查看代码规范
/pydev:arch        # 查看架构约束
/pydev:resource    # 查看项目资源
/pydev:check       # 运行代码检查
```

## 注意事项

1. 所有检查只在白名单目录中运行（`backend/boagent`, `backend/tests`）
2. 自动排除虚拟环境和构建目录
3. 配置文件都是 Markdown/YAML 格式，可以直接编辑
4. 如需修改检查路径，编辑 `.pydev/config.yaml` 的 `check_paths`
