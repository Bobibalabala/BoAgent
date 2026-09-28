# core/infra/http_client

通用出站 HTTP 客户端，隔离业务代码与 `httpx` / `aiohttp` 的具体响应对象。

## 公共 API

- `HttpClient`：同步客户端，提供 `request()` 和常用 HTTP 方法。
- `AsyncHttpClient`：异步客户端，提供异步 `request()` 和常用 HTTP 方法。
- `HttpResponse`：统一响应模型，包含 `url`、`status_code`、`headers`、`body`、`content` 和 `is_truncated`。
- `HttpAuth`：Basic、Bearer、Header API Key、Query API Key 配置。
- `HttpClientConfig`：超时、代理、TLS、连接池、响应大小和重试默认配置。

## 使用

同步调用：

```python
from boagent.core.infra.http_client import HttpClient

with HttpClient() as client:
    response = client.get(
        'https://example.com/api',
        headers={'Accept': 'application/json'},
    )
    response.raise_for_status()
```

异步调用：

```python
from boagent.core.infra.http_client import AsyncHttpClient

async with AsyncHttpClient() as client:
    response = await client.post(
        'https://example.com/api',
        json={'name': 'BoAgent'},
    )
```

客户端可以不显式启动，首次请求时会懒加载底层会话；在应用生命周期中推荐显式调用 `startup()` / `astartup()` 和 `shutdown()` / `ashutdown()`，以便集中释放连接池。

## 请求和响应

支持 `GET`、`POST`、`PUT`、`PATCH`、`DELETE`、`HEAD`、`OPTIONS`，以及：

- `params`：查询参数；
- `headers`：请求头；
- `json`：JSON 请求体；
- `data`：表单、文本或字节请求体；
- `content`：原始字节请求体；
- `response_mode`：`auto`、`json`、`text` 或 `bytes`；
- `raise_for_status=True`：对非 2xx 响应抛出 `HttpStatusError`。

默认情况下非 2xx 响应仍会返回 `HttpResponse`，由调用方决定如何处理。

## 配置

配置从 `Settings` 读取，字段使用 `HTTP_` 前缀，因此可以在 `.env` 或进程环境变量中设置：

- `HTTP_TOTAL_TIMEOUT`、`HTTP_CONNECT_TIMEOUT`、`HTTP_READ_TIMEOUT`、`HTTP_WRITE_TIMEOUT`；
- `HTTP_PROXY_URL`；
- `HTTP_VERIFY_SSL`、`HTTP_CA_BUNDLE`、`HTTP_CLIENT_CERT`；
- `HTTP_FOLLOW_REDIRECTS`、`HTTP_TRUST_ENV`；
- `HTTP_MAX_CONNECTIONS`、`HTTP_MAX_KEEPALIVE_CONNECTIONS`、`HTTP_MAX_RESPONSE_SIZE`；
- `HTTP_MAX_RETRIES`、`HTTP_RETRY_BACKOFF_FACTOR`、`HTTP_RETRY_STATUS_CODES`、`HTTP_RETRY_NON_IDEMPOTENT`。

请求级 `timeout`、`proxy`、TLS 和重试参数可以覆盖默认配置。代理和证书配置会在创建底层会话时应用。

## 重试和地址范围

重试默认关闭。启用后只对配置的瞬时状态或传输错误重试；非幂等方法必须显式允许重试。

当前版本不对 URL、域名或 IP 地址进行白名单/黑名单限制，调用方提供的地址由底层 HTTP 客户端处理。调用方仍应根据自身业务边界谨慎传入地址。
