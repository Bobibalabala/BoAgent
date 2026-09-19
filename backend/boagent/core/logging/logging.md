# core/logging

统一日志的初始化与追踪 ID 管理。只配格式和上下文（trace_id），**不写业务打点文案、不上报指标。**

本目录：`setup.py`、`context.py`、`filters.py`。`main.py` 创建 app 之前调一次 `setup_logging()`。

## 边界

| 在这里 | 不在这里 |
|--------|----------|
| 进程级 logging 配置 | 某次「创建 Agent 失败」的业务句子 |
| 让每条日志带上 trace_id | 指标、追踪后端、APM |
| 统一格式、级别 | 把密钥、token、密码打出来 |
| 自动生成 fallback trace_id | 业务逻辑 |

业务模块 `import logging` 后 `logger.info(...)` 即可，不要每个模块再包一套 Logger。

## 核心设计

### 1. 统一格式

所有日志按固定格式输出：

```
%(asctime)s.%(msecs)03d  %(levelname)s [TID: %(tid)s] [%(threadName)s_%(thread)d] %(message)s
```

示例：

```
2026-09-18 14:32:10.123  INFO [TID: request.abc-123] [MainThread_12345] Creating agent...
2026-09-18 14:32:10.456  ERROR [TID: task.xyz-789] [ThreadPoolExecutor-0_67890] Task failed
```

### 2. 强制追踪 ID（trace_id）

**每条日志必须有 trace_id**，保证日志可追溯。trace_id 格式：`{prefix}.{uuid}`

| 场景 | trace_id 格式 | 谁设置 |
|------|--------------|--------|
| HTTP 请求 | `request.{uuid}` | `RequestTraceMiddleware` |
| 后台任务 | `task.{uuid}` | 任务入口调 `set_trace_id()` |
| 进程启动 | `boot.{uuid}` | `main.py` 启动时调 `set_trace_id()` |
| 测试 | `test.{uuid}` | 测试 fixture 调 `set_trace_id()` |
| 未设置场景 | `anonymous.{uuid}` | `TraceIdFilter` 自动生成 |

**fallback 机制：** 如果业务代码忘记设置 trace_id，`TraceIdFilter` 会自动生成 `anonymous.{uuid}` 并设置回 context，保证同一调用栈的后续日志能复用这个 ID。

### 3. contextvars 隔离

`trace_id` 用 `contextvars.ContextVar` 管理，不靠传参：

- **异步环境（uvicorn）**：每个请求/任务自动创建独立 context，互不干扰
- **同步环境（FastAPI 同步路由）**：线程池执行，按线程隔离
- **任何环境**：Middleware 在 `finally` 里清理，防止 context 污染

```
请求生命周期
    │
    ├─ RequestTraceMiddleware
    │   ├─ set_trace_id("request.abc")
    │   ├─ await call_next(request)
    │   │       └─ 所有业务代码的日志自动带上 trace_id
    │   └─ finally: clear_trace_id()
    │
    └─ contextvars 自动隔离，并发请求不会混乱
```

## 文件结构

```
core/logging/
├── __init__.py          # 暴露 setup_logging, set_trace_id, get_trace_id
├── logging.md           # 本文档
├── context.py           # _trace_id_var + set/get/clear
├── filters.py           # TraceIdFilter（自动生成 fallback ID）
└── setup.py             # setup_logging() + ColoredFormatter 实现
```

## setup.py

