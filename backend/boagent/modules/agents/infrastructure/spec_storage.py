"""持久化 Agent 运行时 spec 文件。"""

import json
import os
from pathlib import Path
import tempfile
from typing import Any

from boagent.core.config.settings import settings
from boagent.modules.agents.infrastructure.orm import AgentORM


class AgentSpecStorage:
    """保存和删除 Agent 的运行时配置文件。"""

    def __init__(self, ai_dir: str | Path | None = None) -> None:
        self._ai_dir = Path(ai_dir if ai_dir is not None else settings.ai_dir)

    def path_for(self, agent_id: str) -> Path:
        """返回 Agent 草稿 spec 的路径。"""
        return self._ai_dir / 'agents' / agent_id / 'draft' / 'spec.json'

    def save(self, agent: AgentORM) -> None:
        """以原子方式保存 Agent 当前运行时配置。"""
        target = self.path_for(agent.agent_id)
        target.parent.mkdir(parents=True, exist_ok=True)
        payload = self._payload(agent)
        temporary_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                mode='w',
                encoding='utf-8',
                dir=target.parent,
                prefix='.spec-',
                suffix='.tmp',
                delete=False,
            ) as temporary_file:
                temporary_path = Path(temporary_file.name)
                json.dump(
                    payload,
                    temporary_file,
                    ensure_ascii=False,
                    indent=2,
                )
                temporary_file.write('\n')
                temporary_file.flush()
                os.fsync(temporary_file.fileno())
            os.replace(temporary_path, target)
            temporary_path = None
        finally:
            if temporary_path is not None:
                temporary_path.unlink(missing_ok=True)

    def delete(self, agent_id: str) -> None:
        """幂等删除 Agent 草稿 spec 文件。"""
        self.path_for(agent_id).unlink(missing_ok=True)

    def save_all(self, agents: list[AgentORM]) -> None:
        """保存所有 Agent 的运行时 spec。"""
        for agent in agents:
            self.save(agent)

    def delete_all(self) -> None:
        """删除 AI 目录下所有 Agent 的 draft spec。"""
        agents_root = self._ai_dir / 'agents'
        if not agents_root.exists():
            return
        for spec_path in agents_root.glob('*/draft/spec.json'):
            spec_path.unlink(missing_ok=True)

    @staticmethod
    def _payload(agent: AgentORM) -> dict[str, Any]:
        return {
            'agent_id': agent.agent_id,
            'name': agent.name,
            'description': agent.description,
            'agent_type': agent.agent_type,
            'model_id': agent.model_id,
            'model_config': agent.model_config or {},
            'agent_config': agent.agent_config or {},
            'system_prompt': agent.system_prompt,
            'tool_ids': agent.tool_ids or [],
            'mcp_ids': agent.mcp_ids or [],
            'skill_ids': agent.skill_ids or [],
        }
