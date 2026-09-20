# Tailwind CSS v4 配置说明

本项目使用 Tailwind CSS v4，与 v3 相比有重要变更。操作前端 CSS 前必读本文档。

## 核心变更

### 1. PostCSS 配置是必需的

**Tailwind v4 不再支持传统的 `tailwind.config.js`**，必须通过 PostCSS 插件配置。

当前配置位于 `frontend/apps/web/postcss.config.js`：

```javascript
export default {
  plugins: {
    '@tailwindcss/postcss': {},
  },
}
```

**注意：** 删除或修改此文件会导致 Tailwind 完全失效，Vite 构建时不会报错但样式不会生成。

### 2. CSS 导入方式变更

**v4 使用：** `@import "tailwindcss";`

在 `src/index.css` 中：

```css
@import "tailwindcss";

@layer base {
  /* 自定义基础样式 */
}
```

**不要使用 v3 的语法：**
```css
/* ❌ 错误 - v3 语法在 v4 中无效 */
@tailwind base;
@tailwind components;
@tailwind utilities;
```

### 3. CSS 变量和 @layer 规则

在 `@layer base` 中定义的 CSS 变量可以正常使用：

```css
@layer base {
  :root {
    --primary: 262 83% 58%;
  }
}
```

在组件中引用：
```tsx
<div className="bg-[hsl(var(--primary))]" />
```

### 4. @apply 指令的限制

Tailwind v4 对 `@apply` 的使用有更严格的限制：

**可以使用 @apply 的场景：**
```css
@layer base {
  body {
    @apply bg-background text-foreground;
  }
}
```

**不推荐在 @layer 外使用 @apply**（某些版本可能报错）：
```css
/* ⚠️  可能不工作 */
.my-class {
  @apply flex items-center;
}
```

**推荐做法：** 直接在 JSX 中使用 Tailwind 类名，避免过度使用 `@apply`。

## 常见问题排查

### 问题 1：样式完全不生效

**症状：** Tailwind 类名不起作用，页面无样式

**排查步骤：**

1. **检查 PostCSS 配置是否存在**
   ```bash
   ls frontend/apps/web/postcss.config.js
   ```
   
   如果不存在，创建：
   ```javascript
   export default {
     plugins: {
       '@tailwindcss/postcss': {},
     },
   }
   ```

2. **检查 index.css 导入语法**
   
   确认使用 `@import "tailwindcss";` 而非 `@tailwind` 指令。

3. **检查依赖版本**
   ```bash
   cd frontend/apps/web
   pnpm list tailwindcss @tailwindcss/postcss
   ```
   
   确保版本匹配（当前：`tailwindcss@4.3.3` 和 `@tailwindcss/postcss@4.3.3`）。

4. **清理缓存并重启**
   ```bash
   # 清理 Vite 缓存
   rm -rf frontend/apps/web/node_modules/.vite
   
   # 重启开发服务器
   pnpm dev
   ```

### 问题 2：自定义颜色或变量不生效

**症状：** `bg-[hsl(var(--primary))]` 等自定义颜色不显示

**原因：** CSS 变量未在 `@layer base` 中定义，或语法错误

**解决：**

检查 `src/index.css`，确保变量定义在 `@layer base` 内：

```css
@layer base {
  :root {
    --primary: 262 83% 58%;  /* HSL 值，不含 hsl() 包裹 */
  }
}
```

使用时：
```tsx
// ✓ 正确
<div className="bg-[hsl(var(--primary))]" />

// ✓ 或者在 base layer 中用 @apply
@layer base {
  .btn-primary {
    background-color: hsl(var(--primary));
  }
}
```

### 问题 3：@apply 指令报错

**症状：** 构建时提示 `@apply` 相关错误

**原因：** Tailwind v4 限制了 `@apply` 的使用场景

**解决：**

1. **优先使用 Tailwind 类名**
   ```tsx
   // ✓ 推荐
   <button className="flex items-center gap-2 px-4 py-2">
   
   // ⚠️  避免
   <button className="btn-custom">
   ```

2. **如果必须用 @apply，放在 @layer 中**
   ```css
   @layer components {
     .btn-custom {
       @apply flex items-center gap-2 px-4 py-2;
     }
   }
   ```

### 问题 4：升级到 v4 后样式错乱

**原因：** v3 配置文件残留或导入语法未更新

**解决：**

1. **删除 v3 配置文件**（如果存在）
   ```bash
   rm frontend/apps/web/tailwind.config.js
   rm frontend/apps/web/tailwind.config.ts
   ```

2. **更新 CSS 导入**
   
   将所有 `@tailwind` 指令改为 `@import "tailwindcss";`

3. **重新安装依赖**
   ```bash
   cd frontend/apps/web
   rm -rf node_modules pnpm-lock.yaml
   pnpm install
   ```

## 开发建议

### 1. 优先使用内联类名

```tsx
// ✓ 推荐 - 清晰、可维护
<div className="flex items-center gap-4 p-6 bg-slate-900 rounded-lg">
  <span className="text-white font-medium">Content</span>
</div>
```

### 2. 避免过度自定义 CSS

仅在以下场景使用自定义 CSS：
- 全局基础样式（字体、颜色变量）
- 复杂动画
- 第三方组件样式覆盖

### 3. 使用 CSS 变量管理主题

在 `@layer base` 中定义变量，便于主题切换：

```css
@layer base {
  :root {
    --background: 0 0% 100%;
    --foreground: 240 10% 3.9%;
  }

  .dark {
    --background: 240 10% 6%;
    --foreground: 0 0% 98%;
  }
}
```

## 相关资源

- [Tailwind CSS v4 官方文档](https://tailwindcss.com/docs)
- [PostCSS 插件说明](https://github.com/tailwindlabs/tailwindcss-postcss)
- [前端环境搭建](./frontend-setup.md)

## 版本升级注意

当升级 Tailwind CSS 版本时：

1. **同时升级相关包**
   ```bash
   pnpm update tailwindcss @tailwindcss/postcss --latest
   ```

2. **检查 Breaking Changes**
   
   查看 [官方更新日志](https://github.com/tailwindlabs/tailwindcss/releases)

3. **测试关键页面**
   
   确保样式无异常后再提交

4. **更新 package.json 版本号**
   
   本项目使用精确版本，手动更新版本号而非使用 `^` 前缀
