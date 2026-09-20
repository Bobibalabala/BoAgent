# BoAgent Web

BoAgent 平台的前端应用。

## 技术栈

- **框架**: React 18 + TypeScript
- **构建工具**: Vite 5
- **样式**: Tailwind CSS + shadcn/ui
- **路由**: React Router v6
- **图标**: Lucide React
- **状态管理**: Zustand（已安装，待使用）

## 开发

### 环境变量

复制 `.env.example` 为 `.env` 并根据需要修改：

```bash
cp .env.example .env
```

主要环境变量：
- `VITE_PORT`: 开发服务器端口（默认 7777）
- `VITE_API_BASE_URL`: 后端 API 地址（默认 http://localhost:7778/api/v1）

### 启动开发服务器

```bash
pnpm dev
```

应用将在 http://localhost:7777 启动。

### 构建生产版本

```bash
pnpm build
```

构建产物位于 `dist/` 目录。

### 预览生产构建

```bash
pnpm preview
```

## 目录结构

```
src/
├── components/
│   ├── ui/              # shadcn/ui 组件
│   └── layout/          # 布局组件（Header、Sidebar、Layout）
├── pages/               # 页面组件
├── shared/
│   ├── providers/       # 全局 Provider（主题等）
│   └── utils/           # 工具函数（cn、api）
├── App.tsx              # 应用根组件
├── main.tsx             # 应用入口
└── index.css            # 全局样式和主题变量
```

## API 请求

使用 `src/shared/utils/api.ts` 封装的工具函数：

```typescript
import { api } from '@/shared/utils/api'

// GET 请求
const data = await api.get('/users')

// POST 请求
const result = await api.post('/users', { name: 'Alice' })

// PUT 请求
await api.put('/users/1', { name: 'Bob' })

// DELETE 请求
await api.delete('/users/1')
```

API 基础地址从环境变量 `VITE_API_BASE_URL` 读取。

## 主题系统

使用 CSS 变量实现亮色/暗色主题切换：

- 主色调：紫色 `hsl(262, 83%, 58%)`
- 暗色背景：深灰 `hsl(240, 10%, 6%)`
- 通过顶栏的主题切换按钮切换
- 主题偏好存储在 localStorage

## 代码规范

遵循 `.cursor/rules/frontend.mdc` 规范：

- 使用单引号，无分号
- 组件用 `function` 声明
- 路径别名 `@/` 指向 `src/`
- TypeScript 严格模式
- 禁止使用 `any`

## 组件库

使用 shadcn/ui，通过以下命令添加新组件：

```bash
pnpm dlx shadcn@latest add <component-name>
```

已安装组件：
- Button
- Card
- Input
