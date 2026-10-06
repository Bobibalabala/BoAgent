"""组织 Agent 每轮执行的上下文消息。"""

from collections.abc import Mapping
from typing import Any

from boagent.core.aicore.message import HumanMessage
from boagent.core.aicore.message import Message
from boagent.core.aicore.message import SystemMessage


class ContextManager:
    """按固定顺序生成 prompt 与用户消息。"""

    def build(
        self,
        *,
        spec: Mapping[str, Any],
        message: str,
        session_id: str,
    ) -> tuple[Message, ...]:
        """构建本轮消息；session_id 为未来历史加载保留扩展点。"""
        del session_id
        prompt = spec.get('prompt') or {}
        messages: list[Message] = []
        system = prompt.get('system')
        developer = prompt.get('developer')
        if isinstance(system, str) and system.strip():
            messages.append(SystemMessage(content=system))
        if isinstance(developer, str) and developer.strip():
            messages.append(SystemMessage(content=developer))
        messages.append(HumanMessage(content=message))
        return tuple(messages)
