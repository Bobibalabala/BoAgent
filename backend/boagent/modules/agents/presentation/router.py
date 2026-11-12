"""Agent 编辑态管理路由。"""

from fastapi import APIRouter
from fastapi import Depends
from fastapi import Request

from boagent.core.http.responses import ok
from boagent.core.http.responses import page as page_response
from boagent.modules.agents.application.service import AgentService
from boagent.modules.agents.presentation.deps import get_agent_service
from boagent.modules.agents.presentation.schemas import AgentCreateRequest
from boagent.modules.agents.presentation.schemas import AgentPublishRequest
from boagent.modules.agents.presentation.schemas import AgentRollbackRequest
from boagent.modules.agents.presentation.schemas import AgentUpdateRequest
from boagent.modules.agents.presentation.schemas import agent_to_response
from boagent.modules.agents.presentation.schemas import dashboard_stats_to_response
from boagent.modules.agents.presentation.schemas import published_to_response
from boagent.modules.users.presentation.deps import get_current_user

router = APIRouter(prefix='/api/v1/agents', tags=['agents'])


@router.get('/')
async def list_agents(
    request: Request,
    keyword: str | None = None,
    page: int = 1,
    page_size: int = 20,
    user=Depends(get_current_user),
    service: AgentService = Depends(get_agent_service),
):
    agents, total = await service.alist(
        actor_id=user.user_id,
        is_admin=user.role == 'admin',
        keyword=keyword,
        page=page,
        page_size=page_size,
    )
    return page_response(
        request,
        [agent_to_response(agent).model_dump(by_alias=True) for agent in agents],
        total,
    )


@router.post('/')
async def create_agent(
    request: Request,
    data: AgentCreateRequest,
    user=Depends(get_current_user),
    service: AgentService = Depends(get_agent_service),
):
    agent = await service.acreate(
        actor_id=user.user_id,
        **data.model_dump(by_alias=True),
    )
    return ok(request, agent_to_response(agent).model_dump(by_alias=True))


@router.get('/stats')
async def get_dashboard_stats(
    request: Request,
    user=Depends(get_current_user),
    service: AgentService = Depends(get_agent_service),
):
    """总览页聚合统计，按当前用户权限范围计算。"""
    stats = await service.aget_dashboard_stats(
        actor_id=user.user_id,
        is_admin=user.role == 'admin',
    )
    return ok(request, dashboard_stats_to_response(stats).model_dump())


@router.get('/{agent_id}')
async def get_agent(
    request: Request,
    agent_id: str,
    user=Depends(get_current_user),
    service: AgentService = Depends(get_agent_service),
):
    agent = await service.aget(
        agent_id,
        actor_id=user.user_id,
        is_admin=user.role == 'admin',
    )
    return ok(request, agent_to_response(agent).model_dump(by_alias=True))


@router.patch('/{agent_id}')
async def update_agent(
    request: Request,
    agent_id: str,
    data: AgentUpdateRequest,
    user=Depends(get_current_user),
    service: AgentService = Depends(get_agent_service),
):
    agent = await service.aupdate(
        agent_id,
        actor_id=user.user_id,
        is_admin=user.role == 'admin',
        changes=data.model_dump(by_alias=True, exclude_unset=True),
    )
    return ok(request, agent_to_response(agent).model_dump(by_alias=True))


@router.post('/{agent_id}/mcps/{mcp_id}/discover')
async def discover_agent_mcp(
    request: Request,
    agent_id: str,
    mcp_id: str,
    user=Depends(get_current_user),
    service: AgentService = Depends(get_agent_service),
):
    """按 Agent 权限实时发现绑定 MCP 工具。"""
    discovery = await service.adiscover_mcp(
        agent_id,
        mcp_id,
        actor_id=user.user_id,
        is_admin=user.role == 'admin',
    )
    return ok(request, discovery.model_dump())


