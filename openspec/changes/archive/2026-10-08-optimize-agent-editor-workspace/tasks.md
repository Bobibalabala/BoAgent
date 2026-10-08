## 1. 依赖与默认值

- [x] 1.1 在 `frontend/apps/web/package.json` 中加入精确版本的 `react-markdown` 和 `remark-gfm`，使用 pnpm 更新 `frontend/pnpm-lock.yaml`
- [x] 1.2 在 Agent store 中提取中文系统提示词模板，并区分新建 Agent 默认值与已有 Agent 服务端值
- [x] 1.3 为新建、已有自定义提示词和已有空提示词补充 `stores.test.ts` 测试

## 2. Agent 编辑器布局与 Thinking 控件

- [x] 2.1 调整 `agent-editor.tsx` 的桌面布局和滚动边界，使配置导航固定、配置表单独立滚动并减少无效空白
- [x] 2.2 保持窄屏下配置与调试区域可用的纵向布局，验证没有横向溢出且调试 composer 仍固定在底部
- [x] 2.3 使用共享 `Switch` 替换 Thinking checkbox，接入受控状态、键盘操作、可访问名称和关闭时禁用 effort 控件的交互
- [x] 2.4 为编辑器导航、Switch、Thinking effort 和提示词模板补充页面交互测试

## 3. 调试状态与消息顺序

- [x] 3.1 修改 `useDebugSession.ts` 的事件聚合逻辑，确保 reasoning 首次创建时插入对应 assistant 之前，并聚合后续 reasoning 增量
- [x] 3.2 处理 reasoning 先于 `message.started` 到达的事件顺序，保持 assistant 占位、消息 ID 和现有 SSE/session 行为不变
- [x] 3.3 为 reasoning 顺序、增量聚合和异常事件顺序补充 `debug-state.test.ts` 测试
- [x] 3.4 在 `DebugPanel.tsx` 中实现首 token 等待状态，仅在运行中且没有正文/reasoning 时显示动态循环图标和可访问文本
- [x] 3.5 为等待状态在首个增量、取消、失败和完成时的显示行为补充组件测试

## 4. Reasoning 折叠交互

- [x] 4.1 将 reasoning 折叠控件改为 ChevronRight/ChevronDown，并统一 `collapsed` 初始值、本地展开状态和消息内容渲染
- [x] 4.2 为 reasoning disclosure 添加 `aria-expanded`、`aria-controls`、键盘操作和稳定内容 ID
- [x] 4.3 为默认折叠、展开、收起和流式增量期间保持展开状态补充测试

## 5. Markdown/GFM 渲染

- [x] 5.1 创建安全的 Markdown 展示组件，支持 assistant/reasoning 的 Markdown 与 GFM，禁止原始 HTML 执行
- [x] 5.2 在 AI 正式消息和 reasoning 消息中接入 Markdown 组件，完善代码块、列表、链接、表格和长内容的主题样式与溢出处理
- [x] 5.3 为标题、列表、代码块、GFM 表格、链接、原始 HTML 和不完整流式 Markdown 补充渲染测试

## 6. 验证与文档状态

- [x] 6.1 运行前端 Vitest 测试并修复失败用例（20 个测试文件，59 个测试通过）
- [x] 6.2 运行前端 TypeScript/Vite 生产构建并修复类型或构建问题
- [x] 6.3 对照 Agent 编辑器和调试工作区规格检查布局、可访问性、协议兼容性和 reduced-motion 行为
