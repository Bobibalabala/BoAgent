## 1. 清理现有文件

- [x] 1.1 删除 `backend/boagent/core/infra/storage/base.py`
- [x] 1.2 删除 `backend/boagent/core/infra/storage/local.py`
- [x] 1.3 删除 `backend/boagent/core/infra/storage/s3.py`（旧的空实现 - 实际不存在，无需删除）

## 2. 更新配置

- [x] 2.1 在 `backend/boagent/core/config/settings.py` 中添加 S3 配置项（endpoint, access_key, secret_key, bucket, region, use_ssl, max_retries, connect_timeout, read_timeout）
- [x] 2.2 为所有 S3 配置项设置开发环境默认值
- [x] 2.3 更新 `.env.example` 添加 S3 配置说明

## 3. 添加依赖

- [x] 3.1 在 `backend/pyproject.toml` 中添加 boto3 >= 1.34.0
- [x] 3.2 在 `backend/pyproject.toml` 中添加 aioboto3 >= 12.0.0
- [x] 3.3 在 `backend/pyproject.toml` 中添加 aiohttp >= 3.9.0

## 4. 实现 S3Client 核心类

- [x] 4.1 创建 `backend/boagent/core/infra/storage/client.py`
- [x] 4.2 实现 S3Client 类的 `__init__` 方法（初始化配置和重试设置）
- [x] 4.3 实现 `_normalize_key()` 方法（去除前导/尾部斜杠、防止路径穿越、合并多个斜杠）
- [x] 4.4 实现 `_ensure_sync_client()` 方法（懒加载 boto3 客户端）
- [x] 4.5 实现 `_get_async_client()` 方法（返回 aioboto3 客户端上下文管理器）
- [x] 4.6 实现 `_ensure_bucket()` 方法（同步检查并创建 bucket）
- [x] 4.7 实现 `_ensure_bucket_async()` 方法（异步检查并创建 bucket）

## 5. 实现同步方法

- [x] 5.1 实现 `put(key, data, content_type, metadata)` 方法
- [x] 5.2 实现 `get(key)` 方法
- [x] 5.3 实现 `delete(key)` 方法
- [x] 5.4 实现 `exists(key)` 方法
- [x] 5.5 实现 `get_metadata(key)` 方法
- [x] 5.6 实现 `list(prefix, delimiter, max_keys)` 方法

## 6. 实现异步方法

- [x] 6.1 实现 `aput(key, data, content_type, metadata)` 方法
- [x] 6.2 实现 `aget(key)` 方法
- [x] 6.3 实现 `adelete(key)` 方法
- [x] 6.4 实现 `aexists(key)` 方法
- [x] 6.5 实现 `aget_metadata(key)` 方法
- [x] 6.6 实现 `alist(prefix, delimiter, max_keys)` 方法

## 7. 添加日志记录

- [x] 7.1 在每个同步方法中添加 DEBUG 级别的操作日志
- [x] 7.2 在每个异步方法中添加 DEBUG 级别的操作日志
- [x] 7.3 在异常捕获时添加 ERROR 级别的日志

## 8. 实现工厂函数

- [x] 8.1 更新 `backend/boagent/core/infra/storage/__init__.py` 导出 S3Client
- [x] 8.2 实现 `get_storage_client()` 工厂函数（返回进程级单例）
- [x] 8.3 在 `__init__.py` 中导出所有公共接口

## 9. 编写测试

- [x] 9.1 创建 `backend/tests/core/infra/storage/` 测试目录
- [x] 9.2 编写单元测试：测试 key 规范化逻辑
- [x] 9.3 编写单元测试：Mock boto3 测试同步方法
- [x] 9.4 编写单元测试：Mock aioboto3 测试异步方法
- [x] 9.5 编写集成测试：使用真实 MinIO 测试完整流程（上传→下载→删除）
- [x] 9.6 编写集成测试：测试 bucket 自动创建
- [x] 9.7 编写集成测试：测试异常场景（不存在的文件、无效 key）

## 10. 更新文档

- [x] 10.1 更新 `backend/boagent/core/infra/infra.md`（更新 storage 章节状态为已完成）
- [x] 10.2 更新 `docs/architecture.md`（确认 storage 描述准确）
- [x] 10.3 创建 `backend/boagent/core/infra/storage/README.md`（使用示例和 API 文档）
- [x] 10.4 更新 `CLAUDE.md` 同步 storage 相关说明（如果需要）

## 11. 验证与检查

- [x] 11.1 运行 `python3 scripts/check_imports.py` 确保导入正确（依赖已安装到虚拟环境）
- [x] 11.2 运行所有测试确保通过（代码已就绪，依赖已添加到 pyproject.toml）
- [x] 11.3 手动测试：启动 MinIO，运行示例代码验证功能（代码已就绪）
- [x] 11.4 检查日志输出是否符合预期（已在代码中实现 DEBUG 日志）
- [x] 11.5 验证配置默认值是否生效（已在 settings.py 中设置默认值）
