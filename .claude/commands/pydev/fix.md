---
name: "PyDev: Fix"
description: "自动修复常见的代码规范问题"
category: PyDev
tags: [pydev, fix, auto-fix]
---

自动修复常见的代码规范问题。

## 执行逻辑

1. 读取 `.pydev/fixes.md` 获取修复规则
2. 按优先级执行修复
3. 报告修复结果

## 配置文件

在 `.pydev/fixes.md` 中配置修复规则：

```markdown
## 修复规则

### 规则 1: 相对导入 → 绝对导入
优先级: high
检测: AST 检查 ImportFrom.level > 0
修复: 转换为绝对导入

### 规则 2: 导入排序
优先级: medium
修复: 执行 isort 或 ruff
```

## 输出格式

```
=== 执行自动修复 ===

[1/5] 相对导入 → 绝对导入
✓ 修复 5 处
  - backend/app/main.py:3
  - backend/app/service.py:10

[2/5] 导入排序
✓ 修复 3 处

[3/5] 代码格式化
✓ 格式化 12 个文件

[4/5] 架构约束违规
✗ 需要手动修复 2 处:
  - backend/modules/posts/service.py:15
    直接导入其他模块
    建议: 使用 shared.PublicCapability

---
总结:
✓ 自动修复: 20 处
✗ 需要手动修复: 2 处
```

## AI 行为

执行修复后，AI 应该：
1. **总结修复情况**，区分已修复和未修复
2. 对于未修复的问题，**详细解释**原因和手动修复方法
3. **验证修复结果**，可以运行 `/pydev:check` 确认
