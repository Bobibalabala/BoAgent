## Why

后端目前缺少统一的出站 HTTP 客户端，业务代码如果直接创建第三方客户端，会重复处理请求参数、响应解析、超时、代理和 TLS 配置，并造成底层库耦合。现在建立基础设施层的通用客户端，统一这些能力，供各业务模块复用。

## What Changes

- 新增 `core/infra/http_client` 基础设施能力，支持常用 HTTP 方法及统一请求参数。
- 同时提供同步和异步请求 API，支持 JSON、表单、文本和字节请求体及响应。
- 支持请求头、查询参数、认证信息、超时、重定向和响应状态处理。
- 支持通过 `.env` 配置加载默认超时、代理、TLS/证书、连接池和重试相关参数。
- 提供统一的响应模型和网络异常类型，隔离业务代码与底层 HTTP 库。
- 添加单元测试、异步测试和基础设施设计文档。
- 本阶段暂不实施 URL/地址安全限制；客户端允许请求调用方提供的各种地址。

## Capabilities

### New Capabilities

- `infra-http-client`: 提供可复用、可配置的同步和异步出站 HTTP 客户端。

### Modified Capabilities

无。

## Impact

- 新增 `backend/boagent/core/infra/http_client/` 及其文档和测试。
- 更新 `backend/boagent/core/config/settings.py`，增加 HTTP 客户端默认配置，并通过 `.env` 加载。
- 更新 `backend/boagent/core/infra/infra.md`，登记新的基础设施客户端。
- 更新 `backend/pyproject.toml` 的运行时依赖以支持同步和异步实现。
- 不新增业务路由、数据库表或 Agent 工具；现有模块通过依赖注入或直接构造客户端使用。
