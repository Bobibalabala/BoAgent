"""模型目录应用服务。"""

import asyncio
import ipaddress
import socket
from collections.abc import Mapping
from io import BytesIO
from typing import Any
from urllib.parse import urlparse

from langchain_core.messages import HumanMessage
from PIL import Image
from PIL import ImageStat
from sqlalchemy.ext.asyncio import AsyncSession

from boagent.core.aicore.media.image.factory import create_image_provider
from boagent.core.aicore.media.image.types import ImageProviderError
from boagent.core.aicore.media.image.types import ImageProviderUnsupportedError
from boagent.core.aicore.model import ModelConfig
from boagent.core.aicore.model import create as create_runtime_model
from boagent.core.common.clock import now_ms
from boagent.core.common.ids import new_id
from boagent.core.config.settings import settings
from boagent.core.http.exceptions import ConflictError
from boagent.core.http.exceptions import NotFoundError
from boagent.core.security.crypto import decrypt
from boagent.core.security.crypto import encrypt
from boagent.modules.models.infrastructure.orm import ModelORM
from boagent.modules.models.infrastructure.repo import ModelRepository

_MODEL_NOT_FOUND = 40401
_MODEL_STATE_CONFLICT = 40901
_CAPABILITY_CONFLICT = 40902
_IMAGE_GENERATION_PROBE_TIMEOUT = 120.0
_IMAGE_EDITING_PROBE_TIMEOUT = 120.0
_IMAGE_EDITING_PROBE_SIZE = (512, 512)
_IMAGE_EDITING_PROBE_BRIGHTNESS_THRESHOLD = 128.0
_IMAGE_EDITING_PROBE_PROMPT = (
    'Turn the entire image pure black. Do not add any other content or change the image size.'
)


def _build_image_editing_probe_image() -> bytes:
    """Build the in-memory 512×512 white PNG used by editing probes."""
    image = Image.new('RGB', _IMAGE_EDITING_PROBE_SIZE, color='white')
    output = BytesIO()
    image.save(output, format='PNG')
    return output.getvalue()


def _validate_image_editing_probe_result(
    content: bytes,
    mime_type: str,
) -> None:
    """Validate that an image-editing probe materially darkened the source image."""
    if mime_type not in {'image/png', 'image/jpeg', 'image/webp'}:
        raise ImageProviderError(
            'image editing probe result validation failed: unsupported image format'
        )
    try:
        with Image.open(BytesIO(content)) as image:
            image.load()
            brightness = sum(ImageStat.Stat(image.convert('RGB')).mean) / 3
    except ImageProviderError:
        raise
    except (OSError, ValueError) as exc:
        raise ImageProviderError(
            'image editing probe result validation failed: invalid image'
        ) from exc
    if brightness >= _IMAGE_EDITING_PROBE_BRIGHTNESS_THRESHOLD:
        raise ImageProviderError(
            'image editing probe result validation failed: image was not materially darkened'
        )


