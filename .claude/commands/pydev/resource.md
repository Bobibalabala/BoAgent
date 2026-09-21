---
name: "PyDev: Resource"
description: "查找项目中的资源（数据库、缓存、认证等），避免重复造轮子"
category: PyDev
tags: [pydev, resource, tools]
---

查找项目中已有的资源（基础设施、工具、模块等），避免重复造轮子。

## 命令格式

```
/pydev:resource              # 列出所有可用资源类型
/pydev:resource <type>       # 查看特定类型的资源
```

## 执行逻辑

### 无参数（列出类型）

1. 扫描 `.pydev/resources/` 目录
2. 列出所有 `.md` 文件（排除 `_template.md`）
3. 显示每个资源类型的简短描述

### 有参数（查看资源）

1. 读取 `.pydev/resources/<type>.md`
2. 解析资源信息
3. 展示资源列表和使用示例

## 输出格式

```
=== 数据库相关资源 ===

1. DatabaseManager
   位置: myproject.core.database.DatabaseManager
   用途: 管理数据库连接和会话生命周期
   
   使用示例:
   ```python
   from myproject.core.database import DatabaseManager
   
   db = DatabaseManager()
   await db.astartup()
   ```

2. BaseRepository
   位置: myproject.core.database.BaseRepository
   用途: 仓储基类，提供标准 CRUD 方法
   ...

---
提示：优先使用上述资源，而不是直接使用第三方库。
```

## AI 行为

查找资源后，AI 应该：
1. **优先使用**项目现有资源，而不是直接使用第三方库
2. 如果资源不满足需求，**报告**给用户而不是自己实现
3. 使用资源时**严格遵守**示例和注意事项
