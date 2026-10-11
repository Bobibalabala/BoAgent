## 1. 工具目录搜索接口

- [x] 1.1 为工具仓储与服务增加按名称/描述大小写不敏感部分匹配及分页查询，用户目录范围限定为未删除且 enabled=1 的工具，并保留 implementation_available=0 的记录
- [x] 1.2 扩展 `GET /api/v1/tools/` 的 keyword、page、page_size 参数和 `{items, total}` 响应，确保不暴露工具认证配置
- [x] 1.3 补充目录筛选、搜索匹配、分页、启用状态与实现不可用状态的后端测试
- [x] 1.4 同步工具管理 API 文档及 `tool-management` OpenSpec delta requirement

## 2. Agent 工具运行时快照

- [x] 2.1 在 Agent 应用服务中实现按 `tool_ids` 顺序读取、去重校验和可执行性校验，并统一构造 builtin / HTTP 运行时快照
- [x] 2.2 更新 Agent 创建、更新、复制、启动重建和发布路径，使 draft 与 published spec 各自从对应编辑态或不可变快照生成工具配置
- [x] 2.3 确保无效工具绑定或 spec 写入失败不会留下不一致的成功状态，且 spec 不包含明文工具凭据
- [x] 2.4 增加 Agent 服务与 spec storage 测试，验证 ID-only 编辑记录、draft 快照字段、失效绑定及发布快照不可变性
- [x] 2.5 增加执行装配测试，验证 spec 中 builtin 和 HTTP 工具快照可被直接实例化
- [x] 2.6 同步 Agent API/表文档、运行时 spec 文档及 `agent-runtime-spec` OpenSpec delta requirement

## 3. Agent 工具绑定界面

- [x] 3.1 更新前端工具目录服务、查询参数和类型，支持默认查询、模糊搜索和分页响应
- [x] 3.2 将 Agent 编辑页工具区替换为可滚动搜索列表，每项展示类型、描述、implementation_available 和基于 `tool_ids` 的 checkbox 状态
- [x] 3.3 仅允许选择 enabled=1 且 implementation_available=1 的工具；不可用实现仍可见但禁止新绑定，已绑定项可解除
- [x] 3.4 保持绑定变更仅更新本地 Agent `tool_ids`，保存时复用现有创建/更新 API，并呈现加载、空结果、失败、不可用和保存错误状态
- [x] 3.5 增加前端服务和组件测试，覆盖搜索请求、绑定勾选、不可用项限制、已有绑定及保存请求体
- [x] 3.6 同步 `agent-tool-binding` 与 `tool-management` OpenSpec delta requirement

## 4. 验证

- [x] 4.1 运行后端导入检查与非集成测试
- [x] 4.2 运行前端类型检查、相关测试及生产构建
- [x] 4.3 核对变更规格、API 文档和实现行为一致
