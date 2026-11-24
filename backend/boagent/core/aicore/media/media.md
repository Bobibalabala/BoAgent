"""AICore 多媒体技术适配层。

## 职责

- 归一化图片、音频、视频 provider 的请求和响应。
- 提供按能力拆分的 provider 协议和技术结果类型。
- 将供应商 URL/base64 等协议细节隔离在 AICore。

## 边界

本目录不负责：

- 生成 `asset_id`；
- S3/MinIO 业务路径和对象生命周期；
- Turn `assets` 持久化；
- 用户、Agent、Session 权限；
- SSE 或前端展示。

执行层通过 `modules.execution` 调用本目录，把归一化媒体结果交给生成资产服务。

## 扩展规则

新增音频生成、视频生成或图片编辑时，按能力新增独立协议和 adapter，例如
`AudioGenerationProvider`、`VideoGenerationProvider` 或
`ImageEditingProvider`。不要创建包含所有媒体能力的大一统 provider 接口。
"""
