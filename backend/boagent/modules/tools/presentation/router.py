"""工具目录 HTTP 路由。"""

from fastapi import APIRouter
from fastapi import Depends
from fastapi import Query
from fastapi import Request

from boagent.core.http.responses import ok
from boagent.modules.tools.application.service import ToolService
from boagent.modules.tools.presentation.deps import admin_only
from boagent.modules.tools.presentation.deps import get_tool_service
from boagent.modules.tools.presentation.schemas import ToolCreateRequest
from boagent.modules.tools.presentation.schemas import ToolTestRequest
from boagent.modules.tools.presentation.schemas import ToolUpdateRequest
from boagent.modules.tools.presentation.schemas import tool_to_catalog_item
from boagent.modules.tools.presentation.schemas import tool_to_response
from boagent.modules.users.presentation.deps import get_current_user

router = APIRouter(prefix='/api/v1/tools', tags=['tools'])


@router.get('/')
async def list_tools(
    request: Request,
    keyword: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
    service: ToolService = Depends(get_tool_service),
    _user=Depends(get_current_user),
):
    """查询 Agent 工具绑定候选目录。"""
    tools, total = await service.alist(
        keyword=keyword,
        page=page,
        page_size=page_size,
    )
    return ok(
        request,
        {
            'items': [tool_to_catalog_item(tool).model_dump() for tool in tools],
            'total': total,
        },
    )


@router.get('/admin', dependencies=[admin_only])
async def list_admin_tools(
    request: Request,
    service: ToolService = Depends(get_tool_service),
):
    """查询管理员可管理的全部未删除工具。"""
    tools, _ = await service.alist(admin=True)
    return ok(request, {'items': [tool_to_response(tool).model_dump() for tool in tools]})


@router.post('/admin', dependencies=[admin_only])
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


@router.get('/admin/{tool_id}', dependencies=[admin_only])
async def get_admin_tool(
    request: Request,
    tool_id: str,
    service: ToolService = Depends(get_tool_service),
):
    """查询管理员工具详情。"""
    tool = await service.aget(tool_id)
    return ok(request, tool_to_response(tool).model_dump())


@router.get('/{tool_id}')
async def get_tool(
    request: Request,
    tool_id: str,
    service: ToolService = Depends(get_tool_service),
    _user=Depends(get_current_user),
):
    """查询普通用户可见的单个工具。"""
    tool = await service.aget(tool_id, admin=False)
    return ok(request, tool_to_response(tool).model_dump())


@router.patch('/admin/{tool_id}', dependencies=[admin_only])
async def update_http_tool(
    request: Request,
    tool_id: str,
    data: ToolUpdateRequest,
    service: ToolService = Depends(get_tool_service),
):
    """更新自定义 HTTP 工具。"""
    tool = await service.aupdate_http(
        tool_id,
        name=data.name,
        description=data.description,
        config=data.config,
    )
    return ok(request, tool_to_response(tool).model_dump())


@router.post('/admin/{tool_id}/test', dependencies=[admin_only])
async def test_tool(
    request: Request,
    tool_id: str,
    data: ToolTestRequest,
    service: ToolService = Depends(get_tool_service),
):
    """执行一次已保存工具测试。"""
    result = await service.atest(tool_id, data.arguments)
    return ok(request, result.model_dump())


@router.post('/admin/{tool_id}/enable', dependencies=[admin_only])
async def enable_tool(
    request: Request,
    tool_id: str,
    service: ToolService = Depends(get_tool_service),
):
    """启用工具。"""
    tool = await service.aset_enabled(tool_id, True)
    return ok(request, tool_to_response(tool).model_dump())


@router.post('/admin/{tool_id}/disable', dependencies=[admin_only])
async def disable_tool(
    request: Request,
    tool_id: str,
    service: ToolService = Depends(get_tool_service),
):
    """禁用工具。"""
    tool = await service.aset_enabled(tool_id, False)
    return ok(request, tool_to_response(tool).model_dump())
