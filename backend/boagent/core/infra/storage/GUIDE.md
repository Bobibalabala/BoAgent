# Storage - 对象存储客户端

S3/MinIO 对象存储客户端，提供文件上传、下载、删除等核心能力。

## 快速开始

### 基本使用

```python
from boagent.core.config.settings import settings
from boagent.core.infra.storage import S3Client

# 创建客户端
storage = S3Client(
    endpoint=settings.s3_endpoint,
    access_key=settings.s3_access_key,
    secret_key=settings.s3_secret_key,
    bucket=settings.s3_bucket,
    region=settings.s3_region,
    use_ssl=settings.s3_use_ssl,
    max_retries=settings.s3_max_retries,
    max_pool_connections=settings.s3_max_pool_connections,
    connect_timeout=settings.s3_connect_timeout,
    read_timeout=settings.s3_read_timeout,
)

# 上传文件
storage.put("workspace/agent-123/output.json", b'{"result": "success"}', "application/json")

# 下载文件
data = storage.get("workspace/agent-123/output.json")

# 检查文件是否存在
if storage.exists("workspace/agent-123/output.json"):
    print("文件存在")

# 删除文件
storage.delete("workspace/agent-123/output.json")
```

### 异步使用

所有方法都提供异步版本（以 `a` 开头）：

```python
from boagent.core.config.settings import settings
from boagent.core.infra.storage import S3Client

storage = S3Client(
    endpoint=settings.s3_endpoint,
    access_key=settings.s3_access_key,
    secret_key=settings.s3_secret_key,
    bucket=settings.s3_bucket,
)

# 异步上传
await storage.aput("test.txt", b"hello", "text/plain")

# 异步下载
data = await storage.aget("test.txt")

# 异步检查
exists = await storage.aexists("test.txt")

# 异步删除
await storage.adelete("test.txt")
```

## API 参考

### 上传文件

**同步：**
```python
storage.put(
    key: str,
    data: bytes | BinaryIO,
    content_type: str = 'application/octet-stream',
    metadata: dict[str, str] | None = None
) -> None
```

**异步：**
```python
await storage.aput(
    key: str,
    data: bytes | BinaryIO,
    content_type: str = 'application/octet-stream',
    metadata: dict[str, str] | None = None
) -> None
```

**参数：**
- `key`: 文件路径（会自动规范化）
- `data`: 文件内容（字节或文件对象）
- `content_type`: MIME 类型
- `metadata`: 自定义元数据

**示例：**
```python
# 上传字节数据
storage.put("reports/2024-01.pdf", pdf_bytes, "application/pdf")

# 上传带元数据
storage.put(
    "reports/2024-01.pdf",
    pdf_bytes,
    "application/pdf",
    metadata={"author": "Alice", "version": "1.0"}
)

# 上传文件对象
with open("local.txt", "rb") as f:
    storage.put("remote.txt", f, "text/plain")
```

### 下载文件

**同步：**
```python
storage.get(key: str) -> bytes
```

**异步：**
```python
await storage.aget(key: str) -> bytes
```

**示例：**
```python
# 下载文件
data = storage.get("workspace/output.json")
result = json.loads(data)

# 下载并保存到本地
data = storage.get("reports/2024-01.pdf")
with open("local.pdf", "wb") as f:
    f.write(data)
```

**异常：**
- 文件不存在会抛出 `botocore.exceptions.ClientError` (NoSuchKey)

### 删除文件

**同步：**
```python
storage.delete(key: str) -> None
```

**异步：**
```python
await storage.adelete(key: str) -> None
```

**示例：**
```python
# 删除文件（幂等，不存在也不报错）
storage.delete("temp/cache.json")
```

### 检查文件是否存在

**同步：**
```python
storage.exists(key: str) -> bool
```

**异步：**
```python
await storage.aexists(key: str) -> bool
```

**示例：**
```python
if storage.exists("config.yaml"):
    data = storage.get("config.yaml")
else:
    print("配置文件不存在")
```

### 获取文件元数据

**同步：**
```python
storage.get_metadata(key: str) -> dict
```

**异步：**
```python
await storage.aget_metadata(key: str) -> dict
```

**返回：**
```python
{
    'size': int,              # 文件大小（字节）
    'last_modified': datetime, # 最后修改时间
    'content_type': str,       # MIME 类型
    'etag': str,               # ETag（不含引号）
    'metadata': dict           # 自定义元数据
}
```

**示例：**
```python
meta = storage.get_metadata("reports/2024-01.pdf")
print(f"文件大小: {meta['size']} 字节")
print(f"上传时间: {meta['last_modified']}")
print(f"作者: {meta['metadata'].get('author', 'Unknown')}")
```

### 列出文件

**同步：**
```python
storage.list_objects(
    prefix: str = "",
    delimiter: str = "",
    max_keys: int = 1000
) -> list[dict]
```

**异步：**
```python
await storage.alist_objects(
    prefix: str = "",
    delimiter: str = "",
    max_keys: int = 1000
) -> list[dict]
```

**参数：**
- `prefix`: 键前缀过滤
- `delimiter`: 分隔符（"/" 可实现目录效果）
- `max_keys`: 最大返回数量（默认 1000）

**返回：**
```python
[
    {
        'key': str,
        'size': int,
        'last_modified': datetime,
        'etag': str
    },
    ...
]
```

**示例：**
```python
# 列出所有文件
all_files = storage.list_objects()

# 列出指定前缀的文件
workspace_files = storage.list_objects(prefix="workspace/agent-123/")

# 使用 delimiter 实现目录效果
top_level = storage.list_objects(prefix="workspace/", delimiter="/")

# 限制返回数量
recent = storage.list_objects(max_keys=10)
```

