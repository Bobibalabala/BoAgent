## 1. 模型目录与生图探测

- [x] 1.1 扩展模型能力与探测结果 schema，支持 `image_generation` operation 和生图模型类型，并保持旧模型 JSON 兼容
- [x] 1.2 实现 OpenAI-compatible Images API adapter，支持 URL/base64 返回、超时、响应大小限制和错误脱敏
- [x] 1.3 实现生图探测：验证格式/字节/像素限制，区分 supported、unsupported、error、skipped
- [x] 1.4 修复能力确认服务：调用探测依据校验，阻止确认未探测或未支持的 image_generation 能力
- [x] 1.5 编写模型管理探测、确认、失败和敏感信息脱敏测试
- [x] 1.6 更新 `docs/modules/models/api.md` 与 `docs/modules/models/tables.md`

## 2. Agent 角色模型配置与发布

- [x] 2.1 定义并规范化唯一的 `models.chat` / `models.image_generation` 配置，拒绝旧 `model_id` 和扁平参数格式
- [x] 2.2 更新 Agent CRUD schema、service、ORM 映射和 API 响应，统一使用角色化配置
- [x] 2.3 更新 Agent 发布快照、rollback 和 runtime spec materializer，模型凭据只在可信 runtime spec 中保留加密值
- [x] 2.4 发布时校验角色引用、模型类型、enabled/deleted 状态和 confirmed capability
- [x] 2.5 为角色化配置、快照冻结和发布校验编写测试
- [x] 2.6 更新 `docs/modules/agents/api.md` 与 `docs/modules/agents/tables.md`
- [x] 2.7 新增 Alembic migration 删除 `boagent_agents.model_id`，同步移除 ORM 映射并说明旧数据手动清理
- [x] 2.8 为 Agent 模型配置补充 thinking 缺省关闭语义：未提供 `thinking` 时由执行装配显式注入 disabled，显式 enabled/effort 保持不变，并增加回归测试

## 3. Scoped 生图工具与附件存储

- [x] 3.1 实现受信任生成图片资产入口，写入 `boagent/images/{asset_id}` 并复用现有图片校验规则，不写入用户上传附件
- [x] 3.2 实现 execution-scoped `image_generation` 工具工厂，传入模型凭据和当前 Turn 资产写入上下文
- [x] 3.3 AgentAssembler 仅在 spec 有生图模型角色时自动装配工具，并在执行前重新校验模型状态/能力
- [x] 3.4 生成结果写入 `boagent/images/{asset_id}`，登记当前 Turn `assets` 元数据，返回安全 `asset_id` image block，不暴露 provider URL/base64
- [x] 3.5 明确工具失败、取消和 Turn 未正式完成时的 staged 附件行为，遵守现有对象存储生命周期契约
- [x] 3.6 编写 adapter、工具装配、鉴权范围、图片验证、存储失败和模型状态变化测试
- [x] 3.7 将 AICore 生图 adapter 迁移到 `core/aicore/media/`，新增媒体基础类型、按能力协议和边界文档

## 4. SSE、会话历史与前端

- [x] 4.1 扩展执行事件与 Turn answer 聚合，持久化有序 `image` block 和对应附件快照
- [x] 4.2 确保 published/debug SSE 的 message completion 和重连/历史读取保留安全 image block
- [x] 4.3 更新 Agent 编辑器，按模型能力选择可选 image_generation 角色及角色参数
- [x] 4.4 更新 Agent 表单类型、store、service 和测试，覆盖新旧模型配置兼容
- [x] 4.5 更新会话/调试面板与历史页面，通过现有鉴权接口展示生成图片
- [x] 4.6 编写 SSE、持久化、历史回放及前端图片渲染测试

## 5. 集成验证与文档

- [x] 5.1 添加 OpenSpec 测试规范 `specs/image-generation/tests.md`，列明策略、可运行案例和配置
- [x] 5.2 更新必要的模块设计/API 文档，说明 OpenAI-compatible 请求限制、资产引用和权限边界
- [x] 5.3 运行后端导入检查及全部非集成 pytest
- [x] 5.4 运行前端相关 Vitest、TypeScript 检查和生产构建
- [x] 5.5 运行 OpenSpec validate 并修复规格/产物问题
