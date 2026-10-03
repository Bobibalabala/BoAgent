"""模型目录 HTTP 路由。"""

from fastapi import APIRouter
from fastapi import Depends
from fastapi import Request

from boagent.core.http.responses import ok
from boagent.modules.models.application.service import ModelService
from boagent.modules.models.presentation.deps import admin_only
from boagent.modules.models.presentation.deps import get_model_service
from boagent.modules.models.presentation.schemas import ConfirmCapabilitiesRequest
from boagent.modules.models.presentation.schemas import ModelCreateRequest
from boagent.modules.models.presentation.schemas import ModelDuplicateRequest
from boagent.modules.models.presentation.schemas import ModelUpdateRequest
from boagent.modules.models.presentation.schemas import model_to_admin
from boagent.modules.models.presentation.schemas import model_to_public
from boagent.modules.users.presentation.deps import get_current_user

router = APIRouter(prefix='/api/v1/models', tags=['models'])


@router.get('/')
async def list_models(
    request: Request,
    keyword: str | None = None,
    provider: str | None = None,
    tag: str | None = None,
    vision: bool = False,
    service: ModelService = Depends(get_model_service),
    _user=Depends(get_current_user),
):
    models = await service.alist_public(
        keyword=keyword,
        provider=provider,
        tag=tag,
        vision=vision,
    )
    return ok(request, {'items': [model_to_public(model).model_dump() for model in models]})


@router.get('/admin', dependencies=[admin_only])
async def list_admin_models(
    request: Request,
    keyword: str | None = None,
    provider: str | None = None,
    probe_status: str | None = None,
    enabled: bool | None = None,
    service: ModelService = Depends(get_model_service),
):
    models = await service.alist_admin(
        keyword=keyword,
        provider=provider,
        probe_status=probe_status,
        enabled=enabled,
    )
    return ok(request, {'items': [model_to_admin(model).model_dump() for model in models]})


@router.post('/admin', dependencies=[admin_only])
async def create_model(
    request: Request,
    data: ModelCreateRequest,
    service: ModelService = Depends(get_model_service),
):
    model = await service.acreate(**data.model_dump())
    return ok(request, model_to_admin(model).model_dump())


@router.post('/admin/{model_id}/duplicate', dependencies=[admin_only])
async def duplicate_model(
    request: Request,
    model_id: str,
    data: ModelDuplicateRequest,
    service: ModelService = Depends(get_model_service),
):
    model = await service.aduplicate(model_id, **data.model_dump(exclude_unset=True))
    return ok(request, model_to_admin(model).model_dump())


@router.patch('/admin/{model_id}', dependencies=[admin_only])
async def update_model(
    request: Request,
    model_id: str,
    data: ModelUpdateRequest,
    service: ModelService = Depends(get_model_service),
):
    model = await service.aupdate(model_id, **data.model_dump(exclude_unset=True))
    return ok(request, model_to_admin(model).model_dump())


@router.post('/admin/{model_id}/probe', dependencies=[admin_only])
async def probe_model(
    request: Request,
    model_id: str,
    service: ModelService = Depends(get_model_service),
):
    model = await service.aprobe(model_id)
    return ok(request, model_to_admin(model).model_dump())


@router.post('/admin/{model_id}/confirm', dependencies=[admin_only])
async def confirm_model(
    request: Request,
    model_id: str,
    data: ConfirmCapabilitiesRequest,
    user=Depends(get_current_user),
    service: ModelService = Depends(get_model_service),
):
    model = await service.aconfirm(
        model_id,
        [operation.model_dump() for operation in data.operations],
        user.user_id,
        data.confirmation_note,
    )
    return ok(request, model_to_admin(model).model_dump())


@router.post('/admin/{model_id}/enable', dependencies=[admin_only])
async def enable_model(
    request: Request,
    model_id: str,
    service: ModelService = Depends(get_model_service),
):
    model = await service.aset_enabled(model_id, True)
    return ok(request, model_to_admin(model).model_dump())


@router.post('/admin/{model_id}/disable', dependencies=[admin_only])
async def disable_model(
    request: Request,
    model_id: str,
    service: ModelService = Depends(get_model_service),
):
    model = await service.aset_enabled(model_id, False)
    return ok(request, model_to_admin(model).model_dump())


@router.delete('/admin/{model_id}', dependencies=[admin_only])
async def delete_model(
    request: Request,
    model_id: str,
    service: ModelService = Depends(get_model_service),
):
    model = await service.asoft_delete(model_id)
    return ok(request, model_to_admin(model).model_dump())
