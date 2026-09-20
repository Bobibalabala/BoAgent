# 前端环境搭建指南

本文档适用于新加入项目的开发者，涵盖前端环境的完整搭建流程。

## 技术栈

- **框架：** React 18 + TypeScript
- **构建工具：** Vite 5
- **包管理器：** pnpm（必须使用 pnpm，不要用 npm/yarn）
- **CSS 框架：** Tailwind CSS v4
- **路由：** React Router v6
- **UI 组件：** Radix UI

## 环境要求

- Node.js >= 18.0.0
- pnpm >= 8.0.0

## 安装步骤

### 1. 安装 pnpm

如果尚未安装 pnpm：

```bash
npm install -g pnpm
```

### 2. 安装依赖

在项目根目录运行：

```bash
pnpm install
```

**注意：** 必须使用 `pnpm install`，不要使用 `npm install` 或 `yarn install`。项目使用 pnpm workspace 管理 monorepo，其他包管理器会导致依赖冲突。

### 3. 启动开发服务器

**推荐使用启动脚本：**

```bash
# 启动前后端服务（后端 8888，前端 7777）
./scripts/boagent.sh start

# 或仅启动前端
./scripts/boagent.sh start frontend

# 自定义端口
./scripts/boagent.sh start --frontend-port 8080
```

**或手动启动前端：**

```bash
cd frontend/apps/web
pnpm dev
```

默认运行在 `http://localhost:7777`（如果端口被占用，Vite 会自动尝试其他端口）。

## 目录结构

```
frontend/
└── apps/
    └── web/              # 主前端应用
        ├── src/
        │   ├── components/   # React 组件
        │   ├── pages/        # 页面组件
        │   ├── index.css     # 全局样式（含 Tailwind 配置）
        │   └── main.tsx      # 应用入口
        ├── postcss.config.js # PostCSS 配置（Tailwind v4 必需）
        └── package.json
```

## 依赖版本管理

**重要：** 本项目使用**精确版本号**锁定所有依赖，`package.json` 中不使用 `^` 或 `~` 前缀。

原因：
- Tailwind v4 等工具在小版本升级中可能引入不兼容变更
- 精确版本确保所有开发者和 CI 环境使用相同依赖
- 防止自动升级导致的构建失败

**升级依赖：**
```bash
# 检查可更新的包
pnpm outdated

# 手动升级特定包
pnpm update <package-name> --latest

# 重新安装所有依赖
pnpm install
```

升级后务必测试构建和运行是否正常。

## 常见问题

### pnpm install 失败

**问题：** `ERR_PNPM_FETCH_*` 或网络超时

**解决：**
```bash
# 清理缓存
pnpm store prune

# 重新安装
pnpm install
```

### Vite 启动失败

**问题：** `Port 7777 is already in use`

**解决：**
```bash
# 查找占用端口的进程
lsof -ti:7777

# 杀死进程
lsof -ti:7777 | xargs kill
```

或者在 `vite.config.ts` 中修改端口：
```typescript
export default defineConfig({
  server: {
    port: 8080  // 改为其他端口
  }
})
```

### TypeScript 类型错误

**问题：** 编辑器显示类型错误但代码能运行

**解决：**
```bash
# 重启 TypeScript 服务器（VS Code）
Cmd+Shift+P -> "TypeScript: Restart TS Server"

# 或手动检查类型
pnpm exec tsc --noEmit
```

### CSS 样式不生效

参见 [`docs/tailwind-v4.md`](./tailwind-v4.md) 了解 Tailwind v4 特定问题。

## 构建生产版本

```bash
cd frontend/apps/web
pnpm build
```

产物输出到 `dist/` 目录。

预览生产构建：
```bash
pnpm preview
```

## 相关文档

- [Tailwind v4 配置说明](./tailwind-v4.md) - 必读，避免常见配置错误
- [技术栈总览](./stack.md)
- [前端代码规范](../.cursor/rules/frontend.mdc)
