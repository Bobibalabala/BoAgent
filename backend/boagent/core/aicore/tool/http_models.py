"""HTTP 工具动态输入模型和配置。"""

from collections.abc import Mapping
import keyword
import re
from typing import Any

from pydantic import BaseModel
from pydantic import ConfigDict
from pydantic import Field
from pydantic import create_model


class _HttpToolInputConfig(BaseModel):
    """限制动态 HTTP 工具输入模型的额外字段。"""

    model_config = ConfigDict(extra='forbid')


_PARAMETER_TYPES: dict[str, type[Any]] = {
    'string': str,
    'integer': int,
    'number': float,
    'boolean': bool,
}
_PARAMETER_NAME = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*$')


def build_input_model(parameters: list[Any]) -> type[Any]:
    """根据受限参数定义创建动态 Pydantic 输入模型。"""
    fields: dict[str, tuple[Any, Any]] = {}
    names: set[str] = set()
    for parameter in parameters:
        name = _parameter_value(parameter, 'name')
        description = _parameter_value(parameter, 'description')
        parameter_type = _parameter_value(parameter, 'type')
        required = _parameter_value(parameter, 'required')
        default_value = _parameter_value(parameter, 'default')
        if name in names:
            raise ValueError(f'duplicate tool parameter name: {name}')
        names.add(name)
        if not _PARAMETER_NAME.fullmatch(name) or keyword.iskeyword(name):
            raise ValueError(f'invalid tool parameter name: {name}')
        field_type = _PARAMETER_TYPES.get(parameter_type)
        if field_type is None:
            raise ValueError(f'unsupported tool parameter type: {parameter_type}')
        default = ... if required else default_value
        fields[name] = (
            field_type,
            Field(default=default, description=description),
        )
    return create_model('HttpToolInput', __base__=_HttpToolInputConfig, **fields)


def validate_input_schema(
    parameters: list[Any],
    input_schema: Mapping[str, Any],
) -> type[Any]:
    """重建动态模型并确认与持久化 Schema 一致。"""
    model = build_input_model(parameters)
    if _normalize_schema(model.model_json_schema()) != _normalize_schema(input_schema):
        raise ValueError('HTTP tool input_schema does not match parameters')
    return model


def _parameter_value(parameter: Any, name: str) -> Any:
    """从 Pydantic 参数对象或普通字典读取字段。"""
    if isinstance(parameter, Mapping):
        return parameter.get(name)
    return getattr(parameter, name)


def _normalize_schema(value: Mapping[str, Any]) -> dict[str, Any]:
    """规范化输入 Schema 供稳定比较。"""
    return {key: value[key] for key in sorted(value)}


__all__ = [
    'build_input_model',
    'validate_input_schema',
]
