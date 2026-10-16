"""Skill 管理 HTTP 路由。"""

from fastapi import APIRouter
from fastapi import Depends
from fastapi import File
from fastapi import Form
from fastapi import Query
from fastapi import Request
from fastapi import UploadFile

from boagent.core.http.responses import ok
from boagent.core.http.responses import page as page_response
from boagent.modules.skills.application.service import SkillService
from boagent.modules.skills.domain.validator import SkillSourceFile
from boagent.modules.skills.presentation.deps import get_skill_service
from boagent.modules.skills.presentation.schemas import SkillCreateRequest
from boagent.modules.skills.presentation.schemas import SkillDraftCreateRequest
from boagent.modules.skills.presentation.schemas import SkillFileRequest
from boagent.modules.skills.presentation.schemas import SkillFileResponse
from boagent.modules.skills.presentation.schemas import SkillVisibilityRequest
from boagent.modules.skills.presentation.schemas import skill_to_response
from boagent.modules.users.presentation.deps import get_current_user

router = APIRouter(prefix='/api/v1/skills', tags=['skills'])


@router.get('/')
async def list_skills(
    request: Request,
    keyword: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
    user=Depends(get_current_user),
    service: SkillService = Depends(get_skill_service),
):
    """查询当前用户可见的 Skill。"""
    skills, total = await service.alist(
        actor_id=user.user_id,
        keyword=keyword,
        page=page,
        page_size=page_size,
    )
    return page_response(
        request,
        [skill_to_response(skill).model_dump() for skill in skills],
        total,
    )


@router.post('/')
async def create_skill(
    request: Request,
    data: SkillCreateRequest,
    user=Depends(get_current_user),
    service: SkillService = Depends(get_skill_service),
):
    """从默认模板创建 Skill。"""
    skill = await service.acreate_template(
        owner_id=user.user_id,
        **data.model_dump(),
    )
    return ok(request, skill_to_response(skill).model_dump())


@router.post('/from-files')
async def create_skill_from_files(
    request: Request,
    data: SkillDraftCreateRequest,
    user=Depends(get_current_user),
    service: SkillService = Depends(get_skill_service),
):
    """保存前端编辑的完整 Skill 草稿。"""
    files = [
        SkillSourceFile(file.path, file.content.encode('utf-8'), file.content_type)
        for file in data.files
    ]
    skill = await service.acreate_draft(
        owner_id=user.user_id,
        files=files,
        is_public=data.is_public,
    )
    return ok(request, skill_to_response(skill).model_dump())


@router.post('/upload')
async def upload_skill(
    request: Request,
    archive: UploadFile = File(...),
    is_public: bool = Form(False),
    user=Depends(get_current_user),
    service: SkillService = Depends(get_skill_service),
):
    """上传 ZIP 并创建 Skill。"""
    skill = await service.acreate_zip(
        owner_id=user.user_id,
        data=await archive.read(),
        is_public=is_public,
    )
    return ok(request, skill_to_response(skill).model_dump())


@router.get('/{skill_id}')
async def get_skill(
    request: Request,
    skill_id: str,
    user=Depends(get_current_user),
    service: SkillService = Depends(get_skill_service),
):
    """读取 Skill 详情。"""
    skill = await service.aget(skill_id, actor_id=user.user_id)
    return ok(request, skill_to_response(skill).model_dump())


@router.patch('/{skill_id}/visibility')
async def update_visibility(
    request: Request,
    skill_id: str,
    data: SkillVisibilityRequest,
    user=Depends(get_current_user),
    service: SkillService = Depends(get_skill_service),
):
    """更新 Skill 公有/私有属性。"""
    skill = await service.aset_visibility(
        skill_id,
        data.is_public,
        actor_id=user.user_id,
    )
    return ok(request, skill_to_response(skill).model_dump())


@router.get('/{skill_id}/files/{path:path}')
async def get_skill_file(
    request: Request,
    skill_id: str,
    path: str,
    user=Depends(get_current_user),
    service: SkillService = Depends(get_skill_service),
):
    """读取 Skill 文件内容。"""
    _, entry, content = await service.aget_file(skill_id, path, actor_id=user.user_id)
    return ok(
        request,
        SkillFileResponse(
            path=path,
            content=content.decode('utf-8'),
            content_type=str(entry['content_type']),
        ).model_dump(),
    )


@router.put('/{skill_id}/files/{path:path}')
async def upsert_skill_file(
    request: Request,
    skill_id: str,
    path: str,
    data: SkillFileRequest,
    user=Depends(get_current_user),
    service: SkillService = Depends(get_skill_service),
):
    """创建或更新 Skill 文件。"""
    skill = await service.aupsert_file(
        skill_id,
        path,
        data.content.encode('utf-8'),
        data.content_type,
        actor_id=user.user_id,
    )
    return ok(request, skill_to_response(skill).model_dump())


@router.delete('/{skill_id}/files/{path:path}')
async def delete_skill_file(
    request: Request,
    skill_id: str,
    path: str,
    user=Depends(get_current_user),
    service: SkillService = Depends(get_skill_service),
):
    """删除 Skill 文件。"""
    skill = await service.adelete_file(skill_id, path, actor_id=user.user_id)
    return ok(request, skill_to_response(skill).model_dump())


@router.delete('/{skill_id}')
async def delete_skill(
    request: Request,
    skill_id: str,
    user=Depends(get_current_user),
    service: SkillService = Depends(get_skill_service),
):
    """删除未被 Agent 引用的 Skill。"""
    await service.adelete(skill_id, actor_id=user.user_id)
    return ok(request)
