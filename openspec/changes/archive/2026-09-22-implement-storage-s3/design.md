## Context

当前 `core.infra.storage` 目录存在基础框架（`base.py`、`s3.py`、`local.py`），但都是空实现。项目已有 `database` 和 `cache` 模块作为参考，它们都采用"单类 + 工厂函数"模式，同时支持同步和异步操作（异步方法以 'a' 开头）。

BoAgent 需要存储能力用于：
- Agent 工作区文件管理
- 用户上传的附件
- Agent 生成的输出产物
- 技能/工具的资源文件

开发环境使用 MinIO（兼容 S3 API），生产环境可使用 AWS S3、MinIO、阿里云 OSS 等。

## Goals / Non-Goals

**Goals:**
- 提供 MVP 功能：上传、下载、删除、检查存在、获取元数据、列出对象
- 同步和异步双接口，符合 FastAPI 异步路由需求
- 开发环境开箱即用（合理的默认配置）
- 进程级单例，懒加载连接
- 自动创建 Bucket、Key 规范化、内置重试

**Non-Goals:**
- 不实现预签名 URL（第二阶段）
- 不实现大文件分片上传（第二阶段）
- 不实现批量操作（第二阶段）
- 不支持多 Bucket 切换
- 不封装自定义异常（直接透传 boto3 异常）

## Decisions

### 决策 1：去掉抽象基类，只保留 S3Client

**选择：** 直接实现 S3Client，删除 `base.py` 和 `local.py`

**理由：**
- S3 API 已是事实标准（MinIO、OSS、COS 都兼容）
- Local 实现与 S3 能力差距太大（无法实现预签名 URL、分片上传等）
- 开发环境可用 MinIO，测试时可 Mock S3Client
- cache 和 database 的抽象有价值（接口一致），但 storage 的抽象价值低

**替代方案：** 保留 BaseStorageClient 抽象类 → 被拒绝，因为过度设计且维护成本高

### 决策 2：方法命名使用 put/get/delete

**选择：** `put()`、`get()`、`delete()`、`exists()`、`get_metadata()`、`list()`

**理由：**
- 简洁直观，符合存储语义
- 用户要求简化原来的 `put_object`、`get_object` 等命名
- 与 cache 模块风格接近（set/get/delete）

**替代方案：**
- `save/load/delete` → 被拒绝，用户更倾向 put/get
- `upload/download/delete` → 被拒绝，太长

### 决策 3：同步 + 异步双接口，单类实现

**选择：** 一个 S3Client 类同时提供同步方法和异步方法（以 'a' 前缀）

**理由：**
- 对齐 database 和 cache 的设计模式
- 单一入口，用户可根据场景选择
- 内部维护两个客户端：boto3（同步）和 aioboto3（异步）

**实现：**
```python
class S3Client:
    def __init__(...):
        self._sync_client = None      # boto3.client (懒加载)
        self._async_session = None    # aioboto3.Session (懒加载)
    
    def put(...): ...                 # 同步
    async def aput(...): ...          # 异步
```

**替代方案：** 分离为 S3SyncClient 和 S3AsyncClient → 被拒绝，维护成本高且不符合项目风格

### 决策 4：异常直接透传，不封装

**选择：** boto3 的异常直接抛出，不映射到自定义异常类

**理由：**
- 用户明确要求直接透传
- boto3 异常信息已经足够详细
- 减少维护成本，避免异常映射层

**替代方案：** 封装 StorageError、ObjectNotFoundError 等 → 被拒绝

### 决策 5：Key 规范化

**选择：** 在每个方法中自动规范化 key

**规则：**
- 去除前导和尾部斜杠（S3 不允许前导斜杠）
- 防止路径穿越（`..`）
- 合并多个连续斜杠
- 不允许空 key

**理由：**
- 防止安全问题（路径穿越）
- 统一 key 格式，避免业务层错误
- 用户明确要求

### 决策 6：自动创建 Bucket

**选择：** 首次连接时检查 Bucket 是否存在，不存在则创建

**理由：**
- 开发环境更友好，减少手动配置
- 创建失败只记录警告不抛异常（可能权限不足）
- 用户明确要求

### 决策 7：内置重试机制

**选择：** 使用 boto3 的内置重试配置

**配置：**
```python
Config(
    retries={'max_attempts': 3, 'mode': 'adaptive'},
    connect_timeout=5,
    read_timeout=60,
)
```

**理由：**
- boto3 自带重试机制，无需重复实现
- adaptive 模式根据错误类型智能调整
- 用户明确要求重试功能

### 决策 8：配置默认值

**选择：** settings 中提供开发环境友好的默认值

**默认值：**
- `s3_endpoint`: `http://localhost:9000`
- `s3_access_key`: `boagents`
- `s3_secret_key`: `boagents123`
- `s3_bucket`: `boagent`

**理由：**
- 启动 MinIO 后即可使用，无需配置
- 生产环境通过环境变量覆盖
- 对齐 milvus、nebula 等模块的做法

### 决策 9：DEBUG 日志记录

**选择：** 每个操作记录 DEBUG 级别日志

**格式：**
```python
logger.debug(f"[Storage] PUT {key} (size: {size})")
logger.debug(f"[Storage] PUT success: {key}")
logger.error(f"[Storage] PUT failed: {key}, error: {e}")
```

**理由：**
- 便于调试和问题排查
- 不影响生产环境性能（DEBUG 默认不输出）
- 用户明确要求

## Risks / Trade-offs

**[风险] boto3 和 aioboto3 版本兼容性问题**
→ 固定最低版本要求（boto3 >= 1.34.0, aioboto3 >= 12.0.0），定期测试

**[风险] MinIO 与 S3 的差异导致兼容性问题**
→ 使用标准 S3 API，避免使用 AWS 特有功能；集成测试同时覆盖 MinIO

**[风险] 异步客户端的上下文管理可能导致连接泄漏**
→ 使用 `async with` 确保连接正确关闭；添加连接池监控

**[权衡] 不封装异常导致业务代码需要处理 boto3 异常**
→ 接受这个权衡，因为 boto3 异常已经足够详细且标准化

**[权衡] 单例模式在多 Bucket 场景下不灵活**
→ MVP 阶段只支持单 Bucket，未来如需多 Bucket 可改为工厂模式

**[风险] Key 规范化可能与用户预期不符**
→ 记录清晰的规范化规则文档，异常时提示规范化后的 key

**[风险] 自动创建 Bucket 可能在权限受限环境失败**
→ 创建失败只记录警告不中断流程，允许后续操作继续（可能在有读写权限时仍能工作）
