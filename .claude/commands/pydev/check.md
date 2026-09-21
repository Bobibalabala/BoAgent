---
name: "PyDev: Check"
description: "执行项目配置的代码规范检查脚本"
category: PyDev
tags: [pydev, check, validation]
---

执行项目配置的代码规范检查脚本。

## 执行逻辑

1. 读取 `.pydev/checks.md` 获取检查脚本列表
2. 依次执行每个脚本
3. 汇总结果
4. 如果有错误，建议运行 `/pydev:fix`

## 配置文件

在 `.pydev/checks.md` 中配置检查脚本：

```markdown
## 检查脚本

- python3 scripts/check_imports.py  # 导入检查
- mypy backend/  # 类型检查
- ruff check backend/  # 代码格式检查
```

## 输出格式

```
=== 执行代码检查 ===

[1/3] 导入检查
执行: python3 scripts/check_imports.py
✓ 通过

[2/3] 类型检查
执行: mypy backend/
✓ 通过

[3/3] 格式检查
执行: ruff check backend/
✗ 发现 5 个问题:
  - backend/app/main.py:10 - 行过长
  - backend/app/service.py:23 - 未使用的导入
  ...

---
总结:
✓ 通过: 2
✗ 失败: 1
共发现 5 个问题

建议: 运行 /pydev:fix 自动修复部分问题
```

## AI 行为

执行检查后，AI 应该：
1. **解读检查结果**，总结主要问题
2. **分类问题**：可自动修复 vs 需要手动修复
3. **提供修复建议**或运行 `/pydev:fix`
