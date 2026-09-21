---
name: "PyDev: Guide"
description: "查看开发指南和最佳实践"
category: PyDev
tags: [pydev, guide, best-practices]
---

查看开发指南和最佳实践。

## 命令格式

```
/pydev:guide                # 列出所有可用指南
/pydev:guide <topic>        # 查看特定主题的指南
```

## 执行逻辑

### 无参数（列出指南）

1. 扫描 `.pydev/guides/` 目录
2. 列出所有 `.md` 文件
3. 显示每个指南的标题和简短描述

### 有参数（查看指南）

1. 读取 `.pydev/guides/<topic>.md`
2. 显示完整内容

## 输出格式

```
=== 可用指南 ===

- getting-started: 新手开发指南
- best-practices: 最佳实践和设计模式
- troubleshooting: 常见问题和解决方案
- testing: 测试编写指南

使用方法: /pydev:guide <topic>
```

## AI 行为

查看指南后，AI 应该：
1. **理解指南内容**并在开发中应用
2. 遇到问题时**主动查阅** troubleshooting 指南
3. 不确定最佳实践时**参考** best-practices 指南
4. 向用户**推荐相关指南**
