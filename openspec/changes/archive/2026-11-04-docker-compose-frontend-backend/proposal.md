## Why

当前仓库只有本地开发启动方式，没有可复用的生产镜像和 Compose 部署入口。需要一种不接管基础设施生命周期的部署方式，让运维环境继续提供 MySQL、Redis、S3/MinIO 和 Milvus，同时通过 Docker 统一交付前端与后端；生产向量存储明确使用外部 Milvus，避免 API 容器依赖本地 Chroma 数据。

## What Changes

- 新增后端生产镜像，运行 FastAPI/Uvicorn，并支持通过环境变量连接外部基础设施。
- 新增前端多阶段生产镜像，构建 React/Vite 静态资源并由 Nginx 提供服务。
- 新增仅包含 `web` 和 `api` 两个应用服务的 Docker Compose 部署文件及内部网络配置。
- 配置 Nginx 将 `/api` 请求反向代理到后端，并支持 SPA 路由回退。
- 提供生产环境变量模板，要求使用外部 MySQL、Redis、S3/MinIO 和 Milvus，默认向量存储配置为 Milvus。
- 提供 API 运行时目录的可选持久化挂载，以及使用 API 镜像执行 Alembic 迁移的发布流程。
- 增加镜像构建、服务启动、健康检查和部署文档/验证覆盖。
- 在 `deploy/` 提供一键部署脚本，支持构建并启动、停止、删除并重新创建应用容器；默认删除容器时不删除命名数据卷。
- 不新增或管理 MySQL、Redis、S3/MinIO、Milvus、Celery、Flower 等基础设施容器。

## Capabilities

### New Capabilities

- `container-deployment`: 仅部署前后端应用容器，并通过环境变量接入外部基础设施。

### Modified Capabilities

- `dev-environment`: 增加生产容器化部署入口和外部服务配置说明，但不改变现有本地开发方式。

## Impact

- 新增 `deploy/` 下的 Dockerfile、Nginx 配置和 Compose 配置。
- 影响后端启动镜像的工作目录、端口、运行时目录和环境变量注入方式。
- 影响前端生产构建的静态资源服务和 `/api` 反向代理路径。
- 影响部署文档、`.dockerignore`、Compose 环境变量模板及相关验收测试。
- 不改变业务 API、数据库表结构、外部服务实现或应用运行时协议。
