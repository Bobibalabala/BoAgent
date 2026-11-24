"""持久化 Agent 运行时 spec 文件。"""

import json
import os
from pathlib import Path
import tempfile
from typing import Any

from boagent.core.config.settings import settings
from boagent.modules.agents.domain.config import normalize_agent_config
from boagent.modules.agents.domain.model_roles import normalize_model_roles
from boagent.modules.agents.domain.mcp import agent_mcp_bindings
from boagent.modules.agents.infrastructure.model_spec import build_role_payloads
from boagent.modules.agents.infrastructure.model_spec import primary_model_payload
from boagent.modules.agents.infrastructure.model_spec import snapshot_role_payloads
from boagent.modules.agents.infrastructure.orm import AgentORM
from boagent.modules.models.infrastructure.orm import ModelORM


class AgentSpecStorage:
    """保存和删除 Agent 的运行时配置文件。"""

    def __init__(self, ai_dir: str | Path | None = None) -> None:
        self._ai_dir = Path(ai_dir if ai_dir is not None else settings.ai_dir)

    def path_for(
        self,
        agent_id: str,
        version: str = 'draft',
    ) -> Path:
        """返回 Agent 指定运行版本 spec 的路径。"""
        if version not in {'draft', 'published'}:
            raise ValueError('unsupported Agent spec version')
        return self._ai_dir / 'agents' / agent_id / version / 'spec.json'

    def save(
        self,
        agent: AgentORM,
        model: ModelORM | None = None,
        tools: list[dict[str, Any]] | None = None,
        mcps: list[dict[str, Any]] | None = None,
        skills: list[dict[str, Any]] | None = None,
        model_roles: dict[str, ModelORM] | None = None,
    ) -> None:
        """以原子方式保存 Agent 当前草稿运行时配置。"""
        self.save_payload(
            agent.agent_id,
            self._payload(
                agent,
                model,
                tools=tools,
                mcps=mcps,
                skills=skills,
                model_roles=model_roles,
            ),
            version='draft',
        )

    def save_published(
        self,
        agent_id: str,
        snapshot: dict[str, Any],
        model: ModelORM | None = None,
        model_roles: dict[str, ModelORM] | None = None,
    ) -> None:
        """根据发布快照保存 Agent 发布运行时配置。"""
        self.save_payload(
            agent_id,
            self._payload_from_snapshot(agent_id, snapshot, model, model_roles),
            version='published',
        )

    def save_payload(
        self,
        agent_id: str,
        payload: dict[str, Any],
        *,
        version: str,
    ) -> None:
        """以原子方式保存指定版本的运行时配置。"""
        target = self.path_for(agent_id, version)
        target.parent.mkdir(parents=True, exist_ok=True)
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
        """幂等删除 Agent 的草稿和发布 spec 文件。"""
        self.path_for(agent_id, 'draft').unlink(missing_ok=True)
        self.path_for(agent_id, 'published').unlink(missing_ok=True)

    def save_all(
        self,
        agents: list[AgentORM],
        models: dict[str, ModelORM] | None = None,
        tools_by_agent: dict[str, list[dict[str, Any]]] | None = None,
        published_snapshots: dict[str, dict[str, Any]] | None = None,
        mcp_snapshots_by_agent: dict[str, list[dict[str, Any]]] | None = None,
        skills_by_agent: dict[str, list[dict[str, Any]]] | None = None,
    ) -> None:
        """保存所有 Agent 的运行时 spec。

        每个未删除 Agent 始终重建 draft spec（来自编辑态）；
        只要 ``published_version`` 非空且能查到对应发布快照，
        额外重建 published spec（来自不可变快照），与 ``status`` 无关。
        这样即便草稿被编辑过（``status`` 重置为 ``draft``），
        只要仍持有发布指针，published spec 就会保留。
        """
        model_by_id = models or {}
        tool_snapshots = tools_by_agent or {}
        versions = published_snapshots or {}
        mcp_snapshots = mcp_snapshots_by_agent or {}
        skill_snapshots = skills_by_agent or {}
        for agent in agents:
            role_models = {
                role: model_by_id[role_config['model_id']]
                for role, role_config in normalize_model_roles(agent.model_config).items()
                if role_config['model_id'] in model_by_id
            }
            self.save(
                agent,
                None,
                tools=tool_snapshots.get(agent.agent_id, []),
                mcps=mcp_snapshots.get(agent.agent_id, []),
                skills=skill_snapshots.get(agent.agent_id, []),
                model_roles=role_models,
            )
            version_snapshot = versions.get(agent.published_version or '')
            if version_snapshot is not None:
                self.save_published(
                    agent.agent_id,
                    version_snapshot,
                    None,
                    {
                        role: model_by_id[role_config['model_id']]
                        for role, role_config in normalize_model_roles(
                            version_snapshot.get('model_config') or {},
                        ).items()
                        if role_config['model_id'] in model_by_id
                    },
                )

    def delete_all(self) -> None:
        """删除 AI 目录下所有 Agent 的 draft 和 published spec。"""
        agents_root = self._ai_dir / 'agents'
        if not agents_root.exists():
            return
        for version in ('draft', 'published'):
            for spec_path in agents_root.glob(f'*/{version}/spec.json'):
                spec_path.unlink(missing_ok=True)

    @staticmethod
    def _payload_from_snapshot(
        agent_id: str,
        snapshot: dict[str, Any],
        model: ModelORM | None = None,
        model_roles: dict[str, ModelORM] | None = None,
    ) -> dict[str, Any]:
        agent_type = str(snapshot.get('agent_type') or '').strip()
        if not agent_type:
            raise ValueError('agent_type is required')
        prompt = snapshot.get('prompt') or {'system': None, 'developer': None}
        role_payloads = snapshot_role_payloads(
            snapshot,
            model_roles or ({'chat': model} if model else {}),
        )
        model_payload = primary_model_payload(role_payloads)
        if role_payloads:
            model_payload['roles'] = role_payloads
        return {
            'agent_info': {
                'agent_id': agent_id,
                'name': snapshot.get('name', ''),
                'version': 'published',
                'agent_type': agent_type,
            },
            'model': model_payload,
            'prompt': {
                'system': prompt.get('system'),
                'developer': prompt.get('developer'),
            },
            'agent_config': normalize_agent_config(snapshot.get('agent_config')),
            'workspace_enabled': bool(snapshot.get('workspace_enabled', True)),
            'tools': list(snapshot.get('tools') or []),
            'mcps': list(snapshot.get('mcps') or snapshot.get('mcp_bindings') or []),
            'skills': list(snapshot.get('skills') or []),
        }

    @staticmethod
    def snapshot_from_agent(
        agent: AgentORM,
        tools: list[dict[str, Any]] | None = None,
        mcps: list[dict[str, Any]] | None = None,
        skills: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """提取路线 A 发布所需的 Agent 配置快照。"""
        payload = {
            'name': agent.name,
            'description': agent.description,
            'agent_type': agent.agent_type,
            'model_config': dict(agent.model_config or {}),
            'agent_config': normalize_agent_config(agent.agent_config),
            'prompt': dict(agent.prompt or {'system': None, 'developer': None}),
            'tool_ids': list(agent.tool_ids or []),
            'skill_ids': list(agent.skill_ids or []),
            'skills': list(skills or []),
            'mcp_bindings': agent_mcp_bindings(agent),
            'workspace_enabled': bool(
                1 if getattr(agent, 'workspace_enabled', None) is None else agent.workspace_enabled
            ),
        }
        if tools is not None:
            payload['tools'] = list(tools)
        if mcps is not None:
            payload['mcps'] = list(mcps)
        if skills is not None:
            payload['skills'] = list(skills)
        return payload

    @staticmethod
    def _payload(
        agent: AgentORM,
        model: ModelORM | None = None,
        *,
        tools: list[dict[str, Any]] | None = None,
        mcps: list[dict[str, Any]] | None = None,
        skills: list[dict[str, Any]] | None = None,
        model_roles: dict[str, ModelORM] | None = None,
    ) -> dict[str, Any]:
        agent_type = (agent.agent_type or '').strip()
        if not agent_type:
            raise ValueError('agent_type is required')
        role_payloads = build_role_payloads(
            agent,
            model_roles or ({'chat': model} if model else {}),
        )
        model_payload = primary_model_payload(role_payloads)
        if role_payloads:
            model_payload['roles'] = role_payloads
        prompt = agent.prompt or {'system': None, 'developer': None}
        return {
            'agent_info': {
                'agent_id': agent.agent_id,
                'name': agent.name,
                'version': agent.status,
                'agent_type': agent_type,
            },
            'model': model_payload,
            'prompt': {
                'system': prompt.get('system'),
                'developer': prompt.get('developer'),
            },
            'agent_config': normalize_agent_config(agent.agent_config),
            'workspace_enabled': bool(
                1 if getattr(agent, 'workspace_enabled', None) is None else agent.workspace_enabled
            ),
            'tools': list(tools or []),
            'mcps': list(mcps or []),
            'skills': list(skills or []),
        }
