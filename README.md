# BoAgent

BoAgent 是一个用于创建、配置、调试和运行定制化 AI Agent 的开源平台。

它把模型、工具、MCP 服务和 Skills 组合成可发布的 Agent，并提供管理界面、调试会话、流式对话、附件处理和图片生成能力。项目采用前后端分离与模块化单体架构，适合继续扩展为团队内部的 Agent 管理与运行平台。

> 当前项目仍在持续开发中，部分能力和 API 可能发生变化。

## 功能概览

- 用户注册、登录、JWT 鉴权和管理员权限
- 模型目录管理、模型能力探测、启用/禁用和复制
- Agent 创建、编辑、调试、启用/禁用和归档
- Agent 发布版本、版本历史和回滚
- 基于 SSE 的 Agent turn 流式执行
- 已发布 Agent 的会话与聊天工作区
- 模型、工具、MCP 和 Skills 管理与运行时装配
- MCP 工具发现、工具白名单和运行时安全策略
- 文本、视觉模型以及图片生成能力
- 会话附件和生成图片下载
- Redis 缓存、S3/MinIO 对象存储、Chroma/Milvus 向量存储适配
- 统一 API 响应格式、请求追踪 ID 和结构化日志

## 项目结构

```text
BoAgent/
├── backend/                 # FastAPI 后端、数据库迁移和后端测试
│   ├── boagent/
│   │   ├── core/             # 配置、HTTP、安全、日志、基础设施和 Agent Runtime
│   │   └── modules/           # users、models、agents、execution、sessions 等业务模块
│   ├── alembic/              # Alembic 数据库迁移
│   └── tests/                # pytest 测试
├── frontend/
│   └── apps/web/             # React 管理与对话 Web 应用
├── deploy/                   # Docker Compose、Dockerfile 和 Nginx 配置
├── docs/                     # 架构、技术选型、开发和模块文档
├── scripts/                  # 本地开发和检查脚本
└── openspec/                 # 功能变更提案和设计记录
```

## 技术栈

| 层 | 技术 |
| --- | --- |
| 后端 | Python 3.12、FastAPI、Uvicorn |
| 数据库 | MySQL 8、SQLAlchemy 2、Alembic |
| 缓存 | Redis |
| 对象存储 | S3 兼容存储、MinIO |
| 向量存储 | Chroma（开发）、Milvus（生产） |
| Agent Runtime | LangChain、LangGraph/DeepAgents 适配器、MCP SDK |
| 前端 | React 18、TypeScript、Vite |
| UI | Tailwind CSS、shadcn/ui、Radix UI |
| 包管理 | 后端 uv、前端 pnpm 9 |

## 环境要求

本地开发需要：

- Python 3.12
- uv
- Node.js 18 或更高版本
- pnpm 9
- MySQL 8
- Redis

根据启用的功能，还可能需要：

- MinIO 或其他 S3 兼容对象存储
- Milvus（生产环境或向量检索功能）
- Elasticsearch、NebulaGraph 等对应基础设施
- 可访问的模型服务和模型 API Key

## 本地开发

### 1. 安装前端依赖

在项目根目录执行：

```bash
pnpm install
```

### 2. 配置后端环境

复制示例配置，并填写本地服务连接信息：

```bash
cp backend/.env.example backend/.env
```

至少需要配置以下变量：

```env
DATABASE_URL=mysql+aiomysql://user:password@127.0.0.1:3306/boagent
REDIS_URL=redis://127.0.0.1:6379/0
JWT_SECRET=replace-with-a-long-random-secret
CRYPTO_KEY=replace-with-a-valid-fernet-key
```

开发环境默认使用本地 Chroma 和 MinIO。真实密钥、API Key 和生产连接串只放在未被 Git 跟踪的 `.env` 文件或部署平台的 Secret 中，不要提交到仓库。

### 3. 安装后端依赖

```bash
cd backend
uv sync
cd ..
```

如果使用仓库已有虚拟环境，也可以直接使用 `backend/.venv/bin/python` 和 `backend/.venv/bin/uvicorn`。

### 4. 初始化数据库

确保 MySQL 数据库已经创建，然后执行迁移：

```bash
cd backend
.venv/bin/alembic upgrade head
cd ..
```

创建第一个用户：

```bash
backend/.venv/bin/python backend/scripts/create_user.py
```

创建管理员用户：

```bash
backend/.venv/bin/python backend/scripts/create_user.py --admin
```

脚本会交互式读取密码，不要把密码直接写在命令行参数中。

### 5. 启动服务

推荐使用项目脚本同时启动前后端：

```bash
./scripts/boagent.sh start --foreground
```

也可以分别启动：

```bash
# 后端
cd backend
.venv/bin/uvicorn boagent.main:app --host 0.0.0.0 --port 8888

# 前端，另开一个终端
cd frontend/apps/web
pnpm dev
```

默认访问地址：

- Web：<http://localhost:7777>
- API：<http://localhost:8888/api/v1>
- 健康检查：<http://localhost:8888/health>

