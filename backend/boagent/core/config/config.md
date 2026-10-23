# core/config

进程配置。环境的唯一入口；`core` 其它目录用配置造客户端，业务模块用客户端，不自己解析环境。

本目录：`settings.py`。

## settings.py

用 pydantic-settings 的 `BaseSettings`。类上声明字段和默认值，模块底部一个单例：

```python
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

    database_url: str
    redis_url: str
    jwt_secret: str
    jwt_expire_minutes: int = 60 * 24
    crypto_key: str

    s3_endpoint: str
    s3_access_key: str
    s3_secret_key: str
    s3_bucket: str

    ai_dir: str = '.data'
    cache_type: str = 'redis'


settings = Settings()
```

字段名对应环境变量大写形式：`database_url` ← `DATABASE_URL`。缺必填项则进程起不来。各处只 `from boagent.core.config.settings import settings`，不要 `os.getenv`。

## AI_DIR

`AI_DIR` maps to `settings.ai_dir` and defaults to `.data`. A relative value is resolved against the process current working directory. Agent runtime specs are stored under `AI_DIR/agents/{agent_id}/draft/spec.json`. Configure an absolute path in deployment environments when the working directory is not fixed.

`.env` 不是热更新配置，而是构造 `Settings()` 时多读的一份键值表。真正优先生效的是进程环境变量。

凑值顺序（高 → 低）：

1. 代码里显式传入：`Settings(database_url='...')`（测试常用）
2. 进程环境变量（Docker、CI、`export`）
3. `.env` 文件
4. 字段默认值

`env_file='.env'` 相对 **进程当前工作目录**，不是相对 `settings.py`。约定在 `backend/` 下启动，文件放：

```
backend/
├── .env              # 本机密钥，不进 git
└── .env.example      # 键名和假值，进 git
```

改 `.env` 必须重启。不要在请求里重新 `Settings()`。生产可以没有 `.env`，只注入环境变量。

## 谁读、读什么

| 调用方 | 用哪些字段 |
|--------|------------|
| `main.py` | `api_port`、`cors_origins` |
| `core/db/session.py` | `database_url` |
| `core/security/jwt.py` | `jwt_secret`、`jwt_expire_minutes` |
| `core/security/crypto.py` | `crypto_key` |
| `modules/agents/infrastructure/spec_storage.py` | `ai_dir` |
| `modules/execution/infrastructure/workspace.py` | `ai_dir`, `workspace_dir`, `workspace_debug_dir` |
| `core/clients/redis.py` | `redis_url` |
| `core/clients/s3.py` | `s3_*` |

业务模块一般不直接读 Settings。测试连 SQLite：测例里覆盖 `database_url`，不要在 `session.py` 写 `if test`。

`WORKSPACE_DIR` 和 `WORKSPACE_DEBUG_DIR` 是相对于 `AI_DIR` 的安全目录名，默认分别为 `workspaces` 和 `workspaces_debug`；修改环境变量后需要重启应用。

## 不放进去的

- Milvus 地址：归记忆业务。
- 模型 API Key：归模型和运行核。
- 业务默认值（分页大小、某 Agent 超时）：写在模块或产品约定里。
