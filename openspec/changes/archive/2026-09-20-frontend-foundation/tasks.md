## 1. 项目初始化和依赖配置

- [x] 1.1 初始化 `frontend/apps/web/` Vite + React + TypeScript 项目
- [x] 1.2 配置 `pnpm-workspace.yaml` 包含 apps 和 packages
- [x] 1.3 安装核心依赖：react、react-dom、react-router-dom
- [x] 1.4 安装开发依赖：vite、typescript、@vitejs/plugin-react
- [x] 1.5 创建 `.env` 文件定义环境变量（VITE_PORT=7777)
- [x] 1.6 创建 `.env.example` 作为环境变量模板
- [x] 1.7 配置 `vite.config.ts` 从环境变量读取端口和路径别名 `@/`
- [x] 1.8 配置 `tsconfig.json` 启用 strict 模式和路径别名

## 2. Tailwind 和 shadcn/ui 配置

- [x] 2.1 安装 Tailwind CSS 和相关依赖（postcss、autoprefixer）
- [x] 2.2 创建 `tailwind.config.ts` 配置文件，设置 `darkMode: 'class'`
- [x] 2.3 创建 `postcss.config.js` 配置文件
- [x] 2.4 初始化 shadcn/ui，生成 `components.json` 配置
- [x] 2.5 配置 shadcn 使用 `@/components` 路径和自定义主题变量

## 3. 主题系统实现

- [x] 3.1 创建 `src/index.css` 定义全局样式和 Tailwind 指令
- [x] 3.2 在 `index.css` 中定义 CSS 变量：`:root` 亮色主题（紫色系 hsl(262, 83%, 58%)）
- [x] 3.3 在 `index.css` 中定义 CSS 变量：`.dark` 暗色主题（深灰背景 hsl(240, 10%, 6%)）
- [x] 3.4 配置专业工具型视觉参数：圆角 6px、字体 16px、间距系统
- [x] 3.5 创建 `src/shared/providers/ThemeProvider.tsx` 管理主题状态
- [x] 3.6 在 ThemeProvider 中实现 localStorage 持久化
- [x] 3.7 在 ThemeProvider 中实现 `toggleTheme` 方法切换 `dark` class

## 4. shadcn/ui 基础组件安装

- [x] 4.1 安装 Button 组件到 `src/components/ui/`
- [x] 4.2 安装 Card 组件到 `src/components/ui/`
- [x] 4.3 安装 Input 组件到 `src/components/ui/`
- [x] 4.4 创建 `src/shared/utils/cn.ts` 工具函数（class 合并）

## 5. 布局组件实现

- [x] 5.1 创建 `src/components/layout/AppHeader.tsx` 顶栏组件
- [x] 5.2 在 AppHeader 中添加 BoAgent 品牌标识（左侧）
- [x] 5.3 在 AppHeader 中添加主题切换按钮（右侧）
- [x] 5.4 安装 lucide-react 图标库
- [x] 5.5 创建主题切换按钮组件使用 Sun/Moon 图标
- [x] 5.6 创建 `src/components/layout/AppSidebar.tsx` 侧边栏占位组件
- [x] 5.7 创建 `src/components/layout/AppLayout.tsx` 主布局容器
- [x] 5.8 在 AppLayout 中实现组合模式（接受 header、sidebar、children props）
- [x] 5.9 实现布局响应式行为（桌面/平板断点适配）

## 6. 路由配置

- [x] 6.1 创建 `src/pages/index.tsx` 欢迎页组件
- [x] 6.2 在欢迎页展示 BoAgent 品牌和说明文字
- [x] 6.3 在欢迎页添加主题展示区域（Button、Card、Input 组件示例）
- [x] 6.4 创建 `src/pages/404.tsx` 404 页面组件
- [x] 6.5 创建 `src/App.tsx` 配置 React Router
- [x] 6.6 在 App.tsx 中定义路由：`/` 指向欢迎页，`/*` 指向 404 页
- [x] 6.7 在 App.tsx 中包裹 ThemeProvider

## 7. 入口文件和开发环境验证

- [x] 7.1 创建 `src/main.tsx` 应用入口
- [x] 7.2 创建 `index.html` 根 HTML 模板
- [x] 7.3 在 package.json 添加 dev、build、preview 脚本
- [x] 7.4 启动开发服务器验证端口 7777 可访问
- [x] 7.5 验证主题切换功能正常工作
- [x] 7.6 验证暗色模式 localStorage 持久化
- [x] 7.7 验证紫色主色调和视觉参数正确应用
- [x] 7.8 验证热更新功能正常

## 8. 代码规范和文档

- [x] 8.1 验证 TypeScript 严格模式无错误
- [x] 8.2 验证所有组件使用单引号和无分号（符合前端规范）
- [x] 8.3 验证路径别名 `@/` 正常工作
- [x] 8.4 在 `frontend/apps/web/README.md` 添加开发说明
- [x] 8.5 验证项目符合 `.cursor/rules/frontend.mdc` 规范
