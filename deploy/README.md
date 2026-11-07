# BoAgent Docker Compose 部署

本目录提供只部署前后端应用的生产容器方案。数据库、缓存、对象存储和向量数据库都由外部环境提供。

## 服务边界

Compose 只管理两个服务：

- `api`：FastAPI + Uvicorn，容器内监听 `7778`；
- `web`：Nginx + React 静态资源，对外默认监听宿主机 `7777`。

以下服务不会由 Compose 创建或管理：

- MySQL；
- Redis；
- S3/MinIO；
- Milvus；
- Elasticsearch、Celery、Flower。

生产环境必须使用外部 Milvus：

```env
VECTOR_STORE_TYPE=milvus
```

## 首次部署

1. 准备外部 MySQL、Redis、S3/MinIO 和 Milvus，并确认 API 容器可以访问它们。
2. 复制并填写环境文件：

   ```bash
   cp deploy/.env.compose.example deploy/.env.compose
   ```

   生产环境必须替换所有 `change-me`、`replace-me` 和示例域名。容器中的 `localhost` 指向 API 容器自身，不代表宿主机或外部服务。

3. 构建并启动应用：

   ```bash
   ./deploy/deploy.sh up
   ```

4. 使用同一 API 镜像执行数据库迁移：

   ```bash
   ./deploy/deploy.sh migrate
   ```

   数据库迁移是显式发布步骤，API 启动不会自动执行迁移。

5. 访问：

   - Web：`http://localhost:7777`；
   - 健康检查：`http://localhost:7777/health`；
   - API：浏览器通过同源路径 `/api/v1` 访问，Nginx 会代理到 `api:7778`。

## 脚本命令

运行 `./deploy/deploy.sh -h` 可查看完整帮助。常用命令：

```bash
./deploy/deploy.sh up             # 构建并启动
./deploy/deploy.sh up --no-build  # 不重新构建镜像，直接启动
./deploy/deploy.sh recreate       # 构建并强制重建容器
./deploy/deploy.sh restart        # 重启容器，不重建镜像
./deploy/deploy.sh logs           # 跟踪全部日志
./deploy/deploy.sh logs api       # 只跟踪 API 日志
./deploy/deploy.sh ps             # 查看容器状态
./deploy/deploy.sh down           # 停止并删除容器
```

普通 `down`、`restart` 和 `recreate` 会保留以下命名卷：

- `boagent_runtime`；
- `boagent_workspaces`；
- `boagent_workspaces_debug`。

这些卷用于 API 的本地运行时文件、技能物化文件和 workspace。正式业务数据仍由外部 MySQL、S3/MinIO 和 Milvus 保存。

## 删除本地运行时数据

只有明确需要清理本地运行时数据时才执行：

```bash
./deploy/deploy.sh destroy-data
```

脚本要求输入 `DELETE` 确认，并只删除当前 Compose 项目的命名卷；不会删除外部服务数据。该操作不可逆，请在执行前确认已经不需要本地运行时文件。

## 自定义环境文件

默认读取 `deploy/.env.compose`，也可以使用：

```bash
./deploy/deploy.sh --env /path/to/production.env up
```

环境文件通过 Compose 注入 API。`WEB_PORT` 用于设置宿主机 Web 端口，例如：

```env
WEB_PORT=8080
```

## 发布与回滚

建议发布顺序：

```bash
./deploy/deploy.sh up
./deploy/deploy.sh migrate
./deploy/deploy.sh recreate
```

若新镜像启动失败，查看：

```bash
./deploy/deploy.sh logs api
./deploy/deploy.sh logs web
```

回滚时切换到上一版本代码或镜像并重新执行 `recreate`。本方案不自动回滚数据库迁移，数据库回滚必须按现有 Alembic 流程单独评估和执行。
