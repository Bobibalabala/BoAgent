"""加载并校验 Agent runtime spec。"""

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from boagent.modules.execution.domain.errors import SpecLoadError
from boagent.modules.execution.domain.errors import SpecValidationError

_REQUIRED_TOP_LEVEL = {
    'agent_info',
    'model',
    'prompt',
    'agent_config',
    'tools',
    'mcps',
    'skills',
}


class RuntimeSpecLoader:
    """从受控路径加载 runtime spec。"""

    def load(self, path: str | Path) -> dict[str, Any]:
        """读取 UTF-8 JSON 并校验最低运行结构。"""
        try:
            payload = json.loads(Path(path).read_text(encoding='utf-8'))
        except (OSError, json.JSONDecodeError) as exc:
            raise SpecLoadError('failed to load runtime spec') from exc
        return self.validate(payload)

    def validate(self, payload: Any) -> dict[str, Any]:
        """校验 spec 顶层结构并返回普通字典。"""
        if not isinstance(payload, Mapping):
            raise SpecValidationError('runtime spec must be an object')
        missing = _REQUIRED_TOP_LEVEL - payload.keys()
        if missing:
            raise SpecValidationError('runtime spec is missing required fields')
        for name in ('agent_info', 'model', 'prompt', 'agent_config'):
            if not isinstance(payload[name], Mapping):
                raise SpecValidationError(f'{name} must be an object')
        for name in ('tools', 'mcps', 'skills'):
            if not isinstance(payload[name], list):
                raise SpecValidationError(f'{name} must be an array')
        return dict(payload)
