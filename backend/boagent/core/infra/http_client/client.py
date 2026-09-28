"""同步出站 HTTP 客户端。"""

import asyncio
import ssl
import time
from collections.abc import Mapping
from typing import Any

import aiohttp
import httpx

from boagent.core.infra.http_client.errors import HttpClientLifecycleError
from boagent.core.infra.http_client.errors import HttpNetworkError
from boagent.core.infra.http_client.errors import HttpTimeoutError
from boagent.core.infra.http_client.helpers import build_request_options
from boagent.core.infra.http_client.helpers import default_config
from boagent.core.infra.http_client.helpers import is_retryable_method
from boagent.core.infra.http_client.helpers import make_response
from boagent.core.infra.http_client.helpers import retry_delay
from boagent.core.infra.http_client.models import HttpAuth
from boagent.core.infra.http_client.models import HttpClientConfig
from boagent.core.infra.http_client.models import HttpResponse
from boagent.core.infra.http_client.models import HttpTimeout


class HttpClient:
    """提供可复用的同步 HTTP 请求能力。"""

    def __init__(self, config: HttpClientConfig | None = None) -> None:
        """初始化同步客户端配置。"""
        self.config = config or default_config()
        self._client: httpx.Client | None = None
        self._closed = False

    def startup(self) -> None:
        """创建底层同步会话。"""
        if self._closed:
            raise HttpClientLifecycleError('HTTP client has been shut down')
        if self._client is not None:
            return
        self._client = httpx.Client(
            verify=self._verify_value(),
            cert=self.config.client_cert,
            trust_env=self.config.trust_env,
            follow_redirects=self.config.follow_redirects,
            proxy=self.config.proxy_url,
            timeout=self._timeout_value(self.config.timeout),
            limits=httpx.Limits(
                max_connections=self.config.max_connections,
                max_keepalive_connections=self.config.max_keepalive_connections,
            ),
        )

    def shutdown(self) -> None:
        """关闭底层同步会话。"""
        if self._client is not None:
            self._client.close()
            self._client = None
        self._closed = True

    def __enter__(self) -> 'HttpClient':
        """进入同步客户端上下文。"""
        self.startup()
        return self

    def __exit__(self, exc_type: Any, exc_value: Any, traceback: Any) -> None:
        """退出同步客户端上下文并释放资源。"""
        self.shutdown()

    def request(
        self,
        method: str,
        url: str,
        *,
        params: Mapping[str, Any] | None = None,
        headers: Mapping[str, str] | None = None,
        json: Any = None,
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
    ) -> HttpResponse:
        """发送同步 HTTP 请求并返回统一响应。"""
        options = build_request_options(
            method,
            url,
            params=params,
            headers=headers,
            json_body=json,
            data=data,
            content=content,
            auth=auth,
            timeout=timeout,
            proxy=proxy,
            verify_ssl=verify_ssl,
            ca_bundle=ca_bundle,
            client_cert=client_cert,
            response_mode=response_mode,
            raise_for_status=raise_for_status,
            retries=retries,
            retry_non_idempotent=retry_non_idempotent,
        )
        client = self._get_client()
        request_client = client
        if (
            options.proxy is not None
            or options.verify_ssl is not None
            or options.ca_bundle
            or options.client_cert
        ):
            request_client = self._create_request_client(options)
        max_retries = self.config.retry.max_retries if retries is None else retries
        allow_non_idempotent = (
            self.config.retry.retry_non_idempotent
            if retry_non_idempotent is None
            else retry_non_idempotent
        )
        can_retry = is_retryable_method(options.method, allow_non_idempotent)
        for attempt in range(max_retries + 1):
            try:
                response = request_client.request(
                    options.method,
                    options.url,
                    params=options.params,
                    headers=options.headers,
                    json=options.json,
                    data=options.data,
                    content=options.content,
                    timeout=self._timeout_value(options.timeout or self.config.timeout),
                    follow_redirects=self.config.follow_redirects,
                )
                result = make_response(
                    url=str(response.url),
                    status_code=response.status_code,
                    headers=response.headers,
                    content=response.content,
                    response_mode=options.response_mode,
                    max_response_size=self.config.max_response_size,
                )
                if (
                    result.status_code in self.config.retry.status_codes
                    and attempt < max_retries
                    and can_retry
                ):
                    if request_client is not client:
                        request_client.close()
                    time.sleep(retry_delay(attempt, self.config.retry.backoff_factor))
                    continue
                if options.raise_for_status:
                    try:
                        result.raise_for_status()
                    finally:
                        if request_client is not client:
                            request_client.close()
                    return result
                if request_client is not client:
                    request_client.close()
                return result
            except httpx.TimeoutException as exc:
                if request_client is not client:
                    request_client.close()
                if attempt < max_retries and can_retry:
                    if request_client is not client:
                        request_client.close()
                    time.sleep(retry_delay(attempt, self.config.retry.backoff_factor))
                    continue
                raise HttpTimeoutError(options.url) from exc
            except httpx.HTTPError as exc:
                if request_client is not client:
                    request_client.close()
                if attempt < max_retries and can_retry:
                    if request_client is not client:
                        request_client.close()
                    time.sleep(retry_delay(attempt, self.config.retry.backoff_factor))
                    continue
                raise HttpNetworkError(options.url, exc) from exc
        raise AssertionError('HTTP retry loop exited without a result')

    def get(self, url: str, **kwargs: Any) -> HttpResponse:
        """发送 GET 请求。"""
        return self.request('GET', url, **kwargs)

    def post(self, url: str, **kwargs: Any) -> HttpResponse:
        """发送 POST 请求。"""
        return self.request('POST', url, **kwargs)

    def put(self, url: str, **kwargs: Any) -> HttpResponse:
        """发送 PUT 请求。"""
        return self.request('PUT', url, **kwargs)

    def patch(self, url: str, **kwargs: Any) -> HttpResponse:
        """发送 PATCH 请求。"""
        return self.request('PATCH', url, **kwargs)

    def delete(self, url: str, **kwargs: Any) -> HttpResponse:
        """发送 DELETE 请求。"""
        return self.request('DELETE', url, **kwargs)

    def head(self, url: str, **kwargs: Any) -> HttpResponse:
        """发送 HEAD 请求。"""
        return self.request('HEAD', url, **kwargs)

    def options(self, url: str, **kwargs: Any) -> HttpResponse:
        """发送 OPTIONS 请求。"""
        return self.request('OPTIONS', url, **kwargs)

    def _get_client(self) -> httpx.Client:
        """获取已启动的底层同步会话。"""
        if self._closed:
            raise HttpClientLifecycleError('HTTP client has been shut down')
        if self._client is None:
            self.startup()
        if self._client is None:
            raise HttpClientLifecycleError('HTTP sync client is not started')
        return self._client

    def _create_request_client(self, options: Any) -> httpx.Client:
        """为请求级代理或证书配置创建临时会话。"""
        verify: bool | str = self.config.verify_ssl
        if options.verify_ssl is not None:
            verify = options.verify_ssl
        if options.ca_bundle:
            verify = options.ca_bundle
        return httpx.Client(
            verify=verify,
            cert=options.client_cert or self.config.client_cert,
            trust_env=self.config.trust_env,
            follow_redirects=self.config.follow_redirects,
            proxy=options.proxy or self.config.proxy_url,
            timeout=self._timeout_value(options.timeout or self.config.timeout),
            limits=httpx.Limits(
                max_connections=self.config.max_connections,
                max_keepalive_connections=self.config.max_keepalive_connections,
            ),
        )

    def _verify_value(self) -> bool | str:
        """转换默认 TLS 校验配置为 httpx 参数。"""
        if self.config.ca_bundle:
            return self.config.ca_bundle
        return self.config.verify_ssl

    @staticmethod
    def _timeout_value(timeout: HttpTimeout) -> httpx.Timeout:
        """转换公共超时模型为 httpx 超时对象。"""
        return httpx.Timeout(
            timeout.total,
            connect=timeout.connect,
            read=timeout.read,
            write=timeout.write,
        )