class ModelService:
    """编排模型目录、探测和能力确认用例。"""

    def __init__(self, session: AsyncSession) -> None:
        self._models = ModelRepository(session)

    async def aget(self, model_id: str) -> ModelORM:
        """获取未软删除模型。"""
        model = await self._models.aget_by_model_id(model_id)
        if model is None or model.deleted_at is not None:
            raise NotFoundError('model not found', code=_MODEL_NOT_FOUND)
        return model

    async def alist_admin(
        self,
        *,
        keyword: str | None = None,
        provider: str | None = None,
        probe_status: str | None = None,
        enabled: bool | None = None,
    ) -> list[ModelORM]:
        """查询管理员模型列表。"""
        return await self._models.alist_admin(
            keyword=keyword,
            provider=provider,
            probe_status=probe_status,
            enabled=None if enabled is None else int(enabled),
        )

    async def alist_public(
        self,
        *,
        keyword: str | None = None,
        provider: str | None = None,
        tag: str | None = None,
        vision: bool = False,
    ) -> list[ModelORM]:
        """查询普通用户可用模型。"""
        return await self._models.alist_public(
            keyword=keyword,
            provider=provider,
            tag=tag,
            vision=vision,
        )

    async def acreate(
        self,
        *,
        provider: str,
        model_kind: str,
        base_url: str | None,
        model_name: str,
        model_alias: str,
        description: str | None,
        api_key: str | None,
        tags: list[str],
    ) -> ModelORM:
        """创建模型，不依赖供应商探测成功与否。"""
        normalized_kind = _normalize_model_kind(model_kind)
        _validate_provider_endpoint(provider, base_url or None)
        timestamp = now_ms()
        model = ModelORM(
            model_id=new_id('model'),
            provider=provider,
            model_kind=normalized_kind,
            base_url=base_url.rstrip('/') if base_url else '',
            model_name=model_name.strip(),
            model_alias=model_alias.strip(),
            description=description.strip() if description else None,
            api_key_ciphertext=encrypt(api_key) if api_key else None,
            enabled=0,
            tags=_normalize_tags(tags),
            probe_status='unknown',
            confirmed_capabilities={'operations': []},
            created_at=timestamp,
            updated_at=timestamp,
        )
        await self._models.asave(model)
        return model

    async def aduplicate(
        self,
        model_id: str,
        *,
        model_name: str,
        model_kind: str | None = None,
        model_alias: str | None = None,
        description: str | None = None,
        tags: list[str] | None = None,
        base_url: str | None = None,
        provider: str | None = None,
    ) -> ModelORM:
        """基于已有模型配置创建独立且待重新验证的副本。"""
        source = await self.aget(model_id)
        timestamp = now_ms()
        copied = ModelORM(
            model_id=new_id('model'),
            provider=provider or source.provider,
            model_kind=_normalize_model_kind(model_kind or source.model_kind),
            base_url=(base_url if base_url is not None else source.base_url or '').rstrip('/'),
            model_name=model_name.strip(),
            model_alias=(model_alias or source.model_alias).strip(),
            description=(description if description is not None else source.description),
            api_key_ciphertext=source.api_key_ciphertext,
            enabled=0,
            tags=_normalize_tags(tags if tags is not None else source.tags or []),
            probe_status='unknown',
            probe_result=None,
            confirmed_capabilities={'operations': []},
            last_probe_at=None,
            last_probe_error=None,
            created_at=timestamp,
            updated_at=timestamp,
            deleted_at=None,
        )
        _validate_provider_endpoint(copied.provider, copied.base_url or None)
        await self._models.asave(copied)
        return copied

    async def aupdate(self, model_id: str, **changes: Any) -> ModelORM:
        """更新模型，不依赖供应商探测成功与否。"""
        model = await self.aget(model_id)
        if 'api_key' in changes:
            api_key = changes.pop('api_key')
            if api_key:
                model.api_key_ciphertext = encrypt(api_key)
        target_provider = changes.get('provider', model.provider)
        target_base_url = changes.get('base_url', model.base_url)
        _validate_provider_endpoint(target_provider, target_base_url or None)
        for field in (
            'provider',
            'model_kind',
            'base_url',
            'model_name',
            'model_alias',
            'description',
            'tags',
        ):
            if field not in changes or changes[field] is None:
                continue
            value = changes[field]
            if field == 'model_kind':
                value = _normalize_model_kind(value)
            elif field == 'base_url':
                value = value.rstrip('/') if value else ''
            elif field == 'tags':
                value = _normalize_tags(value)
            elif isinstance(value, str):
                value = value.strip()
            setattr(model, field, value)
        model.updated_at = now_ms()
        return model

    async def aprobe(self, model_id: str) -> ModelORM:
        """手动重新探测模型。"""
        model = await self.aget(model_id)
        await self._aprobe(model)
        if model.probe_result is not None:
            probe_result = model.probe_result
            operations = list((model.confirmed_capabilities or {}).get('operations', []))
            operations = _merge_confirmed_operation(
                operations,
                name='chat',
                probe=probe_result.get('text', {}),
                input_modalities=['text'],
                output_modalities=['text'],
            )
            vision_result = probe_result.get('vision', {})
            if vision_result.get('supported') is True:
                operations = _merge_confirmed_operation(
                    operations,
                    name='chat',
                    probe={'status': 'supported', 'supported': True},
                    input_modalities=['text', 'image'],
                    output_modalities=['text'],
                )
            elif vision_result.get('status') == 'unsupported':
                operations = _remove_chat_vision(operations)
            image_generation_probe = probe_result.get('image_generation', {})
            image_editing_probe = probe_result.get('image_editing', {})
            if _normalize_model_kind(model.model_kind) == 'image':
                operations = _replace_image_operation(
                    operations,
                    name='image_generation',
                    probe=image_generation_probe,
                    input_modalities=['text'],
                    output_modalities=['image'],
                )
                operations = _replace_image_operation(
                    operations,
                    name='image_editing',
                    probe=image_editing_probe,
                    input_modalities=['text', 'image'],
                    output_modalities=['image'],
                )
            else:
                operations = _merge_confirmed_operation(
                    operations,
                    name='image_generation',
                    probe=image_generation_probe,
                    input_modalities=['text'],
                    output_modalities=['image'],
                )
                operations = _merge_confirmed_operation(
                    operations,
                    name='image_editing',
                    probe=image_editing_probe,
                    input_modalities=['text', 'image'],
                    output_modalities=['image'],
                )
            model.confirmed_capabilities = {
                **(model.confirmed_capabilities or {}),
                'operations': operations,
                'confirmed_by': None,
                'confirmed_at': now_ms(),
                'confirmation_note': '按最新探测结果更新能力；图片 operation 仅在明确支持时保留',
            }
        return model

    async def aconfirm(
        self,
        model_id: str,
        operations: list[dict[str, Any]],
        operator_user_id: str,
        note: str | None,
    ) -> ModelORM:
        """确认自动探测明确支持的能力。"""
        model = await self.aget(model_id)
        probe_result = model.probe_result or {}
        for operation in operations:
            if not _operation_is_supported(
                operation,
                probe_result.get('text', {}),
                probe_result.get('vision', {}),
                probe_result.get('image_generation', {}),
                probe_result.get('image_editing', {}),
            ):
                raise ConflictError('capability was not confirmed by probe', code=_CAPABILITY_CONFLICT)
        model.confirmed_capabilities = {
            'operations': operations,
            'confirmed_by': operator_user_id,
            'confirmed_at': now_ms(),
            'confirmation_note': note,
        }
        model.updated_at = now_ms()
        return model

    async def aset_enabled(self, model_id: str, enabled: bool) -> ModelORM:
        """切换模型开放状态。"""
        model = await self.aget(model_id)
        model.enabled = int(enabled)
        model.updated_at = now_ms()
        return model

    async def asoft_delete(self, model_id: str) -> ModelORM:
        """软删除模型。"""
        model = await self.aget(model_id)
        model.enabled = 0
        model.deleted_at = now_ms()
        model.updated_at = now_ms()
        return model

    async def _aprobe(self, model: ModelORM) -> None:
        model.probe_status = 'running'
        model.last_probe_error = None
        model_kind = _normalize_model_kind(model.model_kind)
        if model_kind == 'embedding':
            text_result = await self._aprobe_embedding(model)
            vision_result = _skipped_probe()
            image_generation_result = _skipped_probe()
            image_editing_result = _skipped_probe()
        elif model_kind == 'image':
            text_result = _skipped_probe()
            vision_result = _skipped_probe()
            image_generation_result = await self._probe_image_generation(model)
            image_editing_result = await self._probe_image_editing(model)
        else:
            text_result = await self._probe_item(model, vision=False)
            vision_result = await self._probe_item(model, vision=True)
            image_generation_result = _skipped_probe()
            image_editing_result = _skipped_probe()
        model.probe_result = {
            'text': text_result,
            'vision': vision_result,
            'image_generation': image_generation_result,
            'image_editing': image_editing_result,
        }
        statuses = {
            text_result['status'],
            vision_result['status'],
            image_generation_result['status'],
            image_editing_result['status'],
        }
        if text_result['status'] == 'error':
            model.probe_status = 'failed'
        elif 'error' in statuses:
            model.probe_status = 'partial'
        else:
            model.probe_status = 'succeeded'
        errors = [
            item['error']
            for item in (
                text_result,
                vision_result,
                image_generation_result,
                image_editing_result,
            )
            if item.get('error')
        ]
        model.last_probe_error = '; '.join(errors)[:1000] or None
        model.last_probe_at = now_ms()
        model.updated_at = now_ms()

    async def _probe_item(
        self,
        model: ModelORM,
        *,
        vision: bool,
    ) -> dict[str, Any]:
        """执行单项聊天探测并保留分项异常。"""
        try:
            return await self._aprobe_chat(model, vision=vision)
        except Exception as exc:
            message = _safe_error(exc)
            status = 'unsupported' if vision and _is_unsupported(message) else 'error'
            return {
                'status': status,
                'supported': False if status == 'unsupported' else None,
                'latency_ms': None,
                'error': message,
            }

    async def _aprobe_chat(self, model: ModelORM, *, vision: bool) -> dict[str, Any]:
        started = now_ms()
        runtime = create_runtime_model(
            ModelConfig(
                provider=model.provider,
                model_kind='chat',
                model_name=model.model_name,
                credential=decrypt(model.api_key_ciphertext)
                if model.api_key_ciphertext
                else None,
                base_url=model.base_url,
                timeout=settings.http_total_timeout,
            )
        )
        content: Any = (
            [
                {'type': 'text', 'text': 'Describe this image in one short sentence.'},
                {
                    'type': 'image_url',
                    'image_url': {
                        'url': (
                            'data:image/png;base64,'
                            'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII='
                        ),
                    },
                },
            ]
            if vision
            else 'Reply with the single word OK.'
        )
        result = await asyncio.wait_for(
            runtime.ainvoke([HumanMessage(content=content)]),
            timeout=settings.http_total_timeout,
        )
        if not getattr(result, 'content', None):
            raise ValueError('model returned empty content')
        return {
            'status': 'supported',
            'supported': True,
            'latency_ms': max(0, now_ms() - started),
            'error': None,
        }

    async def _probe_image_editing(self, model: ModelORM) -> dict[str, Any]:
        """按 provider adapter 探测图片编辑 operation。"""
        return await self._probe_image_operation(
            model,
            operation='image_editing',
            timeout=_IMAGE_EDITING_PROBE_TIMEOUT,
        )

    async def _probe_image_generation(self, model: ModelORM) -> dict[str, Any]:
        """按 provider adapter 探测图片生成 operation。"""
        return await self._probe_image_operation(
            model,
            operation='image_generation',
            timeout=_IMAGE_GENERATION_PROBE_TIMEOUT,
        )

    async def _probe_image_operation(
        self,
        model: ModelORM,
        *,
        operation: str,
        timeout: float,
    ) -> dict[str, Any]:
        """独立探测一项 image operation，避免一个失败跳过其他 operation。"""
        started = now_ms()
        adapter = None
        try:
            credential = decrypt(model.api_key_ciphertext) if model.api_key_ciphertext else None
            adapter = create_image_provider(
                provider=model.provider,
                model_name=model.model_name,
                api_key=credential,
                base_url=model.base_url or None,
                timeout=timeout,
            )
            if operation == 'image_generation':
                await adapter.agenerate(
                    'A small blue square on a white background.',
                    size='256x256',
                )
            else:
                probe_image = _build_image_editing_probe_image()
                result = await adapter.aedit(
                    probe_image,
                    'image/png',
                    _IMAGE_EDITING_PROBE_PROMPT,
                )
                _validate_image_editing_probe_result(result.content, result.mime_type)
        except ImageProviderUnsupportedError as exc:
            return {
                'status': 'unsupported',
                'supported': False,
                'latency_ms': max(0, now_ms() - started),
                'error': _safe_error(exc),
            }
        except ImageProviderError as exc:
            return {
                'status': 'error',
                'supported': None,
                'latency_ms': max(0, now_ms() - started),
                'error': _safe_error(exc),
            }
        except Exception as exc:
            return {
                'status': 'error',
                'supported': None,
                'latency_ms': max(0, now_ms() - started),
                'error': _safe_error(exc),
            }
        finally:
            if adapter is not None:
                await adapter.aclose()
        return {
            'status': 'supported',
            'supported': True,
            'latency_ms': max(0, now_ms() - started),
            'error': None,
        }


    async def _aprobe_embedding(self, model: ModelORM) -> dict[str, Any]:
        """探测 Embedding 模型。"""
        started = now_ms()
        runtime = create_runtime_model(
            ModelConfig(
                provider=model.provider,
                model_kind='embedding',
                model_name=model.model_name,
                credential=decrypt(model.api_key_ciphertext)
                if model.api_key_ciphertext
                else None,
                base_url=model.base_url,
                timeout=settings.http_total_timeout,
            )
        )
        result = await asyncio.wait_for(
            runtime.aembed_query('probe'),
            timeout=settings.http_total_timeout,
        )
        if not result:
            raise ValueError('model returned empty embedding')
        return {
            'status': 'supported',
            'supported': True,
            'latency_ms': max(0, now_ms() - started),
            'error': None,
        }


