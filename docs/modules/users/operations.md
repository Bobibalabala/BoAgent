# 用户运维命令

普通用户注册由公开 API 提供；初始管理员通过本机运维命令创建，不开放任何 HTTP 角色赋权接口。

从仓库根目录运行：

```bash
backend/.venv/bin/python backend/scripts/create_user.py
```

该命令交互式询问用户名和密码，并要求再次输入密码确认。密码输入不回显，也不能通过命令行参数传递。省略 `--admin` 时创建 `role='user'`、`status=1` 的普通账号。

创建管理员：

```bash
backend/.venv/bin/python backend/scripts/create_user.py --admin
```

可通过参数预填非敏感信息：

```bash
backend/.venv/bin/python backend/scripts/create_user.py \
  --username alice \
  --email alice@example.com \
  --nickname Alice
```

该命令使用 `backend/.env` 中配置的数据库，运行前须确保目标数据库已创建、已执行 `alembic upgrade head` 且 `boagent_users` 表存在。使用 `--admin` 的权限等同于授予管理员角色，只应由有权管理该数据库的运维人员执行。密码最大长度为 72 UTF-8 字节，与 bcrypt 限制一致。

用户名或邮箱重复时命令会报错退出，不会提升已有账号权限。
