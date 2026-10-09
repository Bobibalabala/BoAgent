"""Agent 配置中的上下文策略。"""

from collections.abc import Mapping
from typing import Any

DEFAULT_HISTORY_TURNS = 10
MAX_HISTORY_TURNS = 50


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
