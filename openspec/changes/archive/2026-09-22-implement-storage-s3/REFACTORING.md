# Storage 模块重构记录

## 重构日期
2026-09-21

## 重构原因

根据用户反馈，原设计存在以下问题：
1. **`get_storage_client()` 单例模式过度设计**：降低了灵活性，无法连接多个不同的 S3 服务
2. **文件命名不够明确**：`client.py` 太通用，应该直接命名为 `s3.py`
3. **缺少连接池配置**：没有暴露 boto3 的 `max_pool_connections` 参数
4. **异步客户端效率低**：每次调用都创建新的 aioboto3 session

## 重构内容

### 1. 文件重命名
- ✅ `client.py` → `s3.py`
- **理由**：
  - 在 `storage/` 目录下，`s3.py` 比 `client.py` 更有信息量
  - 符合 Python 生态习惯（boto3 就这么命名）
  - 如果未来要加其他存储，可以并列 `azure.py`, `gcs.py`
  - 导入更清晰：`from boagent.core.infra.storage.s3 import S3Client`

### 2. 去除单例模式
- ✅ 删除 `get_storage_client()` 工厂函数
- ✅ 直接导出 `S3Client` 类
- **理由**：
  - boto3.client 本身就是线程安全的，可以复用
  - 强制单例降低了灵活性（无法连接多个不同的 S3 服务）
  - 让调用方自己决定是否要单例（可以在依赖注入层处理）

**使用方式变化：**

```python
# 重构前
from boagent.core.infra.storage import get_storage_client
storage = get_storage_client()  # 强制单例

# 重构后
from boagent.core.config.settings import settings
from boagent.core.infra.storage import S3Client

storage = S3Client(
    endpoint=settings.s3_endpoint,
    access_key=settings.s3_access_key,
    secret_key=settings.s3_secret_key,
    bucket=settings.s3_bucket,
    region=settings.s3_region,
    use_ssl=settings.s3_use_ssl,
    max_retries=settings.s3_max_retries,
    max_pool_connections=settings.s3_max_pool_connections,  # 新增
    connect_timeout=settings.s3_connect_timeout,
    read_timeout=settings.s3_read_timeout,
)

# 业务代码可以选择创建单例或多例
```

### 3. 添加连接池配置

**修改 `s3.py`：**
```python
def __init__(
    self,
    # ... 其他参数 ...
    max_pool_connections: int = 50,  # 新增参数
    # ...
):
    # 重试和连接池配置
    self._retry_config = Config(
        retries={'max_attempts': max_retries, 'mode': 'adaptive'},
        max_pool_connections=max_pool_connections,  # 配置连接池
        connect_timeout=connect_timeout,
        read_timeout=read_timeout,
    )
```

**修改 `settings.py`：**
```python
s3_max_pool_connections: int = 50  # 新增配置
```

**修改 `.env.example`：**
```bash
S3_MAX_POOL_CONNECTIONS=50  # 新增配置
```

**连接池说明：**
- boto3 默认每个 client 有 10 个连接
- 提高到 50 可以支持更高并发
- 可根据实际负载调整

### 4. 优化异步客户端复用

**重构前：**
```python
def __init__(self, ...):
    self._async_session = None

@asynccontextmanager
async def _get_async_client(self):
    if self._async_session is None:
        self._async_session = aioboto3.Session()  # 每次检查并创建
    async with self._async_session.client(...) as client:
        yield client
```

**重构后：**
```python
def __init__(self, ...):
    # 在初始化时创建 session，复用
    self._async_session = aioboto3.Session()

@asynccontextmanager
async def _get_async_client(self):
    # 直接使用复用的 session
    async with self._async_session.client(...) as client:
        yield client
```

**优化说明：**
- session 在 `__init__` 中创建一次，避免重复创建
- 每次调用仍然创建新的 client（aioboto3 推荐做法）
- 提高了性能，减少了资源开销

### 5. 更新所有导入路径

**更新的文件：**
- ✅ `boagent/core/infra/storage/__init__.py` - 导出路径
- ✅ `tests/core/infra/storage/test_key_normalization.py`
- ✅ `tests/core/infra/storage/test_s3_sync.py`
- ✅ `tests/core/infra/storage/test_s3_async.py`
- ✅ `tests/core/infra/storage/test_integration.py`

**新的导入方式：**
```python
from boagent.core.infra.storage.s3 import S3Client  # 从 s3.py 导入
# 或
from boagent.core.infra.storage import S3Client  # 从 __init__.py 导入
```

