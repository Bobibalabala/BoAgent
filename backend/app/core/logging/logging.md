# core/logging

结构化日志的初始化。只配格式和上下文（尤其是 `request_id`），**不写业务打点文案、不上报指标。**

本目录：`setup.py`。`main.py` 创建 app 之前调一次。

## 边界

| 在这里 | 不在这里 |
|--------|----------|
| 进程级 logging 配置 | 某次「创建 Agent 失败」的业务句子 |
| 让每条日志带上 request_id | 指标、追踪后端、APM |
| 统一字段名、级别 | 把密钥、token、密码打出来 |

业务模块 `import logging` 后 `logger.info(...)` 即可，不要每个模块再包一套 Logger。

## setup.py

用标准库 `logging`，输出一行一条 JSON（或 key=value，先定 JSON），便于以后收集。字段至少：

| 字段 | 来源 |
|------|------|
| `timestamp` | 日志时间，ISO |
| `level` | INFO / WARNING / ERROR |
| `logger` | logger 名 |
| `message` | 短句 |
| `request_id` | 有则带上，没有则空 |

`request_id` 用 `contextvars`，不靠传参串到每一层：

1. `RequestIdMiddleware` 写入 context var（和 `request.state` 同一份号）。
2. 日志 Filter / Factory 读这个 var，填进每条记录。
3. 以后若有队列任务，入口自己 `set` 一个号，结束时清掉。

```python
def setup_logging() -> None:
    """进程启动时调一次。重复调用应幂等。"""
```

级别：`dev` 可以 DEBUG，其它默认 INFO。不要在代码里按模块散落 `basicConfig`。

## 谁在什么时候调

| 进程 | 何时 |
|------|------|
| API（uvicorn） | `main.py` 创建 app 之前 |

以后若加 worker，复用同一个 `setup_logging()`，不要另写格式。

## 不打什么

明文密码、JWT、`crypto.decrypt` 的结果、模型 API Key。需要对照时打掩码（后四位）或只打资源 id。异常栈只在 ERROR、且只进日志，不进 HTTP 信封。
