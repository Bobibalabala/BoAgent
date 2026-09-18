# core/clients

进程共享的出站客户端。只放 **多个模块都会用、且与具体业务表无关** 的连接。配置从 `settings` 读，不在这里解析环境。

本目录。现在两份：Redis、MinIO（S3）。

## 边界

| 在这里 | 不在这里 |
|--------|----------|
| Redis 连接 | 任务队列入口（以后规划，不预建 `celery_app.py`） |
| MinIO / S3 连接 | Milvus（记忆业务自己连） |
| 进程内单例、懒创建 | 模型 SDK、LangGraph |
| 上传/取值等通用方法 | 「这个文件算技能包还是头像」（业务模块） |

业务要缓存或存文件：调这里的客户端。不要每个模块 `redis.Redis.from_url(...)` 一次。

## redis.py

`settings.redis_url` 建一个连接（或连接池）。给缓存、短锁、限流计数用。任务队列以后再规划；若仍用 Redis，broker 读同一份 Settings，不必预建 `celery_app.py`。

```python
def get_redis() -> Redis:
    """进程内一份。"""
```

模块通过 `get_redis()` 拿客户端，不要在请求里 `from_url`。键名由调用方约定前缀（如 `cache:`、`lock:`），这里不设业务键。

测试不连真 Redis：测例 mock `get_redis()`，或跳过依赖 Redis 的路径。

## s3.py

MinIO，S3 兼容。用 `settings` 的 `s3_endpoint` / `s3_access_key` / `s3_secret_key` / `s3_bucket`。进程内一份 boto3（或 minio）客户端。

```python
def get_s3() -> S3Client:
    ...


def put_object(
    key: str,
    body: bytes,
    content_type: str,
) -> None:
    ...


def get_object(key: str) -> bytes:
    ...
```

这里只认 **bucket + key**。对象叫什么（`skills/{id}/...`、`avatars/...`）由业务模块拼。不在客户端里写业务目录树。

预签名 URL 若以后要，加函数，仍放这个文件。密钥不进日志。

## 不放进去的

- **Milvus**：长期记忆，连接配置归记忆模块。
- **模型 HTTP**：运行核 / 模型目录按 Agent 配置去调。
- **出站通用 HTTP 包装**：没有第二处复用就先别抽。

和 `core/db` 一样：客户端是进程级单例；一次请求的事务边界在 UoW，不在 Redis / S3。写库失败回滚不会自动删已经上传的对象，需要的话由业务补偿，不在 clients 里做分布式事务。
