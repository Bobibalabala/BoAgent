# Alembic 迁移

脚本放 `versions/`。运行连 MySQL，测试可用 SQLite，见 [stack.md](../../docs/stack.md)。表结构仍写在 `docs/modules/<模块名>/tables.md`，和迁移同一份提交。

## 表命名

所有业务表名**必须**以 `boagent` 前缀开头，用下划线连接，例如 `boagent_users`、`boagent_agents`。Alembic 自带的 `alembic_version` 是工具表，不在其列。ORM 与迁移中的表名、约束名、索引名都要遵循同一条前缀规则（如 `pk_boagent_users`、`uq_boagent_users_username`）。

## 文件名

前缀是**生成当天**的年月日 `YYYYMMDD`，后面短横线加简短英文说明（slug）。同一天有多份迁移，**前缀仍是这一天**，靠说明区分，不要改成第二天、也不要加 `01` / `02`。

```
versions/
├── 20260918_add_users.py
├── 20260918_add_agents.py
└── 20260919_agent_status.py
```

- 用当天日期，不要用 Alembic 默认的 12 位 hash 当文件名前缀。
- slug 用蛇形、说做什么（`add_users`、`drop_agent_draft`），不要空或 `update`。
- 文件里面的 `revision` / `down_revision` 仍由 Alembic 生成，用来串链；和文件名不是一回事。

生成后若文件名不是这个样子，立刻改名，再检查链是否指向上一份。

`alembic.ini` 的 `file_template` 配成按日生成，避免每次手改：

```
file_template = %%(year)d%%(month).2d%%(day).2d_%%(slug)s
```

## 不要

- 不要手写一份「假日期」好让文件排在后面。
- 不要把多个无关变更塞进同一个迁移。
- 不要在迁移里读 Settings 以外的业务模块。
