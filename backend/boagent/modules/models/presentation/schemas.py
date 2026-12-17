"""模型目录 HTTP 请求与响应模型。"""

from typing import Any
from typing import Literal

from pydantic import BaseModel
from pydantic import ConfigDict
from pydantic import Field
from pydantic import model_validator


Provider = Literal['openai', 'openai_compatible', 'anthropic', 'ollama', 'custom', 'google', 'xai']
ModelKind = Literal['chat', 'embedding', 'image']
ProbeItemStatus = Literal['supported', 'unsupported', 'error', 'skipped']
ProbeStatus = Literal['unknown', 'running', 'succeeded', 'partial', 'failed']


class ModelCreateRequest(BaseModel):
    """创建模型请求。"""

    model_config = ConfigDict(extra='forbid')

    provider: Provider
    model_kind: ModelKind = 'chat'
    base_url: str | None = Field(default=None, max_length=1024)
    model_name: str = Field(min_length=1, max_length=255)
    model_alias: str = Field(min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    api_key: str | None = Field(default=None, min_length=1)
    tags: list[str] = Field(default_factory=list, max_length=20)

    @model_validator(mode='after')
    def validate_provider_endpoint(self) -> 'ModelCreateRequest':
        if self.provider in {'openai_compatible', 'xai'} and not self.base_url:
            raise ValueError('base_url is required for this provider')
        return self


class ModelDuplicateRequest(BaseModel):
    """复制模型请求；未提交的配置沿用源模型。"""

    model_config = ConfigDict(extra='forbid')

    provider: Provider | None = None
    model_kind: ModelKind | None = None
    base_url: str | None = Field(default=None, max_length=1024)
    model_name: str = Field(min_length=1, max_length=255)
    model_alias: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    tags: list[str] | None = Field(default=None, max_length=20)


class ModelUpdateRequest(BaseModel):
    """更新模型请求。"""

    model_config = ConfigDict(extra='forbid')

    provider: Provider | None = None
    model_kind: ModelKind | None = None
    base_url: str | None = Field(default=None, max_length=1024)
    model_name: str | None = Field(default=None, min_length=1, max_length=255)
    model_alias: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    api_key: str | None = Field(default=None, min_length=1)
    tags: list[str] | None = Field(default=None, max_length=20)


class CapabilityItem(BaseModel):
    """模型已确认的一项操作能力。"""

    model_config = ConfigDict(extra='forbid')

    name: str = Field(min_length=1, max_length=50)
    input_modalities: list[str] = Field(min_length=1, max_length=8)
    output_modalities: list[str] = Field(min_length=1, max_length=8)


class ConfirmCapabilitiesRequest(BaseModel):
    """确认模型能力请求。"""

    model_config = ConfigDict(extra='forbid')

    operations: list[CapabilityItem] = Field(max_length=20)
    confirmation_note: str | None = Field(default=None, max_length=500)


class ProbeItem(BaseModel):
    """单项探测结果。"""

    status: ProbeItemStatus
    supported: bool | None
    latency_ms: int | None = None
    error: str | None = None


class ProbeResult(BaseModel):
    """最近一次文本、视觉和生图探测结果。"""

    model_config = ConfigDict(extra='ignore')

    text: ProbeItem | None = None
    vision: ProbeItem | None = None
    image_generation: ProbeItem | None = None
    image_editing: ProbeItem | None = None


class ConfirmedCapabilities(BaseModel):
    """管理员确认的能力及其确认信息。"""

    operations: list[CapabilityItem] = Field(default_factory=list)
    confirmed_by: str | None = None
    confirmed_at: int | None = None
    confirmation_note: str | None = None


class PublicModel(BaseModel):
    """模型目录安全响应。"""

    model_config = ConfigDict(from_attributes=True)

    model_id: str
    provider: str
    model_kind: str
    model_name: str
    model_alias: str
    description: str | None
    enabled: bool
    tags: list[str]
    probe_status: str
    confirmed_capabilities: ConfirmedCapabilities
    last_probe_at: int | None


class AdminModel(PublicModel):
    """管理员模型响应，包含探测摘要但不含凭据。"""

    base_url: str
    credential_configured: bool
    credential_preview: str | None
    probe_result: ProbeResult | None
    last_probe_error: str | None
    deleted_at: int | None


def model_to_public(model: Any) -> PublicModel:
    """将 ORM 模型转换为普通用户响应。"""
    return PublicModel(
        model_id=model.model_id,
        provider=model.provider,
        model_kind=(
            'image'
            if model.model_kind in {'image_generation', 'image_editing'}
            else model.model_kind
        ),
        model_name=model.model_name,
        model_alias=model.model_alias,
        description=model.description,
        enabled=bool(model.enabled),
        tags=model.tags or [],
        probe_status=model.probe_status,
        confirmed_capabilities=model.confirmed_capabilities or {'operations': []},
        last_probe_at=model.last_probe_at,
    )


def model_to_admin(model: Any) -> AdminModel:
    """将 ORM 模型转换为管理员响应。"""
    public = model_to_public(model)
    return AdminModel(
        **public.model_dump(),
        base_url=model.base_url,
        credential_configured=bool(model.api_key_ciphertext),
        credential_preview=_mask_credential(model.api_key_ciphertext),
        probe_result=model.probe_result,
        last_probe_error=model.last_probe_error,
        deleted_at=model.deleted_at,
    )


def _mask_credential(ciphertext: str | None) -> str | None:
    """返回不依赖解密的凭据已配置提示。"""
    return 'configured' if ciphertext else None
