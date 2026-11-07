## Context

当前项目是前后端并列的模块化单体：后端位于 `backend/`，使用 Python 3.12、FastAPI、Uvicorn 和 Alembic；前端位于 `frontend/`，使用 pnpm workspace、React、TypeScript 和 Vite。仓库已有本地 `.env` 配置，但没有生产镜像、Compose 文件或静态资源反向代理配置。

部署目标是只交付两个应用容器。MySQL、Redis、S3/MinIO 和 Milvus 由部署环境单独维护，API 通过容器环境变量连接这些外部服务；生产向量存储必须选择外部 Milvus，而不是 API 容器内的 Chroma。前端通过 Nginx 与 API 共享访问入口，避免把后端地址写入生产静态资源。

## Goals / Non-Goals

**Goals:**

- 为后端创建可复现的 Python 3.12 生产镜像，并以 `0.0.0.0:7778` 提供 FastAPI 服务。
- 为前端创建多阶段生产镜像，构建静态资源并由 Nginx 监听容器端口。
- 提供只包含 `api` 和 `web` 的 Compose 配置，支持 API 内部网络访问和 Web 对外暴露。
- 通过 Nginx 将 `/api/` 代理至 `api:7778`，并支持 React SPA 回退。
- 提供外部 MySQL、Redis、S3/MinIO、Milvus 的环境变量模板和部署说明。
- 明确迁移在发布阶段通过 API 镜像手动或由 CI 执行，不在 API 启动时自动迁移。
- 保留 API 运行时目录的可选 volume，避免容器重建导致需要保留的本地物化文件丢失。
- 提供位于 `deploy/` 的一键部署脚本，统一执行 Compose 构建、启动、停止和容器重建；脚本的重建操作不得默认删除命名数据卷。

**Non-Goals:**

- 不在 Compose 中创建或初始化 MySQL、Redis、S3/MinIO、Milvus、Elasticsearch、Celery 或 Flower。
- 不改动业务 API、数据库模型、Alembic 迁移内容或外部基础设施的生命周期管理。
- 不替换现有本地开发启动方式，不把开发 HMR 服务当作生产服务。
- 不在本变更中实现 HTTPS 证书签发、备份、监控平台或集群编排。

## Decisions

### 1. 镜像和 Compose 文件放在独立部署目录

新增 `deploy/` 保存后端 Dockerfile、前端 Dockerfile、Nginx 配置及 Compose 相关文件；根目录 `.dockerignore` 排除本地虚拟环境、依赖目录、测试缓存和敏感 `.env` 文件。这样部署资产与应用源码分离，同时保持 Compose 构建上下文可访问前后端 workspace。

### 2. 前端使用多阶段构建和 Nginx

Node 构建阶段使用仓库锁定的 pnpm 版本安装 workspace 依赖并执行 web build；运行阶段只复制 `dist/` 到 Nginx 镜像。Nginx 同时提供静态资源、SPA fallback 和 `/api/` 反向代理。相比直接运行 Vite preview，这种方式不携带开发依赖，运行时更小且路由行为明确。

### 3. 后端镜像使用 uv lock 或项目声明安装依赖

后端镜像固定 Python 3.12，工作目录设为 `/app`，复制 `backend/` 后安装项目依赖并运行 Uvicorn。容器启动命令只启动应用，不隐式执行 Alembic；发布流程显式使用同一镜像运行 `alembic upgrade head`，避免多副本启动时发生迁移竞争。

### 4. 基础设施全部通过环境变量注入

Compose 不声明基础设施容器，也不对其端口做服务发现。生产环境必须提供指向外部主机的 `DATABASE_URL`、`REDIS_URL`、S3 配置和 Milvus 配置，且设置 `VECTOR_STORE_TYPE=milvus`。容器内部的服务地址示例使用外部 DNS 或 IP，不能依赖 `localhost` 指向宿主机服务。

### 5. API 只在 Compose 网络中暴露

API 使用 `expose` 提供给 Web 容器访问，不默认发布宿主机端口；Web 发布宿主机端口并代理 API。这样浏览器始终访问同源 `/api/v1`，同时减少后端直接暴露面。API 仍保留 `/health` 作为容器健康检查目标。

### 6. 运行时目录通过命名卷承载

Compose 为 `.data`、`workspaces` 和 `workspaces_debug` 提供可选命名卷。外部 Milvus 负责向量数据，因而不为 Chroma 创建 volume，也不把本地 Chroma 配置作为生产默认值。是否挂载技能物化和 workspace 目录由部署者依据实例是否需要跨重启保留来决定。

### 7. 部署脚本只管理应用容器

在 `deploy/` 提供可执行脚本（例如 `deploy.sh`），从仓库根目录定位 Compose 文件和环境文件，封装 `up`、`down`、`restart`、`recreate`、`logs` 等常用操作。`recreate` 使用 `docker compose up -d --build --force-recreate` 或等价流程，不使用 `down -v`；只有显式的破坏性命令才允许删除命名卷，并要求脚本提示确认。脚本不执行外部基础设施的创建、删除或初始化。

脚本的 `-h`/`--help` 输出采用稳定、可复制的多行帮助文本，详细列出用法、子命令、选项、环境文件默认位置、普通操作保留命名卷的规则，以及 `destroy-data` 的不可逆影响；帮助命令不访问 Docker daemon、不修改容器或 volume，并以成功状态退出。

## Risks / Trade-offs
- [外部 Milvus 的认证、TLS 参数因供应商不同而不同] → 只约定现有 Settings 支持的 host、port、user、password、secure 配置，不在 Compose 内假设具体供应商。
- [API 只通过 Web 代理时独立调试不便] → 保留可选的 `ports` 覆盖示例，不在默认 Compose 中暴露 API。
- [容器启动不自动迁移可能被发布流程遗漏] → 将 `docker compose run --rm api alembic upgrade head` 固化到部署文档和发布验收步骤。
- [技能物化和 workspace 文件依赖本地卷] → 明确其生命周期和备份责任归部署者，正式业务数据仍以外部数据库、对象存储和 Milvus 为准。
- [Nginx 配置错误可能导致前端刷新 404 或 API 代理失败] → 添加配置语法检查、静态构建验证和容器级健康检查。

## Migration Plan

1. 准备外部 MySQL、Redis、S3/MinIO 和 Milvus，并验证凭据和网络策略。
2. 根据 `.env.compose.example` 创建生产环境变量文件，设置 `VECTOR_STORE_TYPE=milvus` 和外部服务地址。
3. 构建 `api`、`web` 镜像。
4. 使用 API 镜像执行 `alembic upgrade head`。
5. 启动两个 Compose 服务，检查 Web 页面、`/health` 和 `/api/v1` 请求。
6. 回滚时停止 Compose 服务并切换到上一版本镜像；不自动回滚数据库迁移，数据库回滚由现有迁移流程和运维审批单独处理。

## Open Questions

- 生产环境是否需要在 Compose 覆盖文件中为 API 临时发布调试端口，默认配置不提供该端口。
- 生产部署是否由平台统一注入 secrets；本变更只提供 `.env` 模板，不绑定具体 secrets 管理产品。
