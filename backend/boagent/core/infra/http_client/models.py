"""出站 HTTP 客户端的公共配置与响应模型。"""

from dataclasses import dataclass
from dataclasses import field
from typing import Any
from typing import Literal
from typing import Mapping


HttpResponseMode = Literal['auto', 'json', 'text', 'bytes']


@dataclass(frozen=True)
class HttpAuth:
    """描述通用 HTTP 认证信息。"""

    kind: Literal['basic', 'bearer', 'api_key_header', 'api_key_query']
    token: str | None = None
    username: str | None = None
    password: str | None = None
    name: str | None = None
    value: str | None = None

    @classmethod
    def basic(cls, username: str, password: str) -> 'HttpAuth':
        """创建 Basic 认证配置。"""
        return cls(
            kind='basic',
            username=username,
            password=password,
        )

    @classmethod
    def bearer(cls, token: str) -> 'HttpAuth':
        """创建 Bearer 认证配置。"""
        return cls(kind='bearer', token=token)

    @classmethod
    def api_key_header(cls, name: str, value: str) -> 'HttpAuth':
        """创建 Header API Key 认证配置。"""
        return cls(kind='api_key_header', name=name, value=value)

    @classmethod
    def api_key_query(cls, name: str, value: str) -> 'HttpAuth':
        """创建 Query API Key 认证配置。"""
        return cls(kind='api_key_query', name=name, value=value)


@dataclass(frozen=True)
class HttpTimeout:
    """定义连接、读取、写入和总超时（秒）。"""

    total: float = 30.0
    connect: float = 10.0
    read: float = 30.0
    write: float = 30.0


@dataclass(frozen=True)
class HttpRetryConfig:
    """定义 HTTP 重试策略。"""

    max_retries: int = 0
    backoff_factor: float = 0.5
    status_codes: frozenset[int] = field(
        default_factory=lambda: frozenset({429, 500, 502, 503, 504}),
    )
    retry_non_idempotent: bool = False


@dataclass(frozen=True)
class HttpClientConfig:
    """定义同步和异步客户端共用的默认配置。"""

    timeout: HttpTimeout = field(default_factory=HttpTimeout)
    proxy_url: str | None = None
    verify_ssl: bool = True
    ca_bundle: str | None = None
    client_cert: str | tuple[str, str] | None = None
    trust_env: bool = True
    follow_redirects: bool = True
    max_connections: int = 100
    max_keepalive_connections: int = 20
    max_response_size: int = 10 * 1024 * 1024
    retry: HttpRetryConfig = field(default_factory=HttpRetryConfig)


@dataclass(frozen=True)
class HttpResponse:
    """封装与底层 HTTP 库无关的响应结果。"""

    url: str
    status_code: int
    headers: dict[str, str]
    body: Any
    content: bytes
    is_truncated: bool = False

    def raise_for_status(self) -> 'HttpResponse':
        """状态码非成功时抛出 HTTP 状态异常。"""
        if self.status_code < 200 or self.status_code >= 300:
            from boagent.core.infra.http_client.errors import HttpStatusError

            raise HttpStatusError(
                status_code=self.status_code,
                url=self.url,
                response=self,
            )
        return self


@dataclass(frozen=True)
class RequestOptions:
    """表示一次请求的可覆盖选项。"""

    method: str
    url: str
    params: Mapping[str, Any] | None = None
    headers: Mapping[str, str] | None = None
    json: Any = None
    data: Mapping[str, Any] | str | bytes | None = None
    content: bytes | None = None
    auth: HttpAuth | None = None
    timeout: HttpTimeout | None = None
    proxy: str | None = None
    verify_ssl: bool | None = None
    ca_bundle: str | None = None
    client_cert: str | tuple[str, str] | None = None
    response_mode: HttpResponseMode = 'auto'
    raise_for_status: bool = False
    retries: int | None = None
    retry_non_idempotent: bool | None = None

    def __post_init__(self) -> None:
        """校验请求方法和互斥请求体。"""
        if not self.url:
            raise ValueError('HTTP request URL cannot be empty')
        if self.response_mode not in {'auto', 'json', 'text', 'bytes'}:
            raise ValueError(f'Unsupported response mode: {self.response_mode}')
        body_count = sum(
            value is not None
            for value in (self.json, self.data, self.content)
        )
        if body_count > 1:
            raise ValueError('json, data, and content are mutually exclusive')


__all__ = [
    'HttpAuth',
    'HttpClientConfig',
    'HttpResponse',
    'HttpResponseMode',
    'HttpRetryConfig',
    'HttpTimeout',
    'RequestOptions',
]