def _validate_base_url(value: str) -> None:
    """限制探测地址，避免访问本地、私网和元数据服务。"""
    parsed = urlparse(value)
    if parsed.scheme not in {'http', 'https'} or not parsed.netloc:
        raise ValueError('base_url must use http or https')
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError('base_url cannot contain credentials, query, or fragment')
    hostname = (parsed.hostname or '').lower()
    blocked = {'localhost', 'localhost.localdomain', 'metadata.google.internal'}
    if hostname in blocked:
        raise ValueError('base_url host is not allowed')
    try:
        addresses = {
            item[4][0]
            for item in socket.getaddrinfo(hostname, parsed.port or 443)
        }
    except socket.gaierror as exc:
        raise ValueError('base_url host cannot be resolved') from exc
    for address in addresses:
        ip = ipaddress.ip_address(address)
        if not ip.is_global:
            raise ValueError('base_url host is not publicly routable')


def _normalize_tags(tags: list[str]) -> list[str]:
    """规范化并去重标签。"""
    result: list[str] = []
    for tag in tags:
        normalized = tag.strip()
        if normalized and normalized not in result:
            result.append(normalized)
    return result


def _normalize_model_kind(model_kind: str) -> str:
    """将历史图像 model kind 映射为统一 image kind。"""
    if model_kind in {'image_generation', 'image_editing'}:
        return 'image'
    return model_kind