前端默认通过 `VITE_API_BASE_URL` 访问 API。手动启动后端时，如果使用默认的开发脚本端口，请保持前端环境变量与后端端口一致：

```env
VITE_API_BASE_URL=http://localhost:8888/api/v1
```

查看、停止和重启本地服务：

```bash
./scripts/boagent.sh status
./scripts/boagent.sh logs all
./scripts/boagent.sh restart
./scripts/boagent.sh stop
```

## Docker Compose 部署

`deploy/` 提供前后端生产容器方案。Compose 只管理 API 和 Web，不会自动创建 MySQL、Redis、S3/MinIO、Milvus 或 Elasticsearch。

### 1. 准备外部服务

准备并确认 API 容器可以访问：

- MySQL
- Redis
- S3/MinIO
- Milvus

生产环境必须使用 Milvus：

```env
VECTOR_STORE_TYPE=milvus
```

### 2. 配置部署环境

```bash
cp deploy/.env.compose.example deploy/.env.compose
```

替换其中所有 `change-me`、`replace-me` 和示例域名。特别注意：容器中的 `localhost` 指向 API 容器自身，不代表宿主机或外部服务。

### 3. 构建、迁移并启动

```bash
./deploy/deploy.sh up
./deploy/deploy.sh migrate
```

数据库迁移不会在 API 启动时自动执行，发布时需要显式运行 `migrate`。

默认访问：

- Web：<http://localhost:7777>
- 健康检查：<http://localhost:7777/health>
- API：通过同源路径 `/api/v1` 访问，由 Nginx 转发到 API 容器

常用运维命令：

```bash
./deploy/deploy.sh ps
./deploy/deploy.sh logs api
./deploy/deploy.sh logs web
./deploy/deploy.sh restart
./deploy/deploy.sh down
```

完整部署说明见 [`deploy/README.md`](deploy/README.md)。

## 配置说明

后端配置从 `backend/.env` 读取，生产 Compose 配置从 `deploy/.env.compose` 读取。常用配置包括：

| 变量 | 作用 |
| --- | --- |
| `APP_ENV` | 环境名称；`prod` 只输出 `INFO` 及以上日志 |
| `DATABASE_URL` | MySQL 连接串 |
| `REDIS_URL` | Redis 连接串 |
| `JWT_SECRET` | JWT 签名密钥 |
| `CRYPTO_KEY` | 敏感字段加密密钥 |
| `S3_ENDPOINT` | S3/MinIO 服务地址 |
| `S3_ACCESS_KEY` / `S3_SECRET_KEY` | 对象存储凭据 |
| `VECTOR_STORE_TYPE` | `chroma` 或 `milvus` |
| `VITE_API_BASE_URL` | 前端 API 基础地址 |

不要在公开仓库提交以下文件或内容：

- `backend/.env`
- `deploy/.env.compose`
- 真实模型 API Key、JWT 密钥和加密密钥
- 生产数据库、Redis、S3/MinIO、Milvus 连接信息
- 私钥、证书和运行时数据

仓库已经通过 `.gitignore` 忽略本地环境文件、虚拟环境、数据库文件和运行时目录，但上传 GitHub 前仍建议检查 `git ls-files` 和 Git 历史。

## 测试与检查

后端非集成测试：

```bash
backend/.venv/bin/python -m pytest backend/tests/ -m 'not integration' -v --tb=short
```

后端导入检查：

```bash
backend/.venv/bin/python scripts/check_imports.py
```

前端类型检查和构建：

```bash
cd frontend/apps/web
pnpm exec tsc --noEmit
pnpm build
```

前端测试命令以该应用的 `package.json` 为准。

## 日志

应用日志在后端启动时统一配置：

- `APP_ENV=dev`：输出 `DEBUG` 及以上日志
- `APP_ENV=prod`：输出 `INFO` 及以上日志
- `/health` 不会为每次探活请求额外输出应用层 `INFO` 日志

Nginx 访问日志和容器健康检查日志属于 Web 容器层日志，不受后端 `APP_ENV` 控制。

## API 与架构

- API 前缀：`/api/v1`
- 统一响应格式：`{ code, message, request_id, data, timestamp }`
- 认证方式：JWT Bearer Token
- 后端架构：模块化单体，业务代码位于 `backend/boagent/modules/`
- Agent Runtime 构造与技术适配位于 `backend/boagent/core/aicore/`

详细资料：

- [架构说明](docs/architecture.md)
- [技术选型](docs/stack.md)
- [业务概览](docs/business.md)
- [前端开发环境](docs/frontend-setup.md)
- [部署说明](deploy/README.md)
- [模块 API 和表结构](docs/modules/)

## 项目状态

BoAgent 仍处于积极开发阶段。当前适合用于本地开发、功能验证和内部部署；生产环境上线前请自行完成密钥管理、服务隔离、网络访问控制、备份、监控和安全审计。

## 许可证

当前仓库尚未声明开源许可证。公开发布前，请根据你的使用和分发计划补充 `LICENSE` 文件，并在此处更新许可证说明。
