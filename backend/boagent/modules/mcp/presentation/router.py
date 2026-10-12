"""MCP 管理 HTTP 路由。"""

from fastapi import APIRouter
from fastapi import Depends
from fastapi import Query
from fastapi import Request

from boagent.core.http.responses import ok
from boagent.modules.mcp.application.service import MCPService
from boagent.modules.mcp.presentation.deps import admin_only
from boagent.modules.mcp.presentation.deps import get_mcp_service
from boagent.modules.mcp.presentation.schemas import MCPCreateRequest
from boagent.modules.mcp.presentation.schemas import MCPUpdateRequest
from boagent.modules.mcp.presentation.schemas import mcp_to_response
from boagent.modules.users.presentation.deps import get_current_user

router = APIRouter(prefix='/api/v1/mcps', tags=['mcps'])


@router.get('/')
async def list_mcps(
    request: Request,
    keyword: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
    service: MCPService = Depends(get_mcp_service),
    _user=Depends(get_current_user),
):
    """查询可用 MCP 配置。"""
    mcps, total = await service.alist(keyword=keyword, page=page, page_size=page_size)
    return ok(request, {'items': [mcp_to_response(item).model_dump() for item in mcps], 'total': total})


@router.post('/', dependencies=[admin_only])
async def create_mcp(
    request: Request,
    data: MCPCreateRequest,
    service: MCPService = Depends(get_mcp_service),
    user=Depends(get_current_user),
):
    """创建 MCP 配置。"""
    mcp = await service.acreate(data, actor_id=user.user_id)
    return ok(request, mcp_to_response(mcp).model_dump())


@router.get('/{mcp_id}')
async def get_mcp(
    request: Request,
    mcp_id: str,
    service: MCPService = Depends(get_mcp_service),
    _user=Depends(get_current_user),
):
    """查询 MCP 安全详情。"""
    mcp = await service.aget(mcp_id)
    return ok(request, mcp_to_response(mcp).model_dump())


@router.patch('/{mcp_id}', dependencies=[admin_only])
async def update_mcp(
    request: Request,
    mcp_id: str,
    data: MCPUpdateRequest,
    service: MCPService = Depends(get_mcp_service),
):
    """更新 MCP 配置。"""
    mcp = await service.aupdate(mcp_id, data)
    return ok(request, mcp_to_response(mcp).model_dump())


@router.delete('/{mcp_id}', dependencies=[admin_only])
async def delete_mcp(
    request: Request,
    mcp_id: str,
    service: MCPService = Depends(get_mcp_service),
):
    """软删除 MCP。"""
    mcp = await service.adelete(mcp_id)
    return ok(request, mcp_to_response(mcp).model_dump())


@router.post('/{mcp_id}/enable', dependencies=[admin_only])
async def enable_mcp(request: Request, mcp_id: str, service: MCPService = Depends(get_mcp_service)):
    """启用 MCP。"""
    return ok(request, mcp_to_response(await service.aset_enabled(mcp_id, True)).model_dump())


@router.post('/{mcp_id}/disable', dependencies=[admin_only])
async def disable_mcp(request: Request, mcp_id: str, service: MCPService = Depends(get_mcp_service)):
    """停用 MCP。"""
    return ok(request, mcp_to_response(await service.aset_enabled(mcp_id, False)).model_dump())


@router.post('/{mcp_id}/discover')
async def discover_mcp(
    request: Request,
    mcp_id: str,
    service: MCPService = Depends(get_mcp_service),
    _user=Depends(get_current_user),
):
    """实时发现 MCP 工具。"""
    return ok(request, (await service.adiscover(mcp_id)).model_dump())
