# 技术选型

改选型走 `/opsx:propose`。

## 原则

- 一套进程里的模块化单体；不为此拆微服务。
- 优先用已拍板的组件，新增存储或框架必须先提案。
- 关系库用 MySQL；仅测试可用 SQLite。
- 不要为同一类问题再引入第二套队列、对象存储或向量库。

## 选型

| 层 | 选型 | 说明 |
|----|------|------|
| 语言 | Python 3.12 | 固定版本 |
| HTTP / WebSocket | FastAPI + Uvicorn | REST + 实时聊天 |
| ORM / 迁移 | SQLAlchemy 2、Alembic | 运行连 MySQL，测试可用 SQLite |
| 认证 | JWT（HS256）Bearer | |
| 缓存 | Redis | KV 存储、限流、分布式锁 |
| 任务队列 | Celery + Redis | broker db0，result db1 |
| 关系库 | MySQL 8 | 测试可用 SQLite |
| 对象存储 | MinIO（S3 兼容） | 图片、技能包等 |
| 向量库 | Milvus | 长期记忆；连接配置归记忆业务 |
| 对话执行 | LangGraph / LangChain 适配器 | 一轮 Agent 循环 |
| 测试 | pytest、fakeredis | 与功能同一提交 |
| 前端 | React 18、TypeScript、Vite | SPA |
| UI | shadcn/ui + Tailwind | 不用 Ant Design |
| 状态 | Zustand | |
| 请求 / 图标 | axios、lucide-react | |
| 主题 | `dark` class 亮/暗 | |
| 设计 | `ui-ux-pro-max` skill | 改界面先读 skill |

API 前缀 `/api/v1`。统一响应 `{ code, message, request_id, data, timestamp }`；`timestamp` 为 ISO 时间。领域时间用毫秒整数。ID 用 `boagent.core.common.ids.new_id` 生成：默认完整 UUID4，可加前缀、关掉中横杠，或用 `length` 指定含前缀的总长度（短码为 hex）。密钥加密存储，不进明文日志。

表单用受控组件 + shadcn Input / Select / Dialog。

## 本地端口

| 服务 | 端口 |
|------|------|
| 前端 | 7777 |
| API | 7778 |
| Flower | 5555 |
| MinIO API | 9002 |
| MinIO Console | 9001 |
| Milvus | 19530 |
