"""模型模块跨模块公开能力。"""

from dataclasses import dataclass
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from boagent.modules.models.infrastructure.orm import ModelORM
from boagent.modules.models.infrastructure.repo import ModelRepository


@dataclass(frozen=True, slots=True)
class ModelBrief:
    """跨模块使用的安全模型摘要。"""

    model_id: str
    provider: str
    model_kind: str
    model_name: str
    model_alias: str
    enabled: bool
    confirmed_capabilities: dict[str, Any]


class PublicModelsCapability:
    """向 Agent 发布与执行流程暴露模型状态和能力。"""

    @classmethod
    async def aget_brief(
        cls,
        session: AsyncSession,
        model_id: str,
    ) -> ModelBrief | None:
        """读取当前未删除模型摘要。"""
        model = await ModelRepository(session).aget_by_model_id(model_id)
        if model is None or model.deleted_at is not None:
            return None
        return _to_brief(model)

    @classmethod
    async def ais_usable(
        cls,
        session: AsyncSession,
        model_id: str,
        *,
        operation: str = 'chat',
        input_modalities: tuple[str, ...] = ('text',),
    ) -> bool:
        """校验模型当前是否启用且具备所需确认能力。"""
        brief = await cls.aget_brief(session, model_id)
        if brief is None or not brief.enabled:
            return False
        expected = set(input_modalities)
        return any(
            item.get('name') == operation
            and expected.issubset(set(item.get('input_modalities', [])))
            for item in brief.confirmed_capabilities.get('operations', [])
        )


def _to_brief(model: ModelORM) -> ModelBrief:
    return ModelBrief(
        model_id=model.model_id,
        provider=model.provider,
        model_kind=model.model_kind,
        model_name=model.model_name,
        model_alias=model.model_alias,
        enabled=bool(model.enabled),
        confirmed_capabilities=model.confirmed_capabilities or {'operations': []},
    )