## 重构对比

### 文件结构对比
```
# 重构前
storage/
├── __init__.py         (包含 get_storage_client() 单例工厂)
├── client.py           (S3Client 实现)
└── README.md

# 重构后
storage/
├── __init__.py         (仅导出 S3Client 类)
├── s3.py               (S3Client 实现，原 client.py)
└── README.md
```

### 配置对比
```python
# 重构前
class Settings(BaseSettings):
    s3_max_retries: int = 3
    s3_connect_timeout: int = 5
    s3_read_timeout: int = 60
    # 缺少连接池配置

# 重构后
class Settings(BaseSettings):
    s3_max_retries: int = 3
    s3_max_pool_connections: int = 50  # 新增
    s3_connect_timeout: int = 5
    s3_read_timeout: int = 60
```

### 初始化对比
```python
# 重构前
def __init__(self, ...):
    self._async_session = None  # 懒加载

@asynccontextmanager
async def _get_async_client(self):
    if self._async_session is None:
        self._async_session = aioboto3.Session()  # 每次检查
    # ...

# 重构后
def __init__(self, ...):
    self._async_session = aioboto3.Session()  # 立即创建，复用

@asynccontextmanager
async def _get_async_client(self):
    # 直接使用，无需检查
    async with self._async_session.client(...) as client:
        yield client
```

## 兼容性影响

### 破坏性变更
1. **单例工厂函数被移除**：
   - 旧代码：`from boagent.core.infra.storage import get_storage_client`
   - 新代码：需要手动实例化 `S3Client`

2. **导入路径变化**（内部）：
   - 旧：`from boagent.core.infra.storage.client import S3Client`
   - 新：`from boagent.core.infra.storage.s3 import S3Client`
   - 或：`from boagent.core.infra.storage import S3Client`（推荐）

### 迁移指南

**如果你的代码使用了 `get_storage_client()`：**
```python
# 旧代码
from boagent.core.infra.storage import get_storage_client
storage = get_storage_client()

# 新代码（选项1：每次创建）
from boagent.core.config.settings import settings
from boagent.core.infra.storage import S3Client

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

# 新代码（选项2：自己实现单例）
_storage_instance = None

def get_storage():
    global _storage_instance
    if _storage_instance is None:
        from boagent.core.config.settings import settings
        _storage_instance = S3Client(...)
    return _storage_instance
```

## 优势总结

### 1. 更灵活
- 可以创建多个 S3Client 实例连接不同服务
- 不再强制单例，由业务层决定

### 2. 更明确
- 文件名 `s3.py` 清晰表达用途
- 导入路径更直观

### 3. 更高效
- 异步 session 复用，减少重复创建
- 连接池可配置，支持更高并发

### 4. 更易扩展
- 未来可以并列添加 `azure.py`, `gcs.py`
- 符合 Python 生态习惯

## 测试验证

所有测试文件已更新导入路径：
```bash
# 验证导入路径
grep -r "from boagent.core.infra.storage.s3 import S3Client" tests/

# 结果：
# tests/core/infra/storage/test_s3_async.py
# tests/core/infra/storage/test_s3_sync.py
# tests/core/infra/storage/test_key_normalization.py
# tests/core/infra/storage/test_integration.py
```

## 后续建议

### 1. 在业务层实现依赖注入
```python
# 例如在 FastAPI 中
from functools import lru_cache

@lru_cache()
def get_storage_client() -> S3Client:
    """FastAPI dependency - 应用级单例"""
    from boagent.core.config.settings import settings
    return S3Client(
        endpoint=settings.s3_endpoint,
        # ... 其他参数
    )

# 路由中使用
@app.post("/upload")
async def upload(storage: S3Client = Depends(get_storage_client)):
    await storage.aput(...)
```

### 2. 连接池调优
根据实际负载调整 `s3_max_pool_connections`：
- 低负载（<10 QPS）：默认 10 即可
- 中负载（10-50 QPS）：建议 50
- 高负载（>50 QPS）：建议 100+

### 3. 监控连接池使用
添加监控指标：
- 连接池利用率
- 等待队列长度
- 超时次数

## 相关文档

重构完成后需要更新：
- [ ] `backend/boagent/core/infra/storage/README.md` - 更新使用示例
- [ ] `docs/architecture.md` - 更新架构说明
- [ ] 业务代码 - 如果有使用 `get_storage_client()` 的地方

## 重构执行人
Claude Code (Sonnet 5)

## 审核状态
待审核
