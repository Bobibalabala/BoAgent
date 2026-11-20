## 1. Skill Protocol Contract

- [x] 1.1 强化 `ContextManager` 的 Skill catalog 系统提示，明确仅允许当前 workspace 文件工具和 `/skills/<skill_id>/SKILL.md`，禁止 `skills://`、`skills__list`、`tools.skills__list`、猜测路径和未注册工具。
- [x] 1.2 增加上下文提示测试，验证支持协议、禁止协议和未绑定 Skill 的处理要求均出现在 Agent context 中。

## 2. SSE Error Boundary

- [x] 2.1 在 execution SSE 转换层实现窄匹配的 Skill 资源错误识别，区分 `Resource not found` 与 Skill URI/外部 Skill 工具标记。
- [x] 2.2 对 standalone 和 mixed assistant 内容进行归一化，隐藏原始 URI、内部工具名和原始错误，并生成稳定的用户可见 Skill 不可用提示。
- [x] 2.3 为被抑制的内部错误增加结构化 error 日志，包含 session、turn、message 和错误分类，不改变 SSE envelope 结构。
- [x] 2.4 确保流式 delta、completion、turn terminal 事件在归一化后仍保持现有 SSE 协议和消息累计语义。

## 3. Verification

- [x] 3.1 增加 SSE 测试覆盖 standalone Skill resource error、mixed answer、普通文本保留和事件结构兼容性。
- [x] 3.2 运行 execution/context 相关后端测试和导入检查，确认无新增依赖与回归。
- [x] 3.3 检查实现与 proposal、design、specs 对齐，并记录无法在本地验证的真实模型/provider 行为。