def _validate_provider_endpoint(provider: str, base_url: str | None) -> None:
    """按 provider 要求校验可选 endpoint。"""
    if provider in {'openai_compatible', 'xai'} and not base_url:
        raise ValueError('base_url is required for this provider')
    if base_url:
        _validate_base_url(base_url)


def _skipped_probe() -> dict[str, Any]:
    """构造未适用于当前 model kind 的探测结果。"""
    return {
        'status': 'skipped',
        'supported': None,
        'latency_ms': None,
        'error': None,
    }


def _replace_image_operation(
    operations: list[dict[str, Any]],
    *,
    name: str,
    probe: Mapping[str, Any],
    input_modalities: list[str],
    output_modalities: list[str],
) -> list[dict[str, Any]]:
    """用本次探测结果覆盖单项图像能力；只有 supported 才保留。"""
    operations = [item for item in operations if item.get('name') != name]
    if probe.get('status') == 'supported' and probe.get('supported') is True:
        operations.append({
            'name': name,
            'input_modalities': input_modalities,
            'output_modalities': output_modalities,
        })
    return operations
def _merge_confirmed_operation(
    operations: list[dict[str, Any]],
    *,
    name: str,
    probe: Mapping[str, Any],
    input_modalities: list[str],
    output_modalities: list[str],
) -> list[dict[str, Any]]:
    """按探测状态合并能力；error/skipped 保留既有确认。"""
    status = probe.get('status')
    supported = probe.get('supported')
    if status not in {'supported', 'unsupported'} or supported is None:
        return operations
    operations = [item for item in operations if item.get('name') != name]
    if status == 'supported' and supported is True:
        operations.append({
            'name': name,
            'input_modalities': input_modalities,
            'output_modalities': output_modalities,
        })
    return operations