@router.post('/{agent_id}/publish')
async def publish_agent(
    request: Request,
    agent_id: str,
    data: AgentPublishRequest,
    user=Depends(get_current_user),
    service: AgentService = Depends(get_agent_service),
):
    """发布 Agent 当前草稿。"""
    version = await service.apublish(
        agent_id,
        actor_id=user.user_id,
        is_admin=user.role == 'admin',
        release_note=data.release_note,
    )
    return ok(request, published_to_response(version).model_dump())


@router.get('/{agent_id}/versions')
async def list_agent_versions(
    request: Request,
    agent_id: str,
    user=Depends(get_current_user),
    service: AgentService = Depends(get_agent_service),
):
    """查询 Agent 发布版本历史。"""
    versions = await service.alist_versions(
        agent_id,
        actor_id=user.user_id,
        is_admin=user.role == 'admin',
    )
    return ok(
        request,
        [published_to_response(version).model_dump() for version in versions],
    )


@router.get('/{agent_id}/versions/{version_id}')
async def get_agent_version(
    request: Request,
    agent_id: str,
    version_id: str,
    user=Depends(get_current_user),
    service: AgentService = Depends(get_agent_service),
):
    """查询 Agent 单个发布版本。"""
    version = await service.aget_version(
        agent_id,
        version_id,
        actor_id=user.user_id,
        is_admin=user.role == 'admin',
    )
    return ok(request, published_to_response(version).model_dump())


@router.post('/{agent_id}/rollback')
async def rollback_agent(
    request: Request,
    agent_id: str,
    data: AgentRollbackRequest,
    user=Depends(get_current_user),
    service: AgentService = Depends(get_agent_service),
):
    """将发布版本恢复到 Agent 草稿。"""
    agent = await service.arollback(
        agent_id,
        data.version_id,
        actor_id=user.user_id,
        is_admin=user.role == 'admin',
    )
    return ok(request, agent_to_response(agent).model_dump(by_alias=True))


@router.post('/{agent_id}/duplicate')
async def duplicate_agent(
    request: Request,
    agent_id: str,
    user=Depends(get_current_user),
    service: AgentService = Depends(get_agent_service),
):
    agent = await service.aduplicate(
        agent_id,
        actor_id=user.user_id,
        is_admin=user.role == 'admin',
    )
    return ok(request, agent_to_response(agent).model_dump(by_alias=True))


@router.post('/{agent_id}/archive')
async def archive_agent(
    request: Request,
    agent_id: str,
    user=Depends(get_current_user),
    service: AgentService = Depends(get_agent_service),
):
    agent = await service.aarchive(
        agent_id,
        actor_id=user.user_id,
        is_admin=user.role == 'admin',
    )
    return ok(request, agent_to_response(agent).model_dump(by_alias=True))


@router.post('/{agent_id}/enable')
async def enable_agent(
    request: Request,
    agent_id: str,
    user=Depends(get_current_user),
    service: AgentService = Depends(get_agent_service),
):
    agent = await service.aset_enabled(
        agent_id,
        True,
        actor_id=user.user_id,
        is_admin=user.role == 'admin',
    )
    return ok(request, agent_to_response(agent).model_dump(by_alias=True))


@router.post('/{agent_id}/disable')
async def disable_agent(
    request: Request,
    agent_id: str,
    user=Depends(get_current_user),
    service: AgentService = Depends(get_agent_service),
):
    agent = await service.aset_enabled(
        agent_id,
        False,
        actor_id=user.user_id,
        is_admin=user.role == 'admin',
    )
    return ok(request, agent_to_response(agent).model_dump(by_alias=True))


@router.delete('/{agent_id}')
async def delete_agent(
    request: Request,
    agent_id: str,
    user=Depends(get_current_user),
    service: AgentService = Depends(get_agent_service),
):
    agent = await service.asoft_delete(
        agent_id,
        actor_id=user.user_id,
        is_admin=user.role == 'admin',
    )
    return ok(request, agent_to_response(agent).model_dump(by_alias=True))