```python
class ColoredFormatter(logging.Formatter):
    """只对 levelname 渲染颜色的 Formatter。"""
    
    COLORS = {
        'DEBUG': '\033[36m',    # 青色
        'INFO': '\033[32m',     # 绿色
        'WARNING': '\033[33m',  # 黄色
        'ERROR': '\033[31m',    # 红色
        'CRITICAL': '\033[35m', # 紫色
    }
    RESET = '\033[0m'
    
    def format(self, record: logging.LogRecord) -> str:
        # 保存原始 levelname
        original_levelname = record.levelname
        
        # 临时给 levelname 加颜色
        if record.levelname in self.COLORS:
            record.levelname = (
                f"{self.COLORS[record.levelname]}"
                f"{original_levelname}"
                f"{self.RESET}"
            )
        
        # 调用父类格式化
        result = super().format(record)
        
        # 恢复原始 levelname（防止影响其他 Handler）
        record.levelname = original_levelname
        
        return result

def setup_logging() -> None:
    """进程启动时调一次。配置统一格式、级别、Filter。
    
    重复调用应幂等（清理旧 Handler 再配置）。
    """
```

职责：

- 配置 `Formatter`（根据 `settings.LOG_COLOR` 选择 `ColoredFormatter` 或普通 `Formatter`）
- 配置 `Handler`（StreamHandler → stdout）
- 添加 `TraceIdFilter`
- 设置级别：`dev=DEBUG`，其它 `INFO`

## context.py

```python
_trace_id_var: ContextVar[str | None] = ContextVar('trace_id', default=None)

def set_trace_id(tid: str) -> None:
    """设置当前上下文的 trace_id。"""

def get_trace_id() -> str | None:
    """获取当前上下文的 trace_id。"""

def clear_trace_id() -> None:
    """清理 trace_id，防止 context 污染。
    
    建议在 Middleware finally 里调用。
    """
```

## filters.py

```python
class TraceIdFilter(logging.Filter):
    """确保每条日志都有 trace_id。
    
    如果当前 context 没有 trace_id，自动生成 anonymous.{uuid}
    并设置回 context，保证同一调用栈后续日志能复用。
    """
    
    def filter(self, record: logging.LogRecord) -> bool:
        tid = get_trace_id()
        
        if tid is None:
            tid = f"anonymous.{new_id()}"
            set_trace_id(tid)  # ← 设置回 context，后续日志复用
            
            # anonymous.* 本身就是标记，不需要额外警告
            # 可通过 grep "anonymous\." 找到所有未设置 trace_id 的地方
        
        record.tid = tid
        return True
```

## 谁在什么时候调

| 组件 | 时机 | 作用 |
|------|------|------|
| `main.py` | 进程启动最早 | `setup_logging()` + `set_trace_id('boot.xxx')` |
| `RequestTraceMiddleware` | 每个 HTTP 请求入口 | `set_trace_id('request.xxx')` + `finally: clear_trace_id()` |
| 后台任务入口 | 任务开始 | `set_trace_id('task.xxx')` |
| 测试 fixture | 每个测试开始 | `set_trace_id('test.xxx')` |
| 业务代码 | 任何时候 | 只 `import logging` + `logger.info(...)`，自动带 trace_id |

## 级别控制

只在 `setup_logging()` 配一次，业务代码不碰级别：

```python
# 环境区分
root.setLevel(logging.DEBUG if settings.ENV == 'dev' else logging.INFO)
```

## 颜色输出

开发环境默认对 `levelname` 渲染颜色，便于快速识别日志级别：

| 级别 | 颜色 |
|------|------|
| DEBUG | 青色 |
| INFO | 绿色 |
| WARNING | 黄色 |
| ERROR | 红色 |
| CRITICAL | 紫色 |

**配置：**

- `LOG_COLOR=true`：开启颜色（dev 默认）
- `LOG_COLOR=false`：关闭颜色（prod 默认）

**实现：** 自定义 `ColoredFormatter`，只对 `%(levelname)s` 部分包裹 ANSI 转义码，其它字段保持原样。

**注意：** 生产环境建议关闭颜色，避免日志收集系统（ELK、Loki）看到 ANSI 转义码。

## 对外接口

```python
# core/logging/__init__.py
from .setup import setup_logging
from .context import set_trace_id, get_trace_id, clear_trace_id

__all__ = ['setup_logging', 'set_trace_id', 'get_trace_id', 'clear_trace_id']
```

**业务代码用法：**

