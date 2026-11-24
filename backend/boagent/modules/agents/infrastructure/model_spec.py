"""Agent runtime spec 模型角色辅助函数。"""

from typing import Any

from boagent.modules.agents.domain.model_roles import normalize_model_roles
from boagent.modules.agents.infrastructure.orm import AgentORM
from boagent.modules.models.infrastructure.orm import ModelORM


__all__ = [
    'build_role_payloads',
    'primary_model_payload',
    'snapshot_role_payloads',
]
def primary_model_payload(roles: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """将 chat 角色投影到现有 runtime spec 主模型字段。"""
    chat = roles.get('chat')
    if chat is None:
        return {
            'primary_model': None,
            'provider': None,
            'model_kind': None,
            'base_url': None,
            'api_key': None,
            'config': {},
        }
    return {
        'primary_model': chat['model_name'],
        'provider': chat['provider'],
        'model_kind': chat['model_kind'],
        'base_url': chat['base_url'],
        'api_key': chat['api_key'],
        'config': chat['config'],
    }


def build_role_payloads(
    agent: AgentORM,
    models: dict[str, ModelORM],
) -> dict[str, dict[str, Any]]:
    """从 Agent 角色配置和模型记录生成安全 runtime 角色。"""
    roles = normalize_model_roles(agent.model_config)
    return {
        role: {
            'provider': models[role].provider,
            'model_name': models[role].model_name,
            'model_kind': models[role].model_kind,
            'base_url': models[role].base_url,
            'api_key': models[role].api_key_ciphertext,
            'config': role_config.get('config', {}),
        }
        for role, role_config in roles.items()
        if role in models
    }


def snapshot_role_payloads(
    snapshot: dict[str, Any],
    models: dict[str, ModelORM],
) -> dict[str, dict[str, Any]]:
    """从发布快照和模型记录生成安全 runtime 角色。"""
    roles = normalize_model_roles(snapshot.get('model_config') or {})
    return {
        role: {
            'provider': models[role].provider,
            'model_name': models[role].model_name,
            'model_kind': models[role].model_kind,
            'base_url': models[role].base_url,
            'api_key': models[role].api_key_ciphertext,
            'config': role_config.get('config', {}),
        }
        for role, role_config in roles.items()
        if role in models
    }


__all__ = [
    'build_role_payloads',
    'primary_model_payload',
    'snapshot_role_payloads',
]
