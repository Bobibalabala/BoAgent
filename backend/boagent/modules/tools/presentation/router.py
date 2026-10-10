"""工具目录 HTTP 路由。"""

from fastapi import APIRouter
from fastapi import Depends
from fastapi import Request

from boagent.core.http.responses import ok
from boagent.modules.tools.application.service import ToolService
from boagent.modules.tools.presentation.deps import get_tool_service
from boagent.modules.tools.presentation.schemas import ToolCreateRequest
from boagent.modules.tools.presentation.schemas import ToolUpdateRequest
from boagent.modules.tools.presentation.schemas import tool_to_response
from boagent.modules.users.presentation.deps import get_current_user

router = APIRouter(prefix='/api/v1/tools', tags=['tools'])


@router.get('/')
async def list_tools(
    request: Request,
    service: ToolService = Depends(get_tool_service),
    _user=Depends(get_current_user),
):
    """查询工具目录。"""
    tools = await service.alist()
    return ok(request, {'items': [tool_to_response(tool).model_dump() for tool in tools]})


@router.get('/{tool_id}')
async def get_tool(
    request: Request,
    tool_id: str,
    service: ToolService = Depends(get_tool_service),
    _user=Depends(get_current_user),
):
    """查询单个工具。"""
    tool = await service.aget(tool_id)
    return ok(request, tool_to_response(tool).model_dump())


@router.post('/')
async def create_http_tool(
    request: Request,
    data: ToolCreateRequest,
    service: ToolService = Depends(get_tool_service),
    user=Depends(get_current_user),
):
    """创建自定义 HTTP 工具。"""
    tool = await service.acreate_http(
        name=data.name,
        description=data.description,
        config=data.config,
        actor_id=user.user_id,
    )
    return ok(request, tool_to_response(tool).model_dump())


@router.patch('/{tool_id}')
async def update_http_tool(
    request: Request,
    tool_id: str,
    data: ToolUpdateRequest,
    service: ToolService = Depends(get_tool_service),
    _user=Depends(get_current_user),
):
    """更新自定义 HTTP 工具。"""
    tool = await service.aupdate_http(
        tool_id,
        name=data.name,
        description=data.description,
        config=data.config,
    )
    return ok(request, tool_to_response(tool).model_dump())


@router.post('/{tool_id}/enable')
async def enable_tool(
    request: Request,
    tool_id: str,
    service: ToolService = Depends(get_tool_service),
    _user=Depends(get_current_user),
):
    """启用工具。"""
    tool = await service.aset_enabled(tool_id, True)
    return ok(request, tool_to_response(tool).model_dump())


@router.post('/{tool_id}/disable')
async def disable_tool(
    request: Request,
    tool_id: str,
    service: ToolService = Depends(get_tool_service),
    _user=Depends(get_current_user),
):
    """禁用工具。"""
    tool = await service.aset_enabled(tool_id, False)
    return ok(request, tool_to_response(tool).model_dump())
