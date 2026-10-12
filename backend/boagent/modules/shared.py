"""跨模块唯一入口。只允许其它模块的 application 导入。

各模块 public 只碰本模块的 domain/、infrastructure/，禁止 import application，
因此这里可以直接汇总各 Public<模块名>Capability，不会绕回 application。
"""

from __future__ import annotations

# 有模块提供 public 时在此导出，例如：
# from boagent.modules.tools.public import PublicToolsCapability
#
# __all__ = [
#     'PublicToolsCapability',
# ]

from boagent.modules.mcp.public import PublicMCPCapability
from boagent.modules.models.public import PublicModelsCapability
from boagent.modules.sessions.public import PublicSessionsCapability
from boagent.modules.tools.public import PublicToolsCapability

__all__ = [
    'PublicMCPCapability',
    'PublicSessionsCapability',
    'PublicModelsCapability',
    'PublicToolsCapability',
]
