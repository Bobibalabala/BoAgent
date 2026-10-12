"""Agent 配置中的上下文策略。"""

from collections.abc import Mapping
from typing import Any

DEFAULT_HISTORY_TURNS = 10
MAX_HISTORY_TURNS = 50


def normalize_mcp_bindings(bindings: object) -> list[dict[str, object]]:
    """规范化 MCP 绑定，兼容旧版 MCP ID 列表。"""
    if bindings is None:
        return []
    if not isinstance(bindings, list):
        raise ValueError('mcp_bindings must be an array')
    normalized: list[dict[str, object]] = []
    for binding in bindings:
        if isinstance(binding, str):
            binding = {'mcp_id': binding, 'allowed_tools': ['*']}
        if not isinstance(binding, dict):
            raise ValueError('mcp binding must be an object')
        mcp_id = binding.get('mcp_id')
        allowed = binding.get('allowed_tools', ['*'])
        if not isinstance(mcp_id, str) or not mcp_id.strip():
            raise ValueError('mcp_id is required')
        if not isinstance(allowed, list) or any(
            not isinstance(name, str) or not name for name in allowed
        ):
            raise ValueError('allowed_tools must be an array of names')
        if '*' in allowed and len(allowed) != 1:
            raise ValueError('wildcard cannot be combined with tools')
        normalized.append({
            'mcp_id': mcp_id.strip(),
            'allowed_tools': list(dict.fromkeys(allowed)),
        })
    if len({str(item['mcp_id']) for item in normalized}) != len(normalized):
        raise ValueError('duplicate MCP binding')
    return normalized


def normalize_agent_config(agent_config: Mapping[str, Any] | None) -> dict[str, Any]:
    """补齐并校验 Agent 上下文配置。"""
    result = dict(agent_config or {})
    context = dict(result.get('context') or {})
    history_turns = context.get('history_turns', DEFAULT_HISTORY_TURNS)
    if isinstance(history_turns, bool) or not isinstance(history_turns, int):
        raise ValueError('context.history_turns must be an integer')
    if not 0 <= history_turns <= MAX_HISTORY_TURNS:
        raise ValueError('context.history_turns must be between 0 and 50')
    context['history_turns'] = history_turns
    result['context'] = context
    return result