class AsyncHttpClient:
    """提供可复用的异步 HTTP 请求能力。"""

    def __init__(self, config: HttpClientConfig | None = None) -> None:
        """初始化异步客户端配置。"""
        self.config = config or default_config()
        self._session: aiohttp.ClientSession | None = None
        self._closed = False

    async def astartup(self) -> None:
        """创建底层异步会话。"""
        if self._closed:
            raise HttpClientLifecycleError('HTTP client has been shut down')
        if self._session is not None:
            return
        connector = aiohttp.TCPConnector(
            limit=self.config.max_connections,
            limit_per_host=self.config.max_keepalive_connections,
            ssl=self._ssl_context(),
        )
        timeout = self._timeout_value(self.config.timeout)
        self._session = aiohttp.ClientSession(
            connector=connector,
            timeout=timeout,
            trust_env=self.config.trust_env,
        )

    async def ashutdown(self) -> None:
        """关闭底层异步会话。"""
        if self._session is not None:
            await self._session.close()
            self._session = None
        self._closed = True

    async def __aenter__(self) -> 'AsyncHttpClient':
        """进入异步客户端上下文。"""
        await self.astartup()
        return self

    async def __aexit__(self, exc_type: Any, exc_value: Any, traceback: Any) -> None:
        """退出异步客户端上下文并释放资源。"""
        await self.ashutdown()

    async def request(
        self,
        method: str,
        url: str,
        *,
        params: Mapping[str, Any] | None = None,
        headers: Mapping[str, str] | None = None,
        json: Any = None,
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
    ) -> HttpResponse:
        """发送异步 HTTP 请求并返回统一响应。"""
        options = build_request_options(
            method,
            url,
            params=params,
            headers=headers,
            json_body=json,
            data=data,
            content=content,
            auth=auth,
            timeout=timeout,
            proxy=proxy,
            verify_ssl=verify_ssl,
            ca_bundle=ca_bundle,
            client_cert=client_cert,
            response_mode=response_mode,
            raise_for_status=raise_for_status,
            retries=retries,
            retry_non_idempotent=retry_non_idempotent,
        )
        session = await self._get_session()
        max_retries = self.config.retry.max_retries if retries is None else retries
        allow_non_idempotent = (
            self.config.retry.retry_non_idempotent
            if retry_non_idempotent is None
            else retry_non_idempotent
        )
        can_retry = is_retryable_method(options.method, allow_non_idempotent)
        for attempt in range(max_retries + 1):
            try:
                request_timeout = self._timeout_value(options.timeout or self.config.timeout)
                async with session.request(
                    options.method,
                    options.url,
                    params=options.params,
                    headers=options.headers,
                    json=options.json,
                    data=options.data if options.content is None else options.content,
                    timeout=request_timeout,
                    proxy=options.proxy or self.config.proxy_url,
                    ssl=self._request_ssl(options.verify_ssl, options.ca_bundle),
                    allow_redirects=self.config.follow_redirects,
                ) as response:
                    content_bytes = await self._read_content(response)
                    result = make_response(
                        url=str(response.url),
                        status_code=response.status,
                        headers=response.headers,
                        content=content_bytes,
                        response_mode=options.response_mode,
                        max_response_size=self.config.max_response_size,
                    )
                if (
                    result.status_code in self.config.retry.status_codes
                    and attempt < max_retries
                    and can_retry
                ):
                    await asyncio.sleep(retry_delay(attempt, self.config.retry.backoff_factor))
                    continue
                if options.raise_for_status:
                    result.raise_for_status()
                return result
            except asyncio.TimeoutError as exc:
                if attempt < max_retries and can_retry:
                    await asyncio.sleep(retry_delay(attempt, self.config.retry.backoff_factor))
                    continue
                raise HttpTimeoutError(options.url) from exc
            except (aiohttp.ClientError, OSError) as exc:
                if attempt < max_retries and can_retry:
                    await asyncio.sleep(retry_delay(attempt, self.config.retry.backoff_factor))
                    continue
                raise HttpNetworkError(options.url, exc) from exc
        raise AssertionError('HTTP retry loop exited without a result')

    async def get(self, url: str, **kwargs: Any) -> HttpResponse:
        """发送 GET 请求。"""
        return await self.request('GET', url, **kwargs)

    async def post(self, url: str, **kwargs: Any) -> HttpResponse:
        """发送 POST 请求。"""
        return await self.request('POST', url, **kwargs)

    async def put(self, url: str, **kwargs: Any) -> HttpResponse:
        """发送 PUT 请求。"""
        return await self.request('PUT', url, **kwargs)

    async def patch(self, url: str, **kwargs: Any) -> HttpResponse:
        """发送 PATCH 请求。"""
        return await self.request('PATCH', url, **kwargs)

    async def delete(self, url: str, **kwargs: Any) -> HttpResponse:
        """发送 DELETE 请求。"""
        return await self.request('DELETE', url, **kwargs)

    async def head(self, url: str, **kwargs: Any) -> HttpResponse:
        """发送 HEAD 请求。"""
        return await self.request('HEAD', url, **kwargs)

    async def options(self, url: str, **kwargs: Any) -> HttpResponse:
        """发送 OPTIONS 请求。"""
        return await self.request('OPTIONS', url, **kwargs)

    async def _get_session(self) -> aiohttp.ClientSession:
        """获取已启动的底层异步会话。"""
        if self._closed:
            raise HttpClientLifecycleError('HTTP client has been shut down')
        if self._session is None:
            await self.astartup()
        if self._session is None:
            raise HttpClientLifecycleError('HTTP async client is not started')
        return self._session

    async def _read_content(self, response: aiohttp.ClientResponse) -> bytes:
        """读取响应并限制内存中的响应大小。"""
        limit = self.config.max_response_size
        chunks: list[bytes] = []
        size = 0
        async for chunk in response.content.iter_chunked(64 * 1024):
            remaining = limit - size
            if remaining <= 0:
                break
            chunks.append(chunk[:remaining])
            size += len(chunks[-1])
            if len(chunk) > remaining:
                break
        return b''.join(chunks)

    def _ssl_context(self) -> ssl.SSLContext | bool:
        """转换默认 TLS 校验配置。"""
        if self.config.ca_bundle:
            context = ssl.create_default_context(cafile=self.config.ca_bundle)
            if not self.config.verify_ssl:
                context.check_hostname = False
                context.verify_mode = ssl.CERT_NONE
            return context
        return self.config.verify_ssl

    def _request_ssl(
        self,
        verify_ssl: bool | None,
        ca_bundle: str | None,
    ) -> ssl.SSLContext | bool:
        """转换请求级 TLS 校验配置。"""
        verify = self.config.verify_ssl if verify_ssl is None else verify_ssl
        bundle = ca_bundle or self.config.ca_bundle
        if bundle:
            context = ssl.create_default_context(cafile=bundle)
            if not verify:
                context.check_hostname = False
                context.verify_mode = ssl.CERT_NONE
            return context
        return verify

    @staticmethod
    def _timeout_value(timeout: HttpTimeout) -> aiohttp.ClientTimeout:
        """转换公共超时模型为 aiohttp 超时对象。"""
        return aiohttp.ClientTimeout(
            total=timeout.total,
            connect=timeout.connect,
            sock_read=timeout.read,
        )


__all__ = ['AsyncHttpClient', 'HttpClient']
