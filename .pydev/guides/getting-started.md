# PyDev 快速开始

> 自动生成于 2026-09-21

## PyDev 命令

### `/pydev:style`

查看代码风格规范。开发前必读。

```
/pydev:style
```

### `/pydev:resource`

查找项目资源，避免重复造轮子。

```
/pydev:resource            # 列出所有资源
/pydev:resource database   # 查看数据库资源
/pydev:resource cache      # 查看缓存资源
```

### `/pydev:arch`

查看架构约束，确保代码符合项目架构。

```
/pydev:arch
```

### `/pydev:check`

运行代码检查。

```
/pydev:check           # 运行所有检查
/pydev:check imports   # 只检查导入
```

### `/pydev:fix`

自动修复问题。

```
/pydev:fix           # 修复所有问题
/pydev:fix imports   # 只修复导入问题
```

### `/pydev:guide`

查看开发指南。

```
/pydev:guide best-practices     # 最佳实践
```

## 开发流程

### 1. 开始新功能前

```
/pydev:style      # 阅读代码规范
/pydev:arch       # 了解架构约束
```

### 2. 编写代码时

```
/pydev:resource   # 查找可用资源
```

需要数据库？查看 `database.md` 了解 `DatabaseManager`、`UnitOfWork`、`BaseRepository`。

需要缓存？查看 `cache.md` 了解 `RedisClient`。

### 3. 完成后

```
/pydev:check      # 检查代码
/pydev:fix        # 自动修复
```

## 检查白名单

PyDev 只检查以下目录：
- `backend/boagent`
- `backend/tests`

自动排除虚拟环境（`.venv`、`venv`）和构建目录。

## 配置文件位置

```
.pydev/
├── config.yaml          # 核心配置
├── style/
│   └── python-style.md  # 代码风格
├── arch/
│   └── framework.md     # 架构约束
├── resources/
│   ├── database.md      # 数据库资源
│   └── cache.md         # 缓存资源
└── guides/
    ├── getting-started.md
    └── best-practices.md
```

## 下一步

查看最佳实践：

```
/pydev:guide best-practices
```
