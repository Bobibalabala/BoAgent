"""工具模块基础行为测试。"""

import pytest

from boagent.builtin_tools.registry import build_builtin_registry
from boagent.builtin_tools.time import TimeTool
from boagent.core.aicore.tool.http_models import build_input_model
from boagent.modules.tools.presentation.schemas import HttpParameterDefinition


def test_builtin_registry_uses_fixed_tool_id() -> None:
    """测试内置注册表按固定 tool_id 建立映射。"""
    registry = build_builtin_registry((TimeTool,))

    assert registry['tool.time.get_current_time'] is TimeTool


def test_dynamic_input_model_rejects_extra_fields() -> None:
    """测试动态输入模型拒绝未声明参数。"""
    model = build_input_model([
        HttpParameterDefinition(
            name='city',
            description='城市名称',
            type='string',
        ),
    ])

    with pytest.raises(ValueError):
        model.model_validate({'city': 'Shanghai', 'unexpected': True})


def test_dynamic_input_model_rejects_python_keyword() -> None:
    """测试动态输入模型拒绝 Python 关键字参数名。"""
    with pytest.raises(ValueError, match='invalid tool parameter name'):
        build_input_model([
            HttpParameterDefinition(
                name='class',
                description='无效参数',
                type='string',
            ),
        ])
