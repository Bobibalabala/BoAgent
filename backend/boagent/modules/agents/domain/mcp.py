"""Agent MCP 绑定的校验与兼容转换。"""

from collections.abc import Mapping


class McpBindingError(ValueError):
    """MCP 绑定结构无效。"""


def normalize_mcp_bindings(value: object) -> list[dict[str, object]]:
    """校验并复制 MCP 绑定，避免把 namespace 名称或可变输入写入 ORM。"""
    if not isinstance(value, list):
        raise McpBindingError('mcp_bindings must be a list')

    bindings: list[dict[str, object]] = []
    seen: set[str] = set()
    for binding in value:
        if not isinstance(binding, Mapping):
            raise McpBindingError('each mcp binding must be an object')
        mcp_id = binding.get('mcp_id')
        allowed_tools = binding.get('allowed_tools')
        if not isinstance(mcp_id, str) or not mcp_id.strip():
            raise McpBindingError('mcp_id must be a non-empty string')
        if mcp_id in seen:
            raise McpBindingError('duplicate mcp binding')
        if not isinstance(allowed_tools, list) or not all(
            isinstance(tool_name, str) and bool(tool_name.strip())
            for tool_name in allowed_tools
        ):
            raise McpBindingError('allowed_tools must contain non-empty strings')
        if '*' in allowed_tools and allowed_tools != ['*']:
            raise McpBindingError('wildcard must be the only allowed tool')
        seen.add(mcp_id)
        bindings.append(
            {
                'mcp_id': mcp_id,
                'allowed_tools': list(allowed_tools),
            }
        )
    return bindings


def legacy_mcp_bindings(mcp_ids: object) -> list[dict[str, object]]:
    """把旧版 MCP ID 列表转换成全工具绑定。"""
    if not isinstance(mcp_ids, list):
        return []
    return normalize_mcp_bindings(
        [
            {'mcp_id': mcp_id, 'allowed_tools': ['*']}
            for mcp_id in mcp_ids
            if isinstance(mcp_id, str) and mcp_id.strip()
        ]
    )


def agent_mcp_bindings(agent: object) -> list[dict[str, object]]:
    """从 Agent ORM 读取新字段，并兼容尚未迁移的旧字段。"""
    bindings = getattr(agent, 'mcp_bindings', None)
    if bindings:
        return normalize_mcp_bindings(bindings)
    return legacy_mcp_bindings(getattr(agent, 'mcp_ids', []))
