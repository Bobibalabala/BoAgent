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

新增图片生成、图片编辑或供应商协议时，统一扩展 `media/image/` 下的 provider-neutral `ImageProvider` 协议和 provider adapter。生图与编辑是同一图片 provider 的两个操作，不创建互相独立且重复的图片 provider 协议；供应商差异通过 `factory.py` 和 `providers/` 下的 adapter 隔离。
"""
