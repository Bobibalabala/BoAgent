## Context

当前 `AgentSpecStorage` 已能从 `AgentORM` 与 `ModelORM` 生成规范化 runtime spec，但 `agent_info` 缺少 `agent_type`，模型部分也只保存模型名称、Provider、类型和 Agent 参数。`ModelORM` 已将 API Key 以 Fernet 密文保存在 `api_key_ciphertext`，项目已有 `boagent.core.security.crypto` 的 `encrypt`/`decrypt` 能力。

本变更只完善 runtime spec 的结构和生成/持久化契约，不负责读取 spec、实例化模型或 Agent，也不引入 execution、API、会话和历史消息。生成出的 spec 必须包含足以描述模型连接的非敏感信息，并携带可由受控运行时解密的 API Key 密文。

## Goals / Non-Goals

**Goals:**

- 将 `AgentORM.agent_type` 固化为 `agent_info.agent_type`。
- 将 `ModelORM.base_url` 固化为 `model.base_url`。
- 将模型 API Key 固化为 `model.api_key`，但值必须是现有 Fernet 密文，不得写入明文。
- 保持 spec 顶层结构稳定、写入原子性和现有 Agent spec 生命周期。
- 明确无模型、无 API Key、旧 spec 和密文泄露场景的可测试行为。

**Non-Goals:**

- 不实现 spec loader、RuntimeSpec、Agent Runtime Builder 或任何 execution 逻辑。
- 不实现 published/draft 选择、发布 API、版本历史、会话、历史注入或执行接口。
- 不在本变更中设计新的加密算法、密钥管理服务或 API Key 轮换机制。
- 不把 API Key 明文写入 JSON、日志、HTTP 响应、异常消息或测试快照。

## Decisions

### 1. Spec 字段位置和命名

`agent_type` 放在 `agent_info.agent_type`，与 `agent_id`、`name`、`version` 同属 Agent 身份和行为描述。模型连接信息放在 `model` 下：`base_url` 表示连接地址，`api_key` 表示 Fernet 密文。即使 API Key 在数据库中为空，也保持字段存在并使用 `null`，让 schema 形状稳定。

### 2. API Key 的固化形式

spec 只固化 `ModelORM.api_key_ciphertext`，不调用 `decrypt` 后再写入。该值依赖部署环境的 `CRYPTO_KEY`，未来运行时只有在受控边界内才可调用 `decrypt`。迁移旧 spec 时不尝试从明文恢复；旧 spec 缺少新增字段时视为不完整，由后续读取方显式处理。

### 3. 生成时的数据来源

所有新增字段直接来自 Agent/Model 记录：`agent_type` 来自 Agent，`base_url` 和 `api_key` 来自关联 Model。spec 生成器不重复加密已有密文，避免密文嵌套导致运行时无法解密；Model 记录仍由模型模块负责创建和加密。

### 4. 缺失模型的行为

Agent 没有 `model_id` 或关联模型不存在时，生成器保留规范化模型对象，`primary_model`、`provider`、`model_kind`、`base_url`、`api_key` 均为 `null`，而不是猜测默认值。这样允许编辑态 spec 继续保存，同时由未来运行时校验其不可实例化。

## Risks / Trade-offs

- **[敏感密文泄露]** spec 文件中的 API Key 密文仍是高敏感材料，持有文件和 `CRYPTO_KEY` 的主体可恢复明文 → 限制文件权限，禁止通过 API/日志返回完整 spec，并在文档中声明 spec 文件属于秘密配置。
- **[密钥轮换]** 轮换 `CRYPTO_KEY` 会使历史 spec 密文无法解密 → 运行时报告可识别的解密错误；后续增加密钥版本或重新生成 spec，不在本变更内解决。
- **[旧 spec 不兼容]** 已存在的 spec 没有新增字段 → 视为旧/不完整结构，不静默补默认 `agent_type` 或凭据；服务启动重建会生成新结构。
- **[文件与数据库短暂不一致]** 模型更新和 spec 原子替换不是同一事务 → 保持现有原子写入，失败时保留旧完整文件；未来发布/版本能力另行处理。
- **[API Key 语义混淆]** 字段名 `api_key` 容易被误认为明文 → 文档、类型说明和测试明确其值始终为 Fernet ciphertext，并考虑内部命名/注释标注 `ciphertext`。

## Migration Plan

1. 更新 spec payload 生成逻辑和单元测试。
2. 更新 Agent 模块 API 文档与既有 runtime-spec 规范。
3. 部署后由启动重建逻辑为未删除 Agent 重新生成 spec；不迁移旧文件内容。
4. 在运行时消费者上线前，确认其使用 `decrypt` 处理 `model.api_key`，且不把明文重新持久化。
5. 回滚代码时可恢复旧 payload 生成逻辑；新字段对旧生成器会被忽略，但新运行时消费者不得把缺失字段当作合法完整 spec。

## Open Questions

- 是否将 JSON 字段命名为 `api_key`（值为密文）还是 `api_key_ciphertext`。本提案暂定使用 `api_key` 以保持模型配置语义简洁，同时在规范和文档中明确其永远是密文。
- 未来是否为 spec 增加密钥版本标识，以支持 `CRYPTO_KEY` 平滑轮换。
