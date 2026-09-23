## Context

`backend/boagent/core/aicore/aicore.md` 已确定 Model 的运行时边界：业务模块提供已经解析的 `ModelConfig`，aicore 使用一个共用 ModelRegistry，按 `(provider, model_kind)` 选择 Builder，并直接返回 LangChain 模型实例。当前后端尚未实现 `core/aicore` 的 Python Model 代码，也没有 LangChain provider 依赖。

本变更只实现模型运行时构造能力，服务于后续 `modules/execution` 的 Agent 装配。模型配置、凭据解析、租户权限和 Agent 绑定关系仍由调用方负责。

## Goals / Non-Goals

**Goals:**

- 定义不依赖业务 ORM 的不可变运行时 `ModelConfig`。
- 提供共用 `ModelRegistry` 和 `aicore.models.create(config)` 入口。
- 以 `(provider, model_kind)` 选择 Builder。
- 支持 `openai`、`openai_compatible`、`anthropic`、`ollama` 的 `chat`；支持能由对应 LangChain 集成稳定提供的 `embedding` 类型。
- 直接返回 LangChain 的 `BaseChatModel` 或 `Embeddings`，不增加平台 Runtime 包装层。
- 对配置缺失、未知 provider/kind 和底层实例化失败提供可测试的 aicore 异常。
- 用依赖注入/monkeypatch 隔离真实供应商，覆盖正常创建、边界校验和失败路径。

**Non-Goals:**

- 不实现 `modules/models` 的 CRUD、ORM、API、凭据存储或发布校验。
- 不实现 Agent、Tool、MCP、Skill、Memory、History 或 execution 装配。
- 不执行模型调用、流式处理、Token/费用统计、重试编排或权限判断。
- 不支持用户运行时动态加载 Python 插件。
- 不为普通模型参数差异增加额外 Registry 项。

## Decisions

### 1. 采用共用 ModelRegistry

Registry key 固定为 `(provider, model_kind)`，避免同一 provider 的 ChatModel 和 Embeddings 构造方式混淆。对外由 `ModelService`/`ModelFactory` 暴露一个 `create(config)` 方法，内部查找 Builder；execution 不直接依赖具体 Builder。

候选注册项包括：

```text
('openai', 'chat')
('openai', 'embedding')
('openai_compatible', 'chat')
('openai_compatible', 'embedding')
('anthropic', 'chat')
('ollama', 'chat')
```

未实现或不支持的组合必须以稳定的 unsupported 错误失败，而不是隐式回退到另一个 provider。

**替代方案：** 每个 provider 一个 if/elif 工厂。放弃该方案，因为 provider 分支会进入调用流程，后续新增 provider 会修改既有编排；把每种模型拆成独立 Registry 也放弃，因为调用方需要维护多套入口且不能表达统一的 `(provider, kind)` 选择。

### 2. Builder 直接返回 LangChain 类型

`chat` Builder 返回 `langchain_core.language_models.chat_models.BaseChatModel`，`embedding` Builder 返回 `langchain_core.embeddings.embeddings.Embeddings`。aicore 不创建 `ModelRuntime` 包装类。

**替代方案：** 用平台 ModelRuntime 包装 LangChain 对象。暂不采用，因为当前没有额外的稳定行为需要包装；后续若出现统一 tracing、成本统计或跨框架解耦需求，可以在不改变 ModelRegistry 输入的情况下增加适配层。

### 3. Provider 适配

- `openai` 使用 LangChain OpenAI 集成的固定 provider 语义。
- `openai_compatible` 使用 OpenAI 协议适配器，但把 `base_url` 作为核心配置；它是独立 provider，不把所有自定义 URL 自动归类为 `openai`。
- `anthropic` 和 `ollama` 使用各自 LangChain 集成。
- Builder 负责将通用 options 映射为对应 LangChain 构造参数，并拒绝或忽略未允许的 provider 特有字段，不把任意配置字典无条件传入第三方构造函数。

依赖采用 LangChain 的核心包和 provider 集成包，具体包名与当前锁文件/兼容版本在实现时通过项目包管理器确定；不在 Model 模块内直接调用供应商 SDK。

### 4. 凭据和配置生命周期

`ModelConfig` 只接收调用方解析出的短生命周期凭据或凭据对象；Registry 不解密、不保存、不记录凭据。Builder 创建 LangChain 对象后，配置中的敏感值不得出现在异常文本、日志或测试快照中。业务模块保存的 `credential_ref` 不进入 aicore。

### 5. 模块组织

按现有 core 设计文档同目录原则，在 `backend/boagent/core/aicore/model/` 放置最小实现：配置/协议、Registry、公共创建入口、Builder 实现和错误。只创建实际需要的文件，不提前建立其他 aicore 能力的空目录。

### 6. 默认注册表

提供一个由 aicore 内置 Builder 组成的默认 ModelRegistry。Registry 在进程初始化时构造并作为只读依赖使用；不保存已创建模型实例，不在请求之间共享带会话状态的 Agent 或模型调用状态。测试可以注入自定义 Registry 或替代 Builder。

## Risks / Trade-offs

- **[Provider 集成参数不完全统一]** → 每个 Builder 显式定义允许参数并用单元测试锁定映射；不承诺所有 provider 支持完全相同的能力。
- **[Embedding 支持因集成包不同而变化]** → 对每个 `(provider, embedding)` 组合显式注册；未实现组合返回可识别错误，不自动降级。
- **[LangChain API 变化]** → 将第三方 import 和构造逻辑限制在 Builder 文件，并固定兼容版本；通过 mock 构造测试发现升级破坏。
- **[凭据泄漏]** → ModelConfig 和异常输出使用脱敏表示，禁止在日志中打印完整配置；凭据由调用方控制生命周期。
- **[Registry 过早扩张]** → 只有实际存在独立初始化差异的 provider/kind 才注册 Builder；普通模型名和生成参数不产生新注册项。

## Migration Plan

1. 增加 LangChain 核心及所需 provider 集成依赖并更新锁文件。
2. 新增 ModelConfig、Registry、Builder 和公共创建入口。
3. 运行 Model 单元测试、导入检查和全部非集成测试。
4. 后续 execution 接入时通过 `aicore.models.create(config)` 传入发布快照解析结果。

本变更不修改数据库，不需要数据迁移或回滚脚本。若某 provider 集成不可用，可移除对应注册项并保留其他 provider；调用该组合时返回 unsupported 错误。

## Open Questions

- 第一阶段具体支持的 embedding provider 组合需要在实现前以当前 LangChain 集成包可用性最终确认。
- 是否在后续版本增加统一 token/cost callback，不影响本次直接返回 LangChain 实例的决策。
