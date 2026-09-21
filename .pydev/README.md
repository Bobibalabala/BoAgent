# PyDev 配置目录

本目录包含项目的 PyDev 配置。

## 目录结构

```
.pydev/
├── README.md           # 本文件
├── style/              # 代码风格配置
├── resources/          # 项目资源文档
├── arch/               # 架构约束
├── guides/             # 开发指南
└── scripts/            # 辅助脚本
```

## 快速开始

### 自动初始化（推荐）

```bash
/pydev:init
```

AI 会自动扫描项目并生成配置。

### 手动配置

1. 复制 `style/python-style.example.md` 为 `style/python-style.md`
2. 编辑 `style/python-style.md` 填写代码风格
3. 按需添加 `resources/*.md` 记录项目资源

## 可用命令

- `/pydev:init` - 自动扫描生成配置
- `/pydev:style` - 查看代码风格
- `/pydev:resource` - 查找项目资源
- `/pydev:arch` - 查看架构约束
- `/pydev:check` - 执行代码检查
- `/pydev:fix` - 自动修复问题
- `/pydev:guide` - 查看开发指南

## 配置文件说明

### style/python-style.md
定义项目的 Python 代码风格：导入、命名、类型标注、注释等。

### resources/*.md
记录项目中的基础设施工具，避免重复造轮子。

### arch/framework.md
定义项目的架构模式和约束。

### guides/*.md
开发指南和最佳实践。

### scripts/
辅助脚本，用于检查和修复。
