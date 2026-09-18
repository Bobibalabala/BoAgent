# core/db

关系库连接和事务边界。只造引擎、Session、工作单元。**表、仓储、迁移不放这里。**

本目录。URL 只从 `settings.database_url` 取。运行连 MySQL，测试换 SQLite，见 [stack.md](../../../../docs/stack.md)。

## 边界

| 在这里 | 不在这里 |
|--------|----------|
| 引擎、Session 工厂 | 各模块 `orm.py` / `repo.py` |
| 请求级（或任务级）UoW | Alembic 版本（在 `backend/alembic/`） |
| 提交 / 回滚的唯一出口 | 业务「什么时候算成功」的语义 |

仓库只读写，不 `commit` / `rollback` / `close`。一次请求一个 Session，中间件收尾。

## session.py

进程启动时按 URL 建引擎和 `sessionmaker`。SQLite 与 MySQL 的差异（如 `check_same_thread`）只根据 URL 前缀分支，不要 `if settings.app_env == 'test'`。

```python
def create_engine_from_settings() -> Engine:
    ...


def session_factory() -> sessionmaker[Session]:
    ...
```

引擎进程内一份。不要在模块里 `create_engine` 第二次。连接池参数先用 SQLAlchemy 默认，真有压力再加 Settings 字段。

## unit_of_work.py

包住一个 Session：进入工作打开，成功 `commit`，失败 `rollback`，最后 `close`。仓储从 UoW 拿 Session。

```python
class UnitOfWork:
    session: Session

    def __enter__(self) -> UnitOfWork:
        ...

    def __exit__(self, *exc) -> None:
        ...
```

HTTP 请求由 `core/middleware/session.py` 创建 UoW，挂到 `request.state`，出口按有无异常提交或回滚。非 HTTP 入口（如以后的队列任务）没有这条中间件，各自 `with UnitOfWork()`。

模块 `presentation/deps.py` 装配仓储时传入 `uow.session`，不要让 repo 自己 import 引擎。

## 和请求怎么接

```
中间件 session     打开 UoW / Session
endpoint / service 调本模块 repo
repo               只用 uow.session，不 commit
中间件出口         无异常 commit，有异常 rollback
```

未捕获异常先回滚，再交给 `http/handlers` 包信封。不要在 handler 里补 `commit`。

一个请求里多个模块写库，共用这一份 UoW，要一起成功或一起失败。不要为「这个模块单独提交」再开 Session。

## 不放进去的

- 业务表映射：各模块 `orm.py`。
- 查询：各模块 `repo.py`。
- 迁移脚本：`alembic/`。
- Redis / MinIO：`core/clients/`。

测试覆盖 `database_url`（SQLite），不要在 `session.py` 写测试专用路径。