def _remove_chat_vision(operations: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """移除 Chat 的视觉输入确认，同时保留文本能力。"""
    updated: list[dict[str, Any]] = []
    for operation in operations:
        if operation.get('name') != 'chat':
            updated.append(operation)
        elif operation.get('input_modalities') == ['text', 'image']:
            updated.append({
                **operation,
                'input_modalities': ['text'],
            })
        else:
            updated.append(operation)
    return updated


def _operation_is_supported(
    operation: Mapping[str, Any],
    text: Mapping[str, Any],
    vision: Mapping[str, Any],
    image_generation: Mapping[str, Any],
    image_editing: Mapping[str, Any],
) -> bool:
    """校验确认能力是否有自动探测依据。"""
    name = operation.get('name')
    if name in {'image_generation', 'image_editing'}:
        return (
            operation.get('input_modalities') == (
                ['text'] if name == 'image_generation' else ['text', 'image']
            )
            and operation.get('output_modalities') == ['image']
            and (
                image_generation.get('status') == 'supported'
                if name == 'image_generation'
                else image_editing.get('status') == 'supported'
            )
        )
    if name != 'chat':
        return False
    if operation.get('output_modalities') != ['text']:
        return False
    inputs = set(operation.get('input_modalities', []))
    if inputs == {'text'}:
        return text.get('status') == 'supported'
    return inputs == {'text', 'image'} and vision.get('status') == 'supported'


def _has_text_capability(capabilities: Mapping[str, Any]) -> bool:
    """判断确认能力是否包含文本聊天。"""
    return any(
        operation.get('name') == 'chat'
        and operation.get('input_modalities') == ['text']
        for operation in capabilities.get('operations', [])
    )


def _is_unsupported(message: str) -> bool:
    """识别供应商明确拒绝某项能力的错误。"""
    lowered = message.lower()
    return any(
        marker in lowered
        for marker in ('not support', 'unsupported', 'image input is not allowed')
    )


def _safe_error(error: Exception) -> str:
    """将下游异常转换为不含凭据的短错误。"""
    message = str(error)
    for marker in ('sk-', 'Bearer ', 'api_key=', 'api-key='):
        if marker in message:
            message = message.split(marker, 1)[0].rstrip(' :')
    return message[:500] or 'probe failed'