## Key 规范化

所有 key 会自动规范化，确保安全和一致性：

**规则：**
1. 去除前导斜杠（S3 不允许）
2. 去除尾部斜杠
3. 合并多个连续斜杠
4. 防止路径穿越（`..`）
5. 不允许空 key

**示例：**
```python
# 这些都会规范化为 "path/to/file.txt"
storage.put("/path/to/file.txt", data, "text/plain")
storage.put("path//to///file.txt", data, "text/plain")
storage.put("path/to/file.txt/", data, "text/plain")

# 这些会抛出 ValueError
storage.put("", data, "text/plain")                # 空 key
storage.put("path/../secret.txt", data, "text/plain")  # 路径穿越
```

## 配置

在 `.env` 或环境变量中配置：

```bash
# 开发环境（默认值）
S3_ENDPOINT=http://localhost:9000
S3_ACCESS_KEY=boagents
S3_SECRET_KEY=boagents123
S3_BUCKET=boagent
S3_REGION=us-east-1
S3_USE_SSL=false

# 连接配置（可选）
S3_MAX_RETRIES=3
S3_CONNECT_TIMEOUT=5
S3_READ_TIMEOUT=60

# 生产环境示例
S3_ENDPOINT=https://s3.amazonaws.com
S3_ACCESS_KEY=AKIAXXXXXXXXXXXXXXXX
S3_SECRET_KEY=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
S3_BUCKET=boagent-prod
S3_USE_SSL=true
```

## 开发环境

启动本地 MinIO：

```bash
docker run -d -p 9000:9000 -p 9001:9001 \
  -e MINIO_ROOT_USER=boagents \
  -e MINIO_ROOT_PASSWORD=boagents123 \
  minio/minio server /data --console-address ":9001"
```

访问 MinIO 控制台：http://localhost:9001

## 特性

### 自动创建 Bucket

首次连接时自动检查并创建 bucket，无需手动操作：

```python
# 即使 bucket 不存在，也能正常工作
storage = get_storage_client()
storage.put("test.txt", b"hello", "text/plain")  # 自动创建 bucket
```

### 内置重试

自动重试失败的操作（最多 3 次，自适应模式）：

```python
# 临时网络故障会自动重试
storage.put("file.txt", data, "text/plain")
```

### DEBUG 日志

所有操作都有 DEBUG 级别日志，便于调试：

```python
import logging
logging.basicConfig(level=logging.DEBUG)

# 会输出：
# DEBUG [Storage] PUT file.txt (size: 1024)
# DEBUG [Storage] PUT success: file.txt
```

## 异常处理

客户端直接透传 boto3 异常，不封装自定义异常：

```python
from botocore.exceptions import ClientError

try:
    data = storage.get("nonexistent.txt")
except ClientError as e:
    if e.response['Error']['Code'] == 'NoSuchKey':
        print("文件不存在")
    else:
        print(f"S3 错误: {e}")
```

常见错误码：
- `NoSuchKey`: 文件不存在
- `NoSuchBucket`: Bucket 不存在
- `AccessDenied`: 权限不足
- `InvalidAccessKeyId`: 访问密钥无效

## 测试

### 单元测试（Mock）

```bash
pytest tests/core/infra/storage/test_key_normalization.py
pytest tests/core/infra/storage/test_s3_sync.py
pytest tests/core/infra/storage/test_s3_async.py
```

### 集成测试（需要 MinIO）

```bash
# 启动 MinIO
docker run -d -p 9000:9000 -p 9001:9001 \
  -e MINIO_ROOT_USER=boagents \
  -e MINIO_ROOT_PASSWORD=boagents123 \
  minio/minio server /data --console-address ":9001"

# 运行集成测试
pytest tests/core/infra/storage/test_integration.py -m integration

# 或跳过集成测试
pytest -m "not integration"
```

## 最佳实践

### 使用有意义的 Key

```python
# Good: 结构化的 key
storage.put("workspace/agent-123/2024-01-01/output.json", data, "application/json")
storage.put("attachments/user-456/avatar.png", data, "image/png")

# Bad: 扁平的 key
storage.put("output.json", data, "application/json")
storage.put("avatar.png", data, "image/png")
```

### 使用正确的 Content-Type

```python
storage.put("data.json", json_data, "application/json")
storage.put("image.png", image_data, "image/png")
storage.put("document.pdf", pdf_data, "application/pdf")
storage.put("archive.zip", zip_data, "application/zip")
```

### 使用元数据

```python
storage.put(
    "reports/monthly.pdf",
    pdf_data,
    "application/pdf",
    metadata={
        "author": "Alice",
        "department": "Finance",
        "month": "2024-01",
        "version": "1.0"
    }
)
```

### 清理临时文件

```python
# 上传后删除临时文件
temp_key = f"temp/{uuid4()}.tmp"
storage.put(temp_key, data, "application/octet-stream")
# ... 处理 ...
storage.delete(temp_key)
```

### 异步场景优先使用异步方法

```python
# FastAPI 路由中使用异步方法
@app.post("/upload")
async def upload_file(file: UploadFile):
    storage = get_storage_client()
    content = await file.read()
    await storage.aput(f"uploads/{file.filename}", content, file.content_type)
    return {"status": "success"}
```

## 相关文档

- [core/infra/infra.md](../infra.md) - 基础设施层总览
- [docs/architecture.md](../../../../docs/architecture.md) - 架构文档
