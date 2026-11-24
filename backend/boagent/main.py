"""FastAPI 进程入口。"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi import Request
from fastapi.middleware.cors import CORSMiddleware

from boagent.builtin_tools.registry import initialize_builtin_registry
from boagent.core.common.ids import new_id
from boagent.core.config import settings
from boagent.core.infra.cache import RedisClient
from boagent.core.infra.database import DatabaseManager
from boagent.core.infra.database import UnitOfWork
from boagent.core.infra.storage import S3Client
from boagent.core.infra.vector import ChromaClient
from boagent.core.infra.vector import MilvusClient
from boagent.core.http.handlers import register_exception_handlers
from boagent.core.http.responses import Envelope
from boagent.core.http.responses import ok
from boagent.core.logging import set_trace_id
from boagent.core.logging import setup_logging
from boagent.core.middleware.request_trace import RequestTraceMiddleware
from boagent.core.middleware.session import SessionMiddleware
from boagent.modules.agents.application.service import AgentService
from boagent.modules.agents.domain.model_roles import normalize_model_roles
from boagent.modules.agents.infrastructure.published_repo import AgentPublishedRepository
from boagent.modules.agents.infrastructure.repo import AgentRepository
from boagent.modules.agents.infrastructure.spec_storage import AgentSpecStorage
from boagent.modules.agents.presentation.router import router as agents_router
from boagent.modules.attachments.presentation.router import router as attachments_router
from boagent.modules.execution.presentation.router import router as execution_router
from boagent.modules.mcp.presentation.router import router as mcp_router
from boagent.modules.models.infrastructure.repo import ModelRepository
from boagent.modules.models.presentation.router import router as models_router
from boagent.modules.sessions.presentation.router import router as sessions_router
from boagent.modules.shared import PublicSkillsCapability
from boagent.modules.skills.presentation.router import router as skills_router
from boagent.modules.tools.presentation.router import router as tools_router
from boagent.modules.tools.application.builtin_sync import BuiltinToolSynchronizer
from boagent.modules.tools.infrastructure.repo import ToolRepository
from boagent.modules.users.presentation.router import router as users_router

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理。

    启动时初始化数据库连接池和 Redis 连接，关闭时释放连接。
    """
    # Startup
    db = DatabaseManager.get_instance()
    await db.astartup()
    logger.info("✓ 数据库连接池已初始化（异步）")

    async with UnitOfWork() as uow:
        if uow.session is None:
            raise RuntimeError('tool synchronization requires a database session')
        initialize_builtin_registry()
        await BuiltinToolSynchronizer(uow.session).async_sync()
    logger.info("✓ 内置工具目录已同步")

    async with db.acreate_session() as session:
        agents = await AgentRepository(session).alist_runtime_agents()
        published_ids = [agent.published_version for agent in agents if agent.published_version]
        published_versions = {
            version.version_id: version
            for version in await AgentPublishedRepository(session).alist_by_ids(published_ids)
        }
        model_ids = {
            role['model_id']
            for agent in agents
            for role in normalize_model_roles(agent.model_config).values()
        }
        for version in published_versions.values():
            model_ids.update(
                role['model_id']
                for role in normalize_model_roles(version.snapshot.get('model_config') or {}).values()
            )
        models = await ModelRepository(session).alist_by_model_ids(sorted(model_ids))
        tools_by_agent: dict[str, list[dict[str, object]]] = {}
        mcp_snapshots_by_agent: dict[str, list[dict[str, object]]] = {}
        skill_snapshots_by_agent: dict[str, list[dict[str, object]]] = {}
        agent_service = AgentService(session)
        for agent in agents:
            selected_tools = await ToolRepository(session).alist_by_tool_ids(
                agent.tool_ids or [],
            )
            tools_by_id = {tool.tool_id: tool for tool in selected_tools}
            tools_by_agent[agent.agent_id] = [
                AgentService._tool_snapshot(tools_by_id[tool_id])
                for tool_id in agent.tool_ids or []
                if tool_id in tools_by_id
                and tools_by_id[tool_id].enabled
                and tools_by_id[tool_id].implementation_available
                and tools_by_id[tool_id].deleted_at is None
            ]
            mcp_bindings = await agent_service._snapshot_mcp_bindings(agent)
            if mcp_bindings:
                mcp_snapshots_by_agent[agent.agent_id] = mcp_bindings
            skill_snapshots_by_agent[agent.agent_id] = await PublicSkillsCapability.alist_metadata(
                session,
                list(agent.skill_ids or []),
            )
    storage = AgentSpecStorage()
    model_by_id = {model.model_id: model for model in models}
    snapshots_by_version = {
        version.version_id: version.snapshot
        for version in published_versions.values()
        if any(agent.published_version == version.version_id for agent in agents)
    }
    for version_snapshot in snapshots_by_version.values():
        for role in normalize_model_roles(version_snapshot.get('model_config') or {}).values():
            model_id = role['model_id']
            if model_id not in model_by_id:
                async with db.acreate_session() as session:
                    model = await ModelRepository(session).aget_by_model_id(model_id)
                if model is not None:
                    model_by_id[model_id] = model
    storage.save_all(
        agents,
        model_by_id,
        tools_by_agent,
        snapshots_by_version,
        mcp_snapshots_by_agent,
        skill_snapshots_by_agent,
    )
    logger.info('✓ Agent 运行时 spec 已同步')

    async with db.acreate_session() as session:
        skill_storage = S3Client(
            endpoint=settings.s3_endpoint,
            access_key=settings.s3_access_key,
            secret_key=settings.s3_secret_key,
            bucket=settings.s3_bucket,
            region=settings.s3_region,
            use_ssl=settings.s3_use_ssl,
            max_retries=settings.s3_max_retries,
            max_pool_connections=settings.s3_max_pool_connections,
            connect_timeout=settings.s3_connect_timeout,
            read_timeout=settings.s3_read_timeout,
        )
        await PublicSkillsCapability.asynchronize_all(
            session,
            skill_storage,
            settings.skill_storage_dir,
        )
    logger.info('✓ Skill 本地文件已同步')

    cache = RedisClient()
    await cache.startup()
    logger.info("✓ Redis 缓存已初始化")

    # 根据配置创建向量存储客户端（单例）
    if settings.vector_store_type == "milvus":
        vector = MilvusClient()
    elif settings.vector_store_type == "chroma":
        vector = ChromaClient()
    else:
        raise ValueError(f"Unsupported vector_store_type: {settings.vector_store_type}")

    await vector.astartup()
    logger.info("✓ 向量存储已初始化")

    yield

    # Shutdown
    AgentSpecStorage().delete_all()
    logger.info("✓ Agent 运行时 spec 已清理")
    await vector.ashutdown()
    logger.info("✓ 向量存储已关闭")
    await cache.shutdown()
    logger.info("✓ Redis 缓存已关闭")
    await db.ashutdown()
    logger.info("✓ 数据库连接池已关闭")


def create_app() -> FastAPI:
    """Assemble middleware, exception handlers, and routers."""
    app = FastAPI(title='BoAgent', lifespan=lifespan)

    # 请求级事务中间件放在请求追踪内层，保证错误响应与日志具有 request_id。
    app.add_middleware(SessionMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=['*'],
        allow_headers=['Authorization', 'Content-Type'],
    )
    app.add_middleware(RequestTraceMiddleware)

    register_exception_handlers(app)
    app.include_router(users_router)
    app.include_router(models_router)
    app.include_router(tools_router)
    app.include_router(mcp_router)
    app.include_router(agents_router)
    app.include_router(sessions_router)
    app.include_router(skills_router)
    app.include_router(execution_router)
    app.include_router(attachments_router)

    @app.get('/health')
    def health(request: Request) -> Envelope:
        """Liveness probe; also the reference success envelope."""
        logger.info('Health check endpoint called')
        return ok(
            request,
            {'status': 'ok'},
        )

    return app


# 配置日志系统（在创建应用之前）
setup_logging()
set_trace_id(f'boot.{new_id()}')
logger.info('Initializing BoAgent application')

app = create_app()
logger.info('BoAgent application ready')
