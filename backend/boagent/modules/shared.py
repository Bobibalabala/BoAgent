"""跨模块唯一入口。只允许其它模块的 application 导入。"""

from boagent.modules.agents.public import PublicAgentsCapability
from boagent.modules.attachments.public import PublicAttachmentsCapability
from boagent.modules.mcp.public import PublicMCPCapability
from boagent.modules.execution.public import PublicDebugSessionsCapability
from boagent.modules.execution.public import PublicExecutionWorkspaceCapability
from boagent.modules.models.public import PublicModelsCapability
from boagent.modules.sessions.public import PublicSessionsCapability
from boagent.modules.skills.public import PublicSkillsCapability
from boagent.modules.tools.public import PublicToolsCapability

__all__ = [
    'PublicAgentsCapability',
    'PublicAttachmentsCapability',
    'PublicMCPCapability',
    'PublicDebugSessionsCapability',
    'PublicExecutionWorkspaceCapability',
    'PublicModelsCapability',
    'PublicSessionsCapability',
    'PublicSkillsCapability',
    'PublicToolsCapability',
]
