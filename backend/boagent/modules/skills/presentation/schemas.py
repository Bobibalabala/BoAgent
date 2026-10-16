"""Skill 请求与响应模型。"""

from typing import Any

from pydantic import BaseModel
from pydantic import ConfigDict
from pydantic import Field


class SkillCreateRequest(BaseModel):
    """从模板创建 Skill 请求。"""

    model_config = ConfigDict(extra='forbid')

    name: str = Field(min_length=1, max_length=64)
    description: str = Field(min_length=1, max_length=1000)
    is_public: bool = False


class SkillDraftFileRequest(BaseModel):
    """从前端编辑草稿创建 Skill 的文件。"""

    model_config = ConfigDict(extra='forbid')

    path: str = Field(min_length=1, max_length=1024)
    content: str = Field(max_length=10 * 1024 * 1024)
    content_type: str = Field(default='text/plain', max_length=128)


class SkillDraftCreateRequest(BaseModel):
    """保存前端编辑的完整 Skill 草稿。"""

    model_config = ConfigDict(extra='forbid')

    files: list[SkillDraftFileRequest] = Field(min_length=1, max_length=500)
    is_public: bool = False


class SkillVisibilityRequest(BaseModel):
    """更新 Skill 可见性请求。"""

    model_config = ConfigDict(extra='forbid')

    is_public: bool


class SkillFileRequest(BaseModel):
    """创建或更新 Skill 文件请求。"""

    model_config = ConfigDict(extra='forbid')

    content: str = Field(max_length=10 * 1024 * 1024)
    content_type: str = Field(default='text/plain', max_length=128)


class SkillFileItem(BaseModel):
    """Skill 文件清单项。"""

    path: str
    object_key: str
    size: int
    content_type: str


class SkillResponse(BaseModel):
    """Skill 安全响应。"""

    skill_id: str
    owner_id: str
    name: str
    description: str
    is_public: bool
    status: int
    files: list[SkillFileItem]
    created_at: int
    updated_at: int


class SkillFileResponse(BaseModel):
    """Skill 文件内容响应。"""

    path: str
    content: str
    content_type: str


def skill_to_response(skill: Any) -> SkillResponse:
    """将 Skill ORM 转为安全响应。"""
    return SkillResponse(
        skill_id=skill.skill_id,
        owner_id=skill.owner_id,
        name=skill.name,
        description=skill.description,
        is_public=bool(skill.is_public),
        status=int(skill.status),
        files=[SkillFileItem.model_validate(file) for file in skill.files or []],
        created_at=skill.created_at,
        updated_at=skill.updated_at,
    )


__all__ = [
    'SkillCreateRequest',
    'SkillDraftCreateRequest',
    'SkillDraftFileRequest',
    'SkillFileItem',
    'SkillFileRequest',
    'SkillFileResponse',
    'SkillResponse',
    'SkillVisibilityRequest',
    'skill_to_response',
]
