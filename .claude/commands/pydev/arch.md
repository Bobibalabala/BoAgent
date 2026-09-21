---
name: "PyDev: Arch"
description: "查看项目的架构约束（分层规则、模块依赖等）"
category: PyDev
tags: [pydev, architecture, constraints]
---

查看项目的架构约束（分层规则、模块依赖、调用规范等）。

## 执行逻辑

1. 读取 `.pydev/arch/framework.md`
2. 加载架构约束到上下文
3. 显示架构摘要
4. AI 在编码时遵守这些约束

## 输出格式

```
=== 项目架构 ===

架构模式: 模块化单体（Modular Monolith）

目录结构:
  backend/
  ├── core/          # 进程底座
  └── modules/       # 业务模块
      ├── shared.py  # 跨模块调用入口
      └── <module>/
          ├── public.py
          ├── presentation/
          ├── application/
          ├── domain/
          └── infrastructure/

关键约束:

1. 依赖方向（模块内）
   presentation → application → domain / infrastructure

2. 跨模块调用
   ✓ A.application → shared → B.public
   ✗ A.application → B.public（直接）
   ✗ A.application → B.infrastructure（直接）

3. public.py 规范
   - 只提供只读查询为主
   - 不调用其他模块的 public
   - 不包含复杂业务逻辑

4. core 隔离
   - core 不导入 modules
   - modules 可以使用 core

---
详见: .pydev/arch/framework.md
```

## AI 行为

加载架构约束后，AI 应该：
1. **严格遵守**依赖方向和调用规则
2. 检测到违规时**主动修复**或**报告**
3. 新增代码时**自动归档**到正确的层级
4. 不确定时**优先查阅**架构约束
