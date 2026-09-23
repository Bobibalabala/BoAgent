## Why

Agent 执行即将进入“业务模型配置 → LangChain 模型实例”的运行时装配阶段。当前 `core/aicore` 只有设计文档，没有稳定的模型构造入口，导致后续 execution 需要直接了解具体供应商类和初始化差异，难以测试和扩展。现在实现 Model 模块，可以为 Agent 与记忆能力提供统一、可替换的 LangChain 模型创建能力。

## What Changes

- 新增 `core/aicore` 的 Model 运行时配置、Builder 协议、共享 `ModelRegistry` 和统一 `create(config)` 入口。
- 通过 `(provider, model_kind)` 选择模型 Builder，当前支持 `chat` 与 `embedding` 两种模型类型。
- 实现 `openai`、`openai_compatible`、`anthropic` 和 `ollama` 的模型构造适配；直接返回 LangChain 的统一模型实例。
- 对 `openai_compatible` 处理可配置 `base_url`，支持兼容 OpenAI API 协议的模型网关或本地服务。
- 添加模型配置校验、未知类型、缺失参数和底层初始化失败的稳定错误类型。
- 为 Registry、Builder、配置校验和构造异常增加单元测试，不连接真实外部模型服务。

## Capabilities

### New Capabilities

- `aicore-model`: 根据运行时模型配置创建 LangChain ChatModel 或 Embeddings 实例，并隔离供应商初始化差异。

### Modified Capabilities

<!-- 本变更不修改已有规格的对外要求。 -->

## Impact

- 影响 `backend/boagent/core/aicore/`，新增 Model 模块实现与测试。
- 需要在后端依赖中加入 LangChain 的模型抽象及本次支持的 provider 集成包；具体依赖范围在设计工件中确定。
- 不查询或修改 `modules/models` 的业务表，不新增 API、数据库表或业务模块。
- execution 后续将依赖稳定的 `aicore.models.create(config)` 入口；本次不实现 execution 装配流程。
- 凭据由调用方以短生命周期运行时配置传入，Model 模块不负责凭据持久化或权限判断。
