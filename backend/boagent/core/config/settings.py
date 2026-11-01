"""读取环境、暴露进程配置。"""

from pydantic_settings import BaseSettings
from pydantic_settings import SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file='.env',
        env_file_encoding='utf-8',
        extra='ignore',
    )

    app_env: str = 'dev'
    api_host: str = '0.0.0.0'
    api_port: int = 7778
    debug: bool = False

    # 日志配置：是否启用颜色输出（默认跟随 app_env）
    log_color: bool | None = None

    @property
    def _log_color_resolved(self) -> bool:
        """解析 log_color 的实际值：None 时跟随 app_env。"""
        if self.log_color is None:
            return self.app_env == 'dev'
        return self.log_color

    database_url: str

    # Redis 配置
    redis_url: str
    redis_max_connections: int = 50

    jwt_secret: str
    jwt_expire_minutes: int = 60 * 24
    crypto_key: str

    # Agent 运行时 spec 文件目录（相对路径相对于进程当前工作目录）
    ai_dir: str = '.data'

    # Session workspace 目录名，可通过 WORKSPACE_DIR / WORKSPACE_DEBUG_DIR 覆盖
    workspace_dir: str = 'workspaces'
    workspace_debug_dir: str = 'workspaces_debug'

    # Skill 本地物化目录，必须位于持久化且可写的文件系统
    skill_storage_dir: str = '.data/skills'

    # 对象存储配置
    storage_type: str = 's3'
    s3_endpoint: str = 'http://localhost:9000'
    s3_access_key: str = 'boagents'
    s3_secret_key: str = 'boagents123'
    s3_bucket: str = 'boagent'
    s3_region: str = 'us-east-1'
    s3_use_ssl: bool = False
    s3_max_retries: int = 3
    s3_max_pool_connections: int = 50
    s3_connect_timeout: int = 5
    s3_read_timeout: int = 60

    # 向量数据库配置
    vector_store_type: str = 'chroma'  # "milvus" | "chroma"

    # Milvus 配置
    milvus_host: str = 'localhost'
    milvus_port: int = 19530
    milvus_user: str = ''
    milvus_password: str = ''
    milvus_secure: bool = False
    milvus_timeout: int = 30
    milvus_max_retries: int = 3

    # ChromaDB 配置
    chroma_persist_directory: str = '.data/chroma'

    # 通用向量配置
    vector_default_metric_type: str = 'COSINE'  # L2, IP, COSINE

    # 图数据库配置
    graph_store_type: str = 'nebula'
    nebula_host: str = 'localhost'
    nebula_port: int = 9669
    nebula_user: str = 'root'
    nebula_password: str = 'nebula'

    # 全文搜索配置
    elasticsearch_url: str = 'http://localhost:9200'
    elasticsearch_max_retries: int = 3
    elasticsearch_timeout: int = 30

    # 出站 HTTP 客户端配置
    http_total_timeout: float = 30.0
    http_connect_timeout: float = 10.0
    http_read_timeout: float = 30.0
    http_write_timeout: float = 30.0
    http_proxy_url: str = ''
    http_verify_ssl: bool = True
    http_ca_bundle: str = ''
    http_client_cert: str = ''
    http_trust_env: bool = True
    http_follow_redirects: bool = True
    http_max_connections: int = 100
    http_max_keepalive_connections: int = 20
    http_max_response_size: int = 10 * 1024 * 1024
    http_max_retries: int = 0
    http_retry_backoff_factor: float = 0.5
    http_retry_status_codes: list[int] = [429, 500, 502, 503, 504]
    http_retry_non_idempotent: bool = False

    # MCP 运行时安全开关
    # 是否允许远程 MCP 指向私网/回环地址；仅本地联调开启，生产必须为 false。
    mcp_allow_private_hosts: bool = False
    # STDIO MCP 允许执行的命令白名单，逗号分隔；留空表示不限制。
    mcp_stdio_allowed_commands: str = ''

    cors_origins: list[str] = ['http://localhost:7777']


settings = Settings()
