"""组织 Agent 每轮执行的上下文消息。"""

from collections.abc import Mapping
import base64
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
        attachments: tuple[tuple[str, bytes, str | None, str], ...] = (),
        blocks: tuple[dict[str, str], ...] = (),
    ) -> tuple[Message, ...]:
        """构建本轮消息；session_id 为未来历史加载保留扩展点。"""
        del session_id
        prompt = spec.get('prompt') or {}
        messages: list[Message] = []
        if spec.get('skills'):
            entries = spec['skills']
            catalog = '\n'.join(
                f"- id: {entry['skill_id']}\n"
                f"  name: {entry['name']}\n"
                f"  description: {entry['description']}\n"
                f"  instructions_file: {entry['instructions_file']}"
                for entry in entries
            )
            messages.append(SystemMessage(
                content=(
                    '可用 Skill：\n'
                    f'{catalog}\n\n'
                    '如果任务与某个 Skill 相关，必须使用当前 Agent 提供的 workspace 文件工具读取对应的 '
                    'instructions_file，再按 SKILL.md 中的引用按需读取其它文件。'
                    'Skill 文件只读。只允许使用目录中明确列出的 Skill ID 和 /skills/<skill_id>/SKILL.md 路径。'
                    '禁止生成或调用 skills:// URI、skills__list、tools.skills__list、猜测 Skill 路径，'
                    '或调用任何未注册的外部 Skill 工具；如果 Skill 不在目录中，必须视为不可用。'
                ),
            ))
        system = prompt.get('system')
        developer = prompt.get('developer')
        if isinstance(system, str) and system.strip():
            messages.append(SystemMessage(content=system))
        if isinstance(developer, str) and developer.strip():
            messages.append(SystemMessage(content=developer))
        human_blocks: list[dict[str, Any]] = []
        attachment_index = 0
        if blocks:
            for index, request_block in enumerate(blocks):
                if request_block['type'] == 'text':
                    human_blocks.append({'type': 'text', 'text': request_block.get('text', '')})
                    continue
                filename, content, extracted_text, mime_type = attachments[attachment_index]
                attachment_index += 1
                if extracted_text is not None:
                    human_blocks.append({
                        'type': 'text',
                        'text': f'\n\n[附件：{filename}]\n{extracted_text}',
                    })
                else:
                    human_blocks.append({
                        'type': 'image',
                        'url': f'data:{mime_type};base64,{base64.b64encode(content).decode("ascii")}',
                    })
        else:
            human_blocks.append({'type': 'text', 'text': message})
            for filename, content, extracted_text, mime_type in attachments:
                if extracted_text is not None:
                    human_blocks.append({
                        'type': 'text',
                        'text': f'\n\n[附件：{filename}]\n{extracted_text}',
                    })
                else:
                    human_blocks.append({
                        'type': 'image',
                        'url': f'data:{mime_type};base64,{base64.b64encode(content).decode("ascii")}',
                    })
        messages.append(HumanMessage(
            content=message,
            content_blocks=tuple(human_blocks),
        ))
        return tuple(messages)

    def build_published(
        self,
        *,
        spec: Mapping[str, Any],
        history: tuple[Any, ...] | list[Any],
        message: str,
        session_id: str,
        attachments_by_turn: Mapping[str, list[tuple[int, Any, bytes | None, str | None, str]]],
        current_attachments: tuple[tuple[str, bytes, str | None, str], ...],
        current_blocks: tuple[dict[str, str], ...] = (),
    ) -> tuple[Message, ...]:
        """构建当前 published query 与已完成历史。"""
        del session_id
        messages = list(self.build(spec=spec, message=message, session_id=''))
        messages.pop()
        history_messages: list[Message] = []
        for turn in history:
            prior_blocks = _history_content_blocks(
                turn.query,
                attachments_by_turn.get(turn.turn_id, []),
            )
            prior_text = ''.join(
                str(block.get('text', ''))
                for block in prior_blocks
                if block.get('type') == 'text'
            )
            history_messages.append(HumanMessage(
                content=prior_text,
                content_blocks=tuple(prior_blocks),
            ))
            history_messages.append(AIMessage(content=_answer_text(turn.answer or {})))
        current_block_content = _current_content_blocks(current_blocks, current_attachments)
        current = HumanMessage(
            content=message,
            content_blocks=tuple(current_block_content),
        )
        return tuple(messages + history_messages + [current])


def _current_content_blocks(
    request_blocks: tuple[dict[str, str], ...],
    attachments: tuple[tuple[str, bytes, str | None, str], ...],
) -> list[dict[str, Any]]:
    """Resolve ordered request blocks using server-validated attachment content."""
    if not request_blocks:
        return [{'type': 'text', 'text': ''}]
    content_blocks: list[dict[str, Any]] = []
    attachment_index = 0
    for block in request_blocks:
        if block['type'] == 'text':
            content_blocks.append({'type': 'text', 'text': block.get('text', '')})
            continue
        filename, content, extracted_text, mime_type = attachments[attachment_index]
        attachment_index += 1
        if extracted_text is not None:
            content_blocks.append({
                'type': 'text',
                'text': f'\n\n[附件：{filename}]\n{extracted_text}',
            })
        else:
            content_blocks.append({
                'type': 'image',
                'url': f'data:{mime_type};base64,{base64.b64encode(content).decode("ascii")}',
            })
    return content_blocks


def _history_content_blocks(
    query: Mapping[str, Any],
    attachments: list[tuple[int, Any, bytes | None, str | None, str]],
) -> list[dict[str, Any]]:
    """Merge persisted text and attachment blocks by their original indexes."""
    indexed_blocks: list[tuple[int, dict[str, Any]]] = []
    for index, block in enumerate(query.get('blocks', [])):
        if isinstance(block, Mapping) and block.get('type') == 'text':
            indexed_blocks.append((index, {'type': 'text', 'text': str(block.get('text', ''))}))
    for index, metadata, content, extracted_text, mime_type in attachments:
        if extracted_text is not None:
            block = {
                'type': 'text',
                'text': f'\n\n[附件：{metadata.filename}]\n{extracted_text}',
            }
        elif content is not None:
            block = {
                'type': 'image',
                'url': f'data:{mime_type};base64,{base64.b64encode(content).decode("ascii")}',
            }
        else:
            continue
        indexed_blocks.append((index, block))
    return [block for _, block in sorted(indexed_blocks, key=lambda item: item[0])]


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
