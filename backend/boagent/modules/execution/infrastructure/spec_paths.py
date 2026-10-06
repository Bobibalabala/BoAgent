"""Runtime spec 存储路径辅助。"""

from pathlib import Path

from boagent.core.config.settings import settings


class AgentSpecPaths:
    """解析 Agent 已知版本对应的受控 spec 路径。"""

    def __init__(self, ai_dir: str | Path | None = None) -> None:
        self._ai_dir = Path(ai_dir if ai_dir is not None else settings.ai_dir)

    def draft(self, agent_id: str) -> Path:
        """返回 Agent draft spec 路径。"""
        return self._path(agent_id, 'draft')

    def published(self, agent_id: str) -> Path:
        """返回 Agent published spec 路径。"""
        return self._path(agent_id, 'published')

    def _path(self, agent_id: str, version: str) -> Path:
        if not agent_id or '/' in agent_id or '\\' in agent_id or agent_id in {'.', '..'}:
            raise ValueError('invalid agent id')
        return self._ai_dir / 'agents' / agent_id / version / 'spec.json'
