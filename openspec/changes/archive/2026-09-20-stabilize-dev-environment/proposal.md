## Why

开发环境不稳定导致效率损失和新人上手困难。前端依赖版本未锁定可能导致自动升级引发兼容性问题（如今天的 Tailwind v4 PostCSS 配置问题），启动脚本缺少端口检查导致启动失败时错误信息不明确，配置分散在多处增加维护成本。需要建立稳定的开发环境基础设施。

## What Changes

- 锁定前端核心依赖版本（移除 package.json 中的 ^ 和 ~）
- 补充前端配置文档（Tailwind v4、PostCSS、环境搭建）并在 CLAUDE.md 中添加强制检查提示
- 启动脚本添加端口占用检查，给出明确的清理提示
- 启动脚本使用硬编码默认端口，支持命令行参数覆盖

## Capabilities

### New Capabilities
- `dev-environment-stability`: 开发环境稳定性保障机制，包括依赖锁定、配置文档、启动检查

### Modified Capabilities
<!-- 无需修改现有 capabilities -->

## Impact

**新增文件：**
- `docs/frontend-setup.md` - 前端环境搭建指南
- `docs/tailwind-v4.md` - Tailwind v4 配置说明和常见问题

**修改文件：**
- `frontend/apps/web/package.json` - 锁定依赖版本
- `scripts/boagent.sh` - 添加端口检查，使用硬编码默认端口
- `CLAUDE.md` - 添加前端配置检查提示

**无影响：**
- 不改变现有功能
- 不影响生产环境
- 纯开发体验优化
