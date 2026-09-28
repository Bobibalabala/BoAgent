"""出站 HTTP 客户端的稳定异常类型。"""

from typing import Any


class HttpClientError(Exception):
    """HTTP 客户端错误基类。"""


class HttpClientLifecycleError(HttpClientError):
    """客户端生命周期状态不允许当前操作。"""


class HttpTimeoutError(HttpClientError):
    """请求超过配置的超时时间。"""

    def __init__(self, url: str, message: str = 'HTTP request timed out') -> None:
        self.url = url
        super().__init__(f'{message}: {url}')


class HttpNetworkError(HttpClientError):
    """请求未能建立或维持网络连接。"""

    def __init__(self, url: str, cause: Exception) -> None:
        self.url = url
        self.cause = cause
        super().__init__(f'HTTP network request failed: {url}')


class HttpResponseParseError(HttpClientError):
    """响应内容无法按请求模式解析。"""

    def __init__(self, url: str, cause: Exception) -> None:
        self.url = url
        self.cause = cause
        super().__init__(f'Failed to parse HTTP response: {url}')


class HttpStatusError(HttpClientError):
    """HTTP 响应状态码表示请求失败。"""

    def __init__(self, status_code: int, url: str, response: Any = None) -> None:
        self.status_code = status_code
        self.url = url
        self.response = response
        super().__init__(f'HTTP request returned status {status_code}: {url}')


__all__ = [
    'HttpClientError',
    'HttpClientLifecycleError',
    'HttpNetworkError',
    'HttpResponseParseError',
    'HttpStatusError',
    'HttpTimeoutError',
]
