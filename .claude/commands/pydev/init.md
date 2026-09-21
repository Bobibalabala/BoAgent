---
name: "PyDev: Init"
description: "自动扫描项目并生成 PyDev 配置"
category: PyDev
tags: [pydev, init, setup]
---

扫描项目代码，自动生成 PyDev 框架配置。

## 使用场景

- 首次将 PyDev 应用到现有项目
- 快速生成初始配置
- 让 AI 自动发现项目规范和资源

## 执行步骤

### 1. 检测项目环境

扫描项目：
- 检测项目类型（Django / FastAPI / Flask / 通用）
- 检测 Python 版本
- 检测依赖（requirements.txt / pyproject.toml / Pipfile）
- 检测目录结构

### 2. 分析代码风格

从现有代码中推断规范：
- 导入风格（绝对/相对导入比例）
- 命名规范（snake_case / camelCase 使用情况）
- 类型标注使用情况
- 文档字符串风格
- 代码格式（使用的工具：black / ruff / flake8）

生成 `.pydev/style/python-style.md`

### 3. 发现项目资源

扫描常见模式，发现资源：

#### 数据库资源
- 搜索 ORM 相关代码（SQLAlchemy / Django ORM / Tortoise）
- 查找 `DatabaseManager` / `BaseRepository` 类
- 查找数据库连接配置
- 生成 `.pydev/resources/database.md`

#### 缓存资源
- 搜索 Redis / 缓存相关代码
- 查找 `RedisClient` / `CacheManager` 类
- 生成 `.pydev/resources/cache.md`

#### 认证资源
- 搜索 JWT / 认证相关代码
- 查找密码哈希、token 生成函数
- 生成 `.pydev/resources/auth.md`

#### 存储资源
- 搜索 S3 / 文件存储相关代码
- 查找文件上传/下载工具
- 生成 `.pydev/resources/storage.md`

### 4. 识别架构模式

分析项目结构，推断架构：

#### 检测模块化单体
特征：
- 有 `modules/` 或 `apps/` 目录
- 模块内有 `presentation/` `application/` `domain/` `infrastructure/`
- 有 `shared.py` 或类似的跨模块调用入口
- 有 `public.py` 或 `ports/`

生成 `.pydev/arch/framework.md`（模块化单体）

#### 检测整洁架构
特征：
- 有 `adapters/` `application/` `domain/` 目录
- 有 `ports/` 目录

生成 `.pydev/arch/framework.md`（整洁架构）

#### 检测简单分层
特征：
- 有 `api/` `services/` `repositories/` 目录

生成 `.pydev/arch/framework.md`（简单分层）

### 5. 发现检查脚本

扫描项目中已有的检查工具：
- 查找 `scripts/check_*.py`
- 检测 `pyproject.toml` / `setup.cfg` / `.flake8` 等配置
- 识别使用的工具（mypy / ruff / black / flake8）

更新 `.pydev/commands/check.md`

### 6. 生成开发指南

基于项目特点生成基础指南：
- `.pydev/guides/getting-started.md` - 项目结构说明、开发环境设置
- `.pydev/guides/best-practices.md` - 从代码中提取的常见模式

---

## 输出格式

```
=== 开始初始化 PyDev 框架 ===

[1/6] 检测项目环境
✓ 项目类型: FastAPI
✓ Python 版本: 3.12
✓ 依赖管理: pyproject.toml
✓ 项目结构: backend/

[2/6] 分析代码风格
✓ 扫描 120 个 Python 文件
✓ 检测到绝对导入（100%）
✓ 检测到 snake_case 命名
✓ 类型标注使用率: 85%
✓ 生成: .pydev/style/python-style.md

[3/6] 发现项目资源
✓ 数据库: 找到 DatabaseManager, BaseRepository, UnitOfWork
✓ 缓存: 找到 RedisClient
✓ 认证: 找到 JWT 工具, 密码哈希函数
✓ 生成: .pydev/resources/database.md
✓ 生成: .pydev/resources/cache.md
✓ 生成: .pydev/resources/auth.md

[4/6] 识别架构模式
✓ 检测到模块化单体架构
  - 模块: users, posts, comments, agents, tools
  - 分层: presentation, application, domain, infrastructure
  - 跨模块: shared.py + PublicCapability 模式
✓ 生成: .pydev/arch/framework.md

[5/6] 发现检查脚本
✓ 找到: scripts/check_imports.py
✓ 检测到 mypy 配置
✓ 检测到 ruff 配置

[6/6] 生成开发指南
✓ 生成: .pydev/guides/getting-started.md
✓ 生成: .pydev/guides/best-practices.md

---
初始化完成！

生成的文件:
- .pydev/style/python-style.md
- .pydev/resources/database.md
- .pydev/resources/cache.md
- .pydev/resources/auth.md
- .pydev/arch/framework.md
- .pydev/guides/getting-started.md
- .pydev/guides/best-practices.md

下一步:
1. 检查生成的文件，根据需要调整
2. 运行 /pydev:style 查看代码风格
3. 运行 /pydev:resource 查看发现的资源
4. 运行 /pydev:arch 查看识别的架构
```

---

## 命令变体

- `/pydev:init --dry-run` - 预览不生成
- `/pydev:init --force` - 覆盖已有文件
- `/pydev:init <scope>` - 只初始化特定部分（style/resources/arch/guides）

---

## AI 行为

执行初始化时，AI 应该：

1. **深度扫描** - 递归遍历所有 `.py` 文件，使用 AST 分析代码结构
2. **模式识别** - 识别常见的类名模式、目录结构模式、导入模式
3. **智能推断** - 从代码推断规范（不是猜测）
4. **生成质量** - 生成的文档应该立即可用，包含真实的代码示例
5. **可审查** - 清楚标注自动生成的内容，提醒用户审查和调整
