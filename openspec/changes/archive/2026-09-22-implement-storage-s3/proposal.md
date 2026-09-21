## Why

BoAgent 需要对象存储能力来管理 Agent 工作区文件、用户上传的附件、Agent 生成的输出产物等。当前 `core.infra.storage` 目录只有空框架，缺少实际实现。实现 S3/MinIO 客户端可以为平台提供统一的文件存储能力，支持开发和生产环境。

## What Changes

- 实现 `S3Client` 类，提供同步和异步的对象存储操作
- 支持基础 CRUD 操作：上传、下载、删除、检查存在、获取元数据、列出对象
- 自动创建 Bucket，Key 规范化，内置重试机制
- 在 `settings.py` 中添加 S3/MinIO 配置项（带开发友好的默认值）
- 提供工厂函数 `get_storage_client()` 返回进程级单例
- 添加依赖：boto3、aioboto3、aiohttp

## Capabilities

### New Capabilities
- `s3-storage`: S3/MinIO 对象存储客户端，提供文件上传、下载、删除、列表等核心能力

### Modified Capabilities
<!-- 无需修改现有 capabilities -->

## Impact

**代码变更：**
- `backend/boagent/core/infra/storage/client.py` - 新增 S3Client 实现
- `backend/boagent/core/infra/storage/__init__.py` - 导出和工厂函数
- `backend/boagent/core/config/settings.py` - 添加 S3 配置项
- 删除 `backend/boagent/core/infra/storage/base.py`（不需要抽象类）
- 删除 `backend/boagent/core/infra/storage/local.py`（不需要本地实现）

**配置影响：**
- 新增环境变量：`S3_ENDPOINT`、`S3_ACCESS_KEY`、`S3_SECRET_KEY`、`S3_BUCKET` 等
- 提供开发环境默认值（localhost:9000, boagents/boagents123）

**依赖影响：**
- 新增 Python 依赖：boto3 >= 1.34.0、aioboto3 >= 12.0.0、aiohttp >= 3.9.0

**基础设施：**
- 需要 MinIO 服务（开发环境通过 Docker Compose 启动）
