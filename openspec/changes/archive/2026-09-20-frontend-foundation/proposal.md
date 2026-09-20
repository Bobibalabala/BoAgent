## Why

前端目录结构存在但基本为空（仅有 .gitkeep 文件），缺少可运行的基础架构。需要建立统一的主题系统、基础组件和初始页面，为后续功能开发提供一致的视觉和技术基础。

## What Changes

- 搭建完整的前端开发环境（Vite + React + TypeScript）
- 建立 shadcn/ui 主题系统，配置专业工具型风格 + 紫色系主色调
- 实现亮色/暗色主题切换功能
- 创建基础布局组件（顶栏、侧边栏占位、页面容器）
- 实现初始欢迎页面，展示主题色和组件示例
- 配置路由系统（React Router）
- 建立前端工具函数和样式基础

## Capabilities

### New Capabilities
- `theme-system`: 主题系统，包含色彩方案、暗色/亮色模式切换、CSS 变量定义
- `layout-foundation`: 基础布局组件，包含可扩展的顶栏、侧边栏、页面容器结构
- `dev-environment`: 前端开发环境配置，包含 Vite、TypeScript、路由、状态管理的初始化

### Modified Capabilities
<!-- 无现有能力需要修改 -->

## Impact

- 新增 `frontend/apps/web/` 下的完整应用结构
- 新增 `frontend/packages/ui/` 下的共享 UI 组件
- 配置文件：`tailwind.config.ts`、`vite.config.ts`、`tsconfig.json`
- 依赖项：shadcn/ui 组件、React Router、Zustand、Lucide React
- 为后续所有前端功能开发提供基础设施
