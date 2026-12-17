"""Agent 模型角色配置规则。"""

from collections.abc import Mapping
from typing import Any

_MODEL_ROLES = {'chat', 'image_generation', 'image_editing'}
_DEFAULT_CHAT_CONFIG: dict[str, Any] = {
    'timeout': 30,
    'retry_policy': {'max_retries': 2},
}


def _normalize_chat_config(value: Mapping[str, Any]) -> dict[str, Any]:
    config = {**_DEFAULT_CHAT_CONFIG, **value}
    retry_policy = value.get('retry_policy')
    config['retry_policy'] = {
        'max_retries': 2,
        **(dict(retry_policy) if isinstance(retry_policy, Mapping) else {}),
    }
    return config


def normalize_model_roles(model_config: Mapping[str, Any] | None) -> dict[str, dict[str, Any]]:
    """解析唯一的模型角色配置格式。"""
    config = dict(model_config or {})
    raw_models = config.get('models')
    if not isinstance(raw_models, Mapping):
        raise ValueError('model_config.models must be an object')
    roles: dict[str, dict[str, Any]] = {}
    for role, raw_role in raw_models.items():
        if role not in _MODEL_ROLES or not isinstance(raw_role, Mapping):
            raise ValueError(f'invalid model role: {role}')
        model_id = raw_role.get('model_id')
        if not isinstance(model_id, str) or not model_id.strip():
            raise ValueError(f'model role requires model_id: {role}')
        config = raw_role.get('config', {})
        if not isinstance(config, Mapping):
            raise ValueError(f'model role config must be an object: {role}')
        roles[role] = {
            'model_id': model_id.strip(),
            'config': _normalize_chat_config(config) if role == 'chat' else dict(config),
        }
    if 'chat' not in roles:
        raise ValueError('chat model role is required')
    return roles


__all__ = ['normalize_model_roles']
