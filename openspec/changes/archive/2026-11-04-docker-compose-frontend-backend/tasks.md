## 1. 部署资产与构建上下文

- [x] 1.1 创建 `deploy/backend.Dockerfile`，固定 Python 3.12、安装后端锁定依赖、设置 `/app` 工作目录，并以 Uvicorn 监听 `0.0.0.0:7778`。
- [x] 1.2 创建 `deploy/frontend.Dockerfile`，使用 pnpm workspace 和 `frontend/pnpm-lock.yaml` 构建 `@boagent/web`，再将产物复制到 Nginx 运行时镜像。
- [x] 1.3 创建根目录 `.dockerignore`，排除 `.env`、虚拟环境、`node_modules`、构建缓存、测试缓存和本地运行时数据，同时保留镜像构建所需的 manifests 与 lockfiles。
- [x] 1.4 创建 Nginx 配置，提供 SPA fallback，将 `/api/` 代理到 `api:7778`，并设置必要的代理头和静态资源缓存策略。

## 2. Compose 与外部服务配置

- [x] 2.1 创建仅包含 `api`、`web` 两个长期运行服务的 Compose 配置，配置内部网络、Web 对外端口、API `expose`、服务依赖和 API 健康检查。
- [x] 2.2 为 API 配置外部 MySQL、Redis、S3/MinIO 和 Milvus 环境变量注入，并确保生产默认 `VECTOR_STORE_TYPE=milvus`，不声明任何基础设施容器。
- [x] 2.3 配置 API 的 `.data`、workspace 和 debug workspace 可选命名卷，并明确不为 Chroma 配置生产向量卷。
- [x] 2.4 提供 `.env.compose.example`，包含外部服务地址、认证信息占位符、生产 CORS、JWT/加密密钥和 Milvus TLS/认证配置，且不包含真实 secret。
- [x] 2.6 为 `deploy/deploy.sh` 实现 `-h`/`--help`，输出详细的用法、命令、选项、环境文件、volume 保留规则和危险清理说明。

## 3. 发布流程与文档

- [x] 3.1 补充 Docker 部署文档，说明镜像构建、外部服务前置条件、环境变量、启动/停止、日志和运行时卷管理。
- [x] 3.2 补充使用 API 镜像执行 `alembic upgrade head` 的发布步骤，并明确 API 启动不会自动迁移及回滚边界。
- [x] 3.3 统一并记录容器访问地址、端口、健康检查和浏览器同源 `/api/v1` 访问方式，说明外部服务不能使用容器内 `localhost`。
- [x] 3.4 记录 `deploy/` 一键脚本的命令、容器重建行为、volume 保留规则和显式数据删除风险。

## 4. 验证与测试

- [x] 4.1 增加部署配置静态验证，检查 Compose 服务范围、Milvus 生产配置、外部服务变量和 Nginx 代理目标。
- [x] 4.2 构建前端和后端镜像并执行容器内配置/入口验证；至少验证 Nginx 配置语法和 API `/health` 可用性。
- [x] 4.3 运行项目规定的后端导入检查、非集成测试和前端构建/测试，修复本变更引入的问题。
- [x] 4.4 在可用的 Docker 环境中执行 Compose 配置渲染和两镜像启动验收；若外部基础设施不可用，记录跳过的集成项及原因。
