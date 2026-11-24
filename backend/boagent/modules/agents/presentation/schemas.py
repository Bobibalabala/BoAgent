"""Agent 管理请求与响应模型。"""

from typing import Any
from typing import Literal

from pydantic import BaseModel
from pydantic import ConfigDict
from pydantic import Field
from pydantic import field_validator

from boagent.modules.agents.domain.config import DEFAULT_HISTORY_TURNS
from boagent.modules.agents.domain.config import MAX_HISTORY_TURNS
from boagent.modules.agents.domain.dashboard import DashboardStats
from boagent.modules.agents.domain.mcp import agent_mcp_bindings
from boagent.modules.agents.domain.mcp import normalize_mcp_bindings
from boagent.modules.agents.domain.model_roles import normalize_model_roles

AgentStatus = Literal['draft', 'published', 'archived']
AgentType = Literal['react', 'planning']


class AgentCreateRequest(BaseModel):
    """创建 Agent 请求。"""

    model_config = ConfigDict(extra='forbid', populate_by_name=True)

    name: str = Field(min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    agent_type: AgentType = 'react'
    workspace_enabled: bool = True
    model_parameters: dict[str, Any] = Field(alias='model_config')
    agent_config: dict[str, Any] = Field(default_factory=lambda: {
        'context': {'history_turns': DEFAULT_HISTORY_TURNS},
    })
    prompt: dict[str, Any] | None = Field(default=None)
    tool_ids: list[str] = Field(default_factory=list)
    mcp_bindings: list[dict[str, object]] = Field(default_factory=list)
    skill_ids: list[str] = Field(default_factory=list)

    @field_validator('mcp_bindings')
    @classmethod
    def validate_mcp_bindings(cls, value: list[dict[str, object]]) -> list[dict[str, object]]:
        return normalize_mcp_bindings(value)

    @field_validator('model_parameters')
    @classmethod
    def validate_model_parameters(cls, value: dict[str, Any]) -> dict[str, Any]:
        return {'models': normalize_model_roles(value)}


class AgentUpdateRequest(BaseModel):
    """更新 Agent 请求。"""

    model_config = ConfigDict(extra='forbid', populate_by_name=True)

    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    agent_type: AgentType | None = None
    workspace_enabled: bool | None = None
    model_parameters: dict[str, Any] | None = Field(default=None, alias='model_config')
    agent_config: dict[str, Any] | None = Field(default=None)
    prompt: dict[str, Any] | None = Field(default=None)
    tool_ids: list[str] | None = None
    mcp_bindings: list[dict[str, object]] | None = None
    skill_ids: list[str] | None = None

    @field_validator('mcp_bindings')
    @classmethod
    def validate_mcp_bindings(cls, value: list[dict[str, object]] | None) -> list[dict[str, object]] | None:
        return None if value is None else normalize_mcp_bindings(value)

    @field_validator('model_parameters')
    @classmethod
    def validate_model_parameters(cls, value: dict[str, Any] | None) -> dict[str, Any] | None:
        if value is None:
            return None
        return {'models': normalize_model_roles(value)}


class AgentPublishRequest(BaseModel):
    """Agent 发布请求。"""

    model_config = ConfigDict(extra='forbid')

    release_note: str | None = Field(default=None, max_length=500)


class AgentVersionResponse(BaseModel):
    """Agent 发布版本响应。"""

    version_id: str
    agent_id: str
    version: int
    snapshot: dict[str, Any]
    release_note: str | None = None
    published_by: str
    published_at: int


class AgentRollbackRequest(BaseModel):
    """Agent 草稿回滚请求。"""

    model_config = ConfigDict(extra='forbid')

    version_id: str = Field(min_length=1, max_length=32)


def published_to_response(version: Any) -> AgentVersionResponse:
    """将发布版本 ORM 转为公开响应。"""
    return AgentVersionResponse(
        version_id=version.version_id,
        agent_id=version.agent_id,
        version=version.version,
        snapshot=version.snapshot or {},
        release_note=version.release_note,
        published_by=version.published_by,
        published_at=version.published_at,
    )


class AgentResponse(BaseModel):
    """Agent 编辑态响应。"""

    model_config = ConfigDict(populate_by_name=True)

    agent_id: str
    owner_id: str
    name: str
    description: str | None
    status: AgentStatus
    enabled: bool
    workspace_enabled: bool
    published_version: str | None
    published_name: str | None
    published_version_number: int | None
    agent_type: AgentType
    model_parameters: dict[str, Any] = Field(alias='model_config')
    agent_config: dict[str, Any]
    prompt: dict[str, Any]
    tool_ids: list[str]
    mcp_bindings: list[dict[str, object]]
    skill_ids: list[str]
    created_at: int
    updated_at: int


class RecentAgentResponse(BaseModel):
    """总览页最近 Agent 条目。"""

    agent_id: str
    name: str
    description: str | None
    status: str
    enabled: bool
    published_version: str | None
    updated_at: int
    turn_count: int


class DashboardStatsResponse(BaseModel):
    """总览页统计数据。"""

    agent_total: int
    agent_running: int
    agent_enabled: int
    enabled_percent: int
    turn_total: int
    status_counts: dict[str, int]
    recent_agents: list[RecentAgentResponse]


def dashboard_stats_to_response(stats: DashboardStats) -> DashboardStatsResponse:
    """将领域统计结果转为响应模型。"""
    return DashboardStatsResponse(
        agent_total=stats.agent_total,
        agent_running=stats.agent_running,
        agent_enabled=stats.agent_enabled,
        enabled_percent=stats.enabled_percent,
        turn_total=stats.turn_total,
        status_counts=stats.status_counts,
        recent_agents=[
            RecentAgentResponse(
                agent_id=agent.agent_id,
                name=agent.name,
                description=agent.description,
                status=agent.status,
                enabled=agent.enabled,
                published_version=agent.published_version,
                updated_at=agent.updated_at,
                turn_count=agent.turn_count,
            )
            for agent in stats.recent_agents
        ],
    )


def agent_to_response(agent: Any) -> AgentResponse:
    """将 Agent ORM 转为公开响应。"""
    return AgentResponse(
        agent_id=agent.agent_id,
        owner_id=agent.owner_id,
        name=agent.name,
        description=agent.description,
        status=agent.status,
        enabled=bool(agent.enabled),
        workspace_enabled=bool(
            1 if getattr(agent, 'workspace_enabled', None) is None else agent.workspace_enabled
        ),
        published_version=agent.published_version,
        published_name=(
            (getattr(agent, '_published_version_record', None).snapshot or {}).get('name')
            if getattr(agent, '_published_version_record', None) is not None
            else None
        ),
        published_version_number=(
            getattr(agent, '_published_version_record', None).version
            if getattr(agent, '_published_version_record', None) is not None
            else None
        ),
        agent_type=agent.agent_type,
        model_config=agent.model_config or {},
        agent_config=agent.agent_config or {},
        prompt=agent.prompt or {'system': None, 'developer': None},
        tool_ids=agent.tool_ids or [],
        mcp_bindings=agent_mcp_bindings(agent),
        skill_ids=agent.skill_ids or [],
        created_at=agent.created_at,
        updated_at=agent.updated_at,
    )
