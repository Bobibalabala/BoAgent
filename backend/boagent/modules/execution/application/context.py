"""组织 Agent 每轮执行的上下文消息。"""

from collections.abc import Mapping
from typing import Any

from boagent.core.aicore.message import AIMessage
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

    def build_published(
        self,
        *,
        spec: Mapping[str, Any],
        history: tuple[Any, ...] | list[Any],
        message: str,
        session_id: str,
    ) -> tuple[Message, ...]:
        """构建当前 published query 与已完成历史。"""
        del session_id
        messages = list(self.build(spec=spec, message=message, session_id=''))
        current = messages.pop()
        history_messages: list[Message] = []
        for turn in history:
            history_messages.append(HumanMessage(content=_query_text(turn.query)))
            history_messages.append(AIMessage(content=_answer_text(turn.answer or {})))
        return tuple(messages + history_messages + [current])


def _query_text(query: Mapping[str, Any]) -> str:
    blocks = query.get('blocks', [])
    if not isinstance(blocks, list):
        return ''
    return ''.join(
        str(block.get('text', ''))
        for block in blocks
        if isinstance(block, Mapping) and block.get('type') == 'text'
    )


def _answer_text(answer: Mapping[str, Any]) -> str:
    blocks = answer.get('blocks', [])
    if not isinstance(blocks, list):
        return ''
    return ''.join(
        str(block.get('text', ''))
        for block in blocks
        if isinstance(block, Mapping) and block.get('type') == 'text'
    )
