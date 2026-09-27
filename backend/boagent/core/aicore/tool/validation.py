"""校验 AICore 工具定义。"""

from collections.abc import Mapping
from typing import Any

from pydantic import BaseModel

from boagent.core.aicore.tool.base import BaseAgentTool
from boagent.core.aicore.tool.errors import ToolDefinitionError


def validate_tool(tool: BaseAgentTool) -> None:
    """校验工具元数据、执行入口和参数 Schema。"""
    if not isinstance(tool, BaseAgentTool):
        raise ToolDefinitionError('tool must be a BaseAgentTool instance')
    if not isinstance(tool.name, str) or not tool.name.strip():
        raise ToolDefinitionError('tool name is required')
    if not isinstance(tool.description, str) or not tool.description.strip():
        raise ToolDefinitionError(f'tool {tool.name!r} description is required')
    if not isinstance(tool.args_schema, type) or not issubclass(tool.args_schema, BaseModel):
        raise ToolDefinitionError(f'tool {tool.name!r} args_schema must be a Pydantic model')
    if not _has_concrete_method(tool, 'run') and not _has_concrete_method(tool, 'arun'):
        raise ToolDefinitionError(f'tool {tool.name!r} must implement run or arun')

    schema = tool.args_schema.model_json_schema()
    _validate_schema(schema, tool.name)


def _has_concrete_method(tool: BaseAgentTool, name: str) -> bool:
    method = getattr(type(tool), name, None)
    base_method = getattr(BaseAgentTool, name)
    return method is not None and method is not base_method


def _validate_schema(schema: Mapping[str, Any], tool_name: str) -> None:
    if schema.get('type') != 'object':
        raise ToolDefinitionError(f'tool {tool_name!r} args_schema must define an object')
    if schema.get('additionalProperties', False) is not False:
        raise ToolDefinitionError(
            f'tool {tool_name!r} args_schema must reject additional properties'
        )
    _validate_object_properties(schema, tool_name, path='')


def _validate_object_properties(
    schema: Mapping[str, Any],
    tool_name: str,
    *,
    path: str,
) -> None:
    properties = schema.get('properties', {})
    if not isinstance(properties, Mapping):
        raise ToolDefinitionError(f'tool {tool_name!r} has invalid properties at {path or "root"}')
    for field_name, field_schema in properties.items():
        field_path = f'{path}.{field_name}' if path else str(field_name)
        resolved = _resolve_schema(field_schema, schema)
        if not isinstance(resolved, Mapping):
            raise ToolDefinitionError(
                f'tool {tool_name!r} parameter {field_path!r} has an invalid schema'
            )
        description = resolved.get('description')
        if not isinstance(description, str) or not description.strip():
            raise ToolDefinitionError(
                f'tool {tool_name!r} parameter {field_path!r} is missing description'
            )
        field_type = resolved.get('type')
        if field_type == 'object':
            if resolved.get('additionalProperties', False) is not False:
                raise ToolDefinitionError(
                    f'tool {tool_name!r} parameter {field_path!r} allows additional properties'
                )
            _validate_object_properties(resolved, tool_name, path=field_path)
        if field_type == 'array':
            items = resolved.get('items')
            if not isinstance(items, Mapping):
                raise ToolDefinitionError(
                    f'tool {tool_name!r} parameter {field_path!r} must define items'
                )
            _validate_schema_node(items, tool_name, field_path)


def _validate_schema_node(
    schema: Mapping[str, Any],
    tool_name: str,
    path: str,
) -> None:
    if schema.get('type') == 'object':
        if schema.get('additionalProperties', False) is not False:
            raise ToolDefinitionError(
                f'tool {tool_name!r} parameter {path!r} allows additional properties'
            )
        _validate_object_properties(schema, tool_name, path=path)
    if schema.get('type') == 'array':
        items = schema.get('items')
        if not isinstance(items, Mapping):
            raise ToolDefinitionError(
                f'tool {tool_name!r} parameter {path!r} must define items'
            )
        _validate_schema_node(items, tool_name, path)


def _resolve_schema(
    schema: Any,
    root_schema: Mapping[str, Any],
) -> Mapping[str, Any] | None:
    if not isinstance(schema, Mapping):
        return None
    reference = schema.get('$ref')
    if not isinstance(reference, str) or not reference.startswith('#/$defs/'):
        return schema
    definition = root_schema.get('$defs', {}).get(reference.removeprefix('#/$defs/'))
    if not isinstance(definition, Mapping):
        return None
    return definition
