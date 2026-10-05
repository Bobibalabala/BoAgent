## Why

当前 Agent runtime spec 已固化模型名称、供应商和模型类型，但没有 `agent_type`，也没有模型 `base_url` 与 API Key，因此仅凭 spec 无法稳定重建可运行的 Agent 和大模型实例。现在需要补齐运行时快照契约，为后续 execution 模块实现“任意 spec.json → 可运行 Agent”提供完整、明确且安全的输入。

模型 API Key 属于敏感凭据。本变更将其作为 spec 的运行时必需信息纳入固化范围，但不以明文落盘；spec 保存与现有凭据加密机制兼容的密文，运行时由受控解密流程得到明文，并禁止在响应、日志和错误中泄露。

## What Changes

- 将 Agent 的 `agent_type` 写入 runtime spec 的 `agent_info`，使 spec 独立包含选择 Agent Creator 所需的信息。
- 将模型 `base_url` 写入 runtime spec，确保自定义 Provider 可以仅依据 spec 完成模型配置。
- 将模型 API Key 以加密密文形式写入 runtime spec；明确密文格式、加密边界和运行时解密要求，禁止明文 API Key 持久化。
- 更新 spec 生成、原子写入、启动重建和相关生命周期契约，使新增字段在所有生成路径保持一致。
- 保持本变更只涉及 runtime spec 的结构和生成/持久化，不实现 execution、Agent 实例化 API、会话、历史注入或具体执行接口。
- 增加针对字段完整性、空模型、加密凭据、敏感信息脱敏和向后不兼容结构的测试与文档说明。

## Capabilities

### New Capabilities
- `complete-agent-runtime-spec`: 定义包含 Agent 类型和完整模型连接信息（含加密 API Key）的 runtime spec 结构、生成、持久化及安全约束。

### Modified Capabilities
- `agent-runtime-spec`: 修改既有 runtime spec 的规范化 payload 要求，增加 `agent_info.agent_type`、模型 `base_url` 和加密 API Key 字段，并更新敏感信息约束。

## Impact

- 影响 `backend/boagent/modules/agents/infrastructure/spec_storage.py`、Agent/Model ORM 之间的 spec 组装逻辑及相关单元测试。
- 影响 `docs/modules/agents/api.md`、运行时 spec 相关 OpenSpec 规范；需要同步说明新字段和 API Key 的加密存储边界。
- 可能复用或扩展现有字段加密能力；生成 spec 的调用方需要提供加密/解密适配，而不改变 AICore 的模型创建职责。
- 这是 runtime spec 结构的兼容性变化：旧 spec 缺少新增必需字段时应被识别为不完整，而不能静默猜测或回退默认 Agent 类型。