```python
# 正常打日志（99% 的情况）
import logging
logger = logging.getLogger(__name__)
logger.info('agent created')  # ← 自动带 trace_id

# 需要手动设置 trace_id 的场景（测试、CLI、后台任务）
from boagent.core.logging import set_trace_id
set_trace_id(f"task.{new_id()}")
```

## 并发安全性

`contextvars.ContextVar` 保证：

- **异步环境**：每个请求/任务自动隔离，互不干扰
- **同步环境**：FastAPI 用线程池执行同步路由，按线程隔离
- **任何环境**：Middleware 在 `finally` 清理，防止同一线程顺序处理请求时的 context 污染

**测试验证：** 可以写两个并发请求，验证日志里的 trace_id 不会混乱。

## 使用示例

### 后台任务手动设置 trace_id

当使用 `asyncio.create_task()` 或 `BackgroundTasks` 创建后台任务时，新任务的 context 是独立的，需要手动设置 trace_id：

```python
import asyncio
import logging
from boagent.core.logging import set_trace_id
from boagent.core.logging.context import new_id

logger = logging.getLogger(__name__)

async def background_job():
    """后台任务入口"""
    # 任务开始时设置 trace_id
    set_trace_id(f'task.{new_id()}')
    
    logger.info('Background job started')
    # ... 任务逻辑
    logger.info('Background job completed')

# 在路由中创建后台任务
@app.post('/trigger')
async def trigger_job():
    asyncio.create_task(background_job())
    return {'status': 'triggered'}
```

### 测试中手动设置 trace_id

在测试中使用 fixture 统一设置 trace_id：

```python
import pytest
import logging
from boagent.core.logging import setup_logging, set_trace_id, clear_trace_id
from boagent.core.logging.context import new_id

logger = logging.getLogger(__name__)

@pytest.fixture(autouse=True)
def setup_test_logging():
    """每个测试自动设置 trace_id"""
    setup_logging()
    set_trace_id(f'test.{new_id()}')
    yield
    clear_trace_id()

def test_create_agent():
    """测试创建 Agent"""
    logger.info('Testing agent creation')
    # ... 测试逻辑
    logger.info('Test completed')
    # 所有日志自动带上 test.{uuid}
```

### CLI 工具设置 trace_id

命令行工具在入口设置 trace_id：

```python
import logging
from boagent.core.logging import setup_logging, set_trace_id
from boagent.core.logging.context import new_id

logger = logging.getLogger(__name__)

def main():
    """CLI 入口"""
    setup_logging()
    set_trace_id(f'cli.{new_id()}')
    
    logger.info('CLI command started')
    # ... 命令逻辑
    logger.info('CLI command completed')

if __name__ == '__main__':
    main()
```

### 业务代码正常使用

99% 的业务代码只需要标准 logging，无需关心 trace_id：

```python
import logging

logger = logging.getLogger(__name__)

def create_agent(name: str):
    """业务函数"""
    logger.info(f'Creating agent: {name}')
    # ... 业务逻辑
    logger.debug('Agent configuration validated')
    logger.info('Agent created successfully')
    # 所有日志自动包含当前 context 的 trace_id
```

### 验证并发隔离

测试并发请求的 trace_id 互不干扰：

```python
import asyncio
import logging
from boagent.core.logging import setup_logging, set_trace_id, get_trace_id
from boagent.core.logging.context import new_id

setup_logging()
logger = logging.getLogger(__name__)

async def simulate_request(request_id: int):
    trace_id = f'request.{new_id()}'
    set_trace_id(trace_id)
    
    logger.info(f'Request {request_id} started')
    await asyncio.sleep(0.01)  # 模拟异步操作
    
    # 验证 trace_id 没有被其他请求污染
    assert get_trace_id() == trace_id
    logger.info(f'Request {request_id} completed')

async def main():
    await asyncio.gather(*[simulate_request(i) for i in range(10)])

asyncio.run(main())
```
