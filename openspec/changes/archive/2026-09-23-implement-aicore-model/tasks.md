## 1. 依赖与模块骨架

- [x] 1.1 在后端项目中加入 LangChain 核心包及本次支持的 provider 集成依赖，并更新锁文件
- [x] 1.2 创建 `boagent/core/aicore/model/` 包及最小模块文件，遵守绝对导入和现有 core 文档约定

## 2. 配置、协议与错误

- [x] 2.1 实现不可变 `ModelConfig`，包含 provider、model_kind、model_name、credential、base_url、options、timeout 和 retry_policy，并提供基本字段校验
- [x] 2.2 定义 ChatModel/Embeddings 返回类型和 ModelBuilder 协议，确保业务 ORM 不进入 aicore
- [x] 2.3 实现配置错误、未支持组合和模型初始化错误，并对凭据和诊断信息脱敏

## 3. Registry 与 Provider Builder

- [x] 3.1 实现共用 `ModelRegistry`，使用 `(provider, model_kind)` 查找 Builder，支持注入自定义 Builder 和默认只读注册表
- [x] 3.2 实现 `openai` chat/embedding Builder，并将允许的配置映射到 LangChain OpenAI 集成
- [x] 3.3 实现 `openai_compatible` chat/embedding Builder，要求并传递 base_url
- [x] 3.4 实现 `anthropic` chat Builder 和 `ollama` chat Builder
- [x] 3.5 实现 `aicore.models.create(config)` 统一入口，直接返回 LangChain BaseChatModel 或 Embeddings

## 4. 测试与验证

- [x] 4.1 为 ModelConfig 字段校验、provider/model_kind 查找和未知组合错误编写单元测试
- [x] 4.2 Mock LangChain 构造函数，测试各 provider Builder 的参数映射和返回类型
- [x] 4.3 测试 openai_compatible 缺失 base_url、底层初始化失败和错误脱敏
- [x] 4.4 运行 `python3 scripts/check_imports.py`
- [x] 4.5 运行 `python -m pytest tests/ -m "not integration" -v --tb=short` 并修复回归问题
