"""HTTP 客户端配置、认证和响应辅助函数。"""

import base64
import json
from collections.abc import Mapping
from typing import Any
from urllib.parse import urlencode

from boagent.core.config import settings
from boagent.core.infra.http_client.models import HttpAuth
from boagent.core.infra.http_client.models import HttpClientConfig
from boagent.core.infra.http_client.models import HttpResponse
from boagent.core.infra.http_client.models import HttpRetryConfig
from boagent.core.infra.http_client.models import HttpTimeout
from boagent.core.infra.http_client.models import RequestOptions


def default_config() -> HttpClientConfig:
    """从应用 Settings 读取 HTTP 客户端默认配置。"""
    timeout = HttpTimeout(
        total=settings.http_total_timeout,
        connect=settings.http_connect_timeout,
        read=settings.http_read_timeout,
        write=settings.http_write_timeout,
    )
    retry = HttpRetryConfig(
        max_retries=settings.http_max_retries,
        backoff_factor=settings.http_retry_backoff_factor,
        status_codes=frozenset(settings.http_retry_status_codes),
        retry_non_idempotent=settings.http_retry_non_idempotent,
    )
    client_cert = settings.http_client_cert or None
    return HttpClientConfig(
        timeout=timeout,
        proxy_url=settings.http_proxy_url or None,
        verify_ssl=settings.http_verify_ssl,
        ca_bundle=settings.http_ca_bundle or None,
        client_cert=client_cert,
        trust_env=settings.http_trust_env,
        follow_redirects=settings.http_follow_redirects,
        max_connections=settings.http_max_connections,
        max_keepalive_connections=settings.http_max_keepalive_connections,
        max_response_size=settings.http_max_response_size,
        retry=retry,
    )


def merge_timeout(
    base: HttpTimeout,
    override: HttpTimeout | None,
) -> HttpTimeout:
    """返回请求级超时或默认超时。"""
    return override or base


def build_headers(
    headers: Mapping[str, str] | None,
    auth: HttpAuth | None,
) -> dict[str, str]:
    """合并请求头并应用通用认证配置。"""
    result = dict(headers or {})
    if auth is None:
        return result
    if auth.kind == 'basic':
        if auth.username is None or auth.password is None:
            raise ValueError('Basic authentication requires username and password')
        token = base64.b64encode(
            f'{auth.username}:{auth.password}'.encode('utf-8'),
        ).decode('ascii')
        result['Authorization'] = f'Basic {token}'
    elif auth.kind == 'bearer':
        if not auth.token:
            raise ValueError('Bearer authentication requires a token')
        result['Authorization'] = f'Bearer {auth.token}'
    elif auth.kind == 'api_key_header':
        if not auth.name or auth.value is None:
            raise ValueError('Header API key requires name and value')
        result[auth.name] = auth.value
    elif auth.kind == 'api_key_query':
        raise ValueError('Query API key must be applied to request parameters')
    else:
        raise ValueError(f'Unsupported authentication type: {auth.kind}')
    return result


def build_params(
    params: Mapping[str, Any] | None,
    auth: HttpAuth | None,
) -> dict[str, Any] | None:
    """合并查询参数并应用 Query API Key。"""
    result = dict(params or {})
    if auth is not None and auth.kind == 'api_key_query':
        if not auth.name or auth.value is None:
            raise ValueError('Query API key requires name and value')
        result[auth.name] = auth.value
    return result or None


def build_request_options(
    method: str,
    url: str,
    *,
    params: Mapping[str, Any] | None = None,
    headers: Mapping[str, str] | None = None,
    json_body: Any = None,
    data: Mapping[str, Any] | str | bytes | None = None,
    content: bytes | None = None,
    auth: HttpAuth | None = None,
    timeout: HttpTimeout | None = None,
    proxy: str | None = None,
    verify_ssl: bool | None = None,
    ca_bundle: str | None = None,
    client_cert: str | tuple[str, str] | None = None,
    response_mode: str = 'auto',
    raise_for_status: bool = False,
    retries: int | None = None,
    retry_non_idempotent: bool | None = None,
) -> RequestOptions:
    """构造统一请求选项。"""
    return RequestOptions(
        method=method.upper(),
        url=url,
        params=build_params(params, auth),
        headers=build_headers(headers, auth),
        json=json_body,
        data=data,
        content=content,
        auth=None,
        timeout=timeout,
        proxy=proxy,
        verify_ssl=verify_ssl,
        ca_bundle=ca_bundle,
        client_cert=client_cert,
        response_mode=response_mode,  # type: ignore[arg-type]
        raise_for_status=raise_for_status,
        retries=retries,
        retry_non_idempotent=retry_non_idempotent,
    )


def parse_response_body(
    content: bytes,
    content_type: str,
    mode: str,
    url: str,
) -> Any:
    """按响应模式解析响应内容。"""
    if mode == 'bytes':
        return content
    if mode == 'json' or (
        mode == 'auto' and 'json' in content_type.lower()
    ):
        try:
            return json.loads(content.decode('utf-8'))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            from boagent.core.infra.http_client.errors import HttpResponseParseError

            raise HttpResponseParseError(url, exc) from exc
    return content.decode('utf-8', errors='replace')


def make_response(
    *,
    url: str,
    status_code: int,
    headers: Mapping[str, str],
    content: bytes,
    response_mode: str,
    max_response_size: int,
) -> HttpResponse:
    """将原始响应转换为统一响应模型。"""
    is_truncated = len(content) > max_response_size
    limited_content = content[:max_response_size]
    content_type = headers.get('content-type', '')
    body = parse_response_body(
        limited_content,
        content_type,
        response_mode,
        url,
    )
    return HttpResponse(
        url=url,
        status_code=status_code,
        headers=dict(headers),
        body=body,
        content=limited_content,
        is_truncated=is_truncated,
    )


def retry_delay(attempt: int, factor: float) -> float:
    """计算指数退避秒数。"""
    return factor * (2**attempt)


def is_retryable_method(method: str, allow_non_idempotent: bool) -> bool:
    """判断请求方法是否允许自动重试。"""
    return allow_non_idempotent or method.upper() in {
        'GET',
        'HEAD',
        'OPTIONS',
        'PUT',
        'DELETE',
    }


def append_params(url: str, params: Mapping[str, Any] | None) -> str:
    """将查询参数拼接到 URL，用于异常信息和测试。"""
    if not params:
        return url
    separator = '&' if '?' in url else '?'
    return f'{url}{separator}{urlencode(params, doseq=True)}'


__all__ = [
    'append_params',
    'build_headers',
    'build_params',
    'build_request_options',
    'default_config',
    'is_retryable_method',
    'make_response',
    'merge_timeout',
    'parse_response_body',
    'retry_delay',
]
