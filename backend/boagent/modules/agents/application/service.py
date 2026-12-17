"""Agent 编辑态管理应用服务。"""

from collections.abc import Mapping
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from boagent.core.common.clock import now_ms
from boagent.core.common.ids import new_id
from boagent.core.http.exceptions import ConflictError
from boagent.core.http.exceptions import NotFoundError
from boagent.core.aicore.mcp import MCPConfig
from boagent.core.aicore.mcp import MCPFactory
from boagent.core.aicore.mcp import MCPTransport
from boagent.core.aicore.mcp import MCPError
from boagent.core.security.crypto import decrypt
from boagent.modules.agents.infrastructure.published_orm import AgentPublishedORM
from boagent.modules.agents.infrastructure.published_repo import AgentPublishedRepository
from boagent.modules.agents.domain.config import normalize_agent_config
from boagent.modules.agents.domain.dashboard import DashboardStats
from boagent.modules.agents.domain.dashboard import RecentAgentStat
from boagent.modules.agents.domain.dashboard import enabled_percent as calculate_enabled_percent
from boagent.modules.agents.domain.dashboard import normalize_status_counts
from boagent.modules.agents.domain.mcp import agent_mcp_bindings
from boagent.modules.agents.domain.mcp import normalize_mcp_bindings
from boagent.modules.agents.domain.model_roles import normalize_model_roles
from boagent.modules.agents.infrastructure.orm import AgentORM
from boagent.modules.agents.infrastructure.repo import AgentRepository
from boagent.modules.agents.infrastructure.spec_storage import AgentSpecStorage
from boagent.modules.models.infrastructure.orm import ModelORM
from boagent.modules.models.infrastructure.repo import ModelRepository
from boagent.modules.mcp.application.service import MCPService
from boagent.modules.mcp.infrastructure.repo import MCPRepository
from boagent.modules.shared import PublicSessionsCapability
from boagent.modules.shared import PublicSkillsCapability
from boagent.modules.tools.infrastructure.repo import ToolRepository

_AGENT_NOT_FOUND = 40410

RECENT_AGENT_LIMIT = 5


class AgentService:
    """编排 Agent 编辑态配置管理用例。"""

    def __init__(
        self,
        session: AsyncSession,
        spec_storage: AgentSpecStorage | None = None,
    ) -> None:
        self._session = session
        self._agents = AgentRepository(session)
        self._published = AgentPublishedRepository(session)
        self._tools = ToolRepository(session)
        self._mcps = MCPRepository(session)
        self._mcp_service = MCPService(session)
        self._spec_storage = spec_storage or AgentSpecStorage()

    async def aget(
        self,
        agent_id: str,
        *,
        actor_id: str,
        is_admin: bool = False,
    ) -> AgentORM:
        """按权限获取未删除 Agent。"""
        agent = await self._agents.aget_visible(
            agent_id,
            owner_id=None if is_admin else actor_id,
        )
        if agent is None:
            raise NotFoundError('agent not found', code=_AGENT_NOT_FOUND)
        await self._attach_published_version(agent)
        return agent

    async def _attach_published_version(self, agent: AgentORM) -> None:
        """为编辑态 Agent 附加当前发布版本元数据供响应层展示。"""
        if not agent.published_version:
            setattr(agent, '_published_version_record', None)
            return
        published = await self._published.aget_by_id(agent.published_version)
        if published is None:
            published = await self._published.aget_latest_for_agent(agent.agent_id)
        setattr(agent, '_published_version_record', published)

    async def alist(
        self,
        *,
        actor_id: str,
        is_admin: bool = False,
        keyword: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[AgentORM], int]:
        """分页查询当前用户可管理的 Agent。"""
        agents, total = await self._agents.alist_page(
            owner_id=None if is_admin else actor_id,
            keyword=keyword,
            page=page,
            page_size=page_size,
        )
        for agent in agents:
            await self._attach_published_version(agent)
        return agents, total

    async def aget_dashboard_stats(
        self,
        *,
        actor_id: str,
        is_admin: bool = False,
    ) -> DashboardStats:
        """聚合总览页统计数据。

        全部数字都是当前用户权限范围内的全量值，不依赖列表分页。Turn 统计
        走 sessions 模块的公开端口，不直接查 ``boagent_turns``。
        """
        owner_id = None if is_admin else actor_id
        counts = await self._agents.acount_stats(owner_id=owner_id)
        status_counts = await self._agents.acount_by_status(owner_id=owner_id)
        recent = await self._agents.alist_recent(owner_id=owner_id, limit=RECENT_AGENT_LIMIT)

        if counts.total == 0:
            turn_total = 0
            turn_counts: dict[str, int] = {}
        else:
            visible_ids = await self._agents.alist_visible_ids(owner_id=owner_id)
            turn_total = await PublicSessionsCapability.count_turns(self._session, agent_ids=visible_ids)
            turn_counts = await PublicSessionsCapability.count_turns_by_agent(
                self._session,
                agent_ids=[agent.agent_id for agent in recent],
            )

        return DashboardStats(
            agent_total=counts.total,
            agent_running=counts.running,
            agent_enabled=counts.enabled,
            enabled_percent=calculate_enabled_percent(counts.enabled, counts.total),
            turn_total=turn_total,
            status_counts=normalize_status_counts(status_counts),
            recent_agents=[
                RecentAgentStat(
                    agent_id=agent.agent_id,
                    name=agent.name,
                    description=agent.description,
                    status=agent.status,
                    enabled=bool(agent.enabled),
                    published_version=agent.published_version,
                    updated_at=agent.updated_at,
                    turn_count=turn_counts.get(agent.agent_id, 0),
                )
                for agent in recent
            ],
        )

    async def acreate(
        self,
        *,
        actor_id: str,
        name: str,
        description: str | None,
        agent_type: str,
        model_config: Mapping[str, Any],
        agent_config: Mapping[str, Any],
        prompt: Mapping[str, Any],
        tool_ids: list[str],
        mcp_bindings: list[dict[str, Any]],
        skill_ids: list[str] | None = None,
        workspace_enabled: bool = True,
    ) -> AgentORM:
        """创建当前用户拥有的草稿 Agent。"""
        normalized_bindings = normalize_mcp_bindings(mcp_bindings)
        await self._validate_mcp_bindings(normalized_bindings)
        tools = await self._tool_snapshots(list(tool_ids))
        skills = await PublicSkillsCapability.alist_metadata(self._agents.session, list(skill_ids or []))
        timestamp = now_ms()
        agent = AgentORM(
            agent_id=new_id('agent'),
            owner_id=actor_id,
            name=name.strip(),
            description=description.strip() if description else None,
            status='draft',
            enabled=1,
            workspace_enabled=int(workspace_enabled),
            agent_type=agent_type,
            model_config={'models': normalize_model_roles(model_config)},
            agent_config=normalize_agent_config(agent_config),
            prompt=dict(prompt or {'system': None, 'developer': None}),
            tool_ids=list(tool_ids),
            mcp_bindings=normalized_bindings,
            skill_ids=list(skill_ids or []),
            created_at=timestamp,
            updated_at=timestamp,
        )
        await self._agents.asave(agent)
        role_models = await self._load_model_roles(
            normalize_model_roles(agent.model_config),
        )
        mcps = await self._mcp_snapshots(normalized_bindings)
        self._spec_storage.save(
            agent,
            None,
            tools=tools,
            mcps=mcps,
            skills=skills,
            model_roles=role_models,
        )
        return agent

    async def aupdate(
        self,
        agent_id: str,
        *,
        actor_id: str,
        is_admin: bool = False,
        changes: Mapping[str, Any],
    ) -> AgentORM:
        """更新 Agent 编辑态字段并重置为草稿。"""
        agent = await self.aget(agent_id, actor_id=actor_id, is_admin=is_admin)
        candidate_tool_ids = list(changes.get('tool_ids', agent.tool_ids or []))
        if 'mcp_bindings' in changes:
            normalized_bindings = normalize_mcp_bindings(changes['mcp_bindings'])
        else:
            normalized_bindings = agent_mcp_bindings(agent)
        await self._validate_mcp_bindings(normalized_bindings)
        tools = await self._tool_snapshots(candidate_tool_ids)
        for field in (
            'name',
            'description',
            'agent_type',
            'workspace_enabled',
            'model_config',
            'agent_config',
            'prompt',
            'tool_ids',
            'mcp_bindings',
            'skill_ids',
        ):
            if field not in changes:
                continue
            value = changes[field]
            if field in {'model_config', 'agent_config'}:
                value = (
                    normalize_agent_config(value)
                    if field == 'agent_config'
                    else {'models': normalize_model_roles(value)}
                )
            elif field == 'prompt':
                value = dict(value or {'system': None, 'developer': None})
            elif field == 'mcp_bindings':
                value = normalized_bindings
            elif field in {'tool_ids', 'skill_ids'}:
                value = list(value)
            elif field == 'name':
                value = value.strip()
            elif field == 'workspace_enabled':
                value = int(bool(value))
            elif field == 'description' and value:
                value = value.strip()
            setattr(agent, field, value)
        agent.mcp_bindings = normalized_bindings
        agent.status = 'draft'
        agent.updated_at = now_ms()
        model_roles = normalize_model_roles(agent.model_config)
        role_models = await self._load_model_roles(model_roles)
        mcps = await self._mcp_snapshots(normalized_bindings)
        skills = await PublicSkillsCapability.alist_metadata(
            self._agents.session,
            list(agent.skill_ids or []),
        )
        self._spec_storage.save(
            agent,
            None,
            tools=tools,
            mcps=mcps,
            skills=skills,
            model_roles=role_models,
        )
        return agent

    async def aarchive(
        self,
        agent_id: str,
        *,
        actor_id: str,
        is_admin: bool = False,
    ) -> AgentORM:
        """归档 Agent。"""
        agent = await self.aget(agent_id, actor_id=actor_id, is_admin=is_admin)
        agent.status = 'archived'
        agent.updated_at = now_ms()
        await self._agents.asave(agent)
        self._spec_storage.delete(agent.agent_id)
        return agent

    async def aset_enabled(
        self,
        agent_id: str,
        enabled: bool,
        *,
        actor_id: str,
        is_admin: bool = False,
    ) -> AgentORM:
        """切换 Agent 可用状态。"""
        agent = await self.aget(agent_id, actor_id=actor_id, is_admin=is_admin)
        agent.enabled = int(enabled)
        agent.updated_at = now_ms()
        return agent

    async def asoft_delete(
        self,
        agent_id: str,
        *,
        actor_id: str,
        is_admin: bool = False,
    ) -> AgentORM:
        """软删除 Agent。"""
        agent = await self.aget(agent_id, actor_id=actor_id, is_admin=is_admin)
        timestamp = now_ms()
        agent.deleted_at = timestamp
        agent.enabled = 0
        agent.updated_at = timestamp
        self._spec_storage.delete(agent.agent_id)
        return agent

    async def aduplicate(
        self,
        agent_id: str,
        *,
        actor_id: str,
        is_admin: bool = False,
    ) -> AgentORM:
        """复制 Agent 编辑态配置为当前用户的草稿。"""
        source = await self.aget(agent_id, actor_id=actor_id, is_admin=is_admin)
        copied_tool_ids = list(source.tool_ids or [])
        tools = await self._tool_snapshots(copied_tool_ids)
        skills = await PublicSkillsCapability.alist_metadata(
            self._agents.session,
            list(source.skill_ids or []),
        )
        timestamp = now_ms()
        copied = AgentORM(
            agent_id=new_id('agent'),
            owner_id=actor_id,
            name=f'{source.name}-复制版',
            description=source.description,
            status='draft',
            enabled=1,
            workspace_enabled=int(getattr(source, 'workspace_enabled', 1)),
            agent_type=source.agent_type,
            model_config=dict(source.model_config or {}),
            agent_config=normalize_agent_config(source.agent_config or {}),
            prompt=dict(source.prompt or {}),
            tool_ids=list(source.tool_ids or []),
            mcp_bindings=agent_mcp_bindings(source),
            skill_ids=list(source.skill_ids or []),
            created_at=timestamp,
            updated_at=timestamp,
        )
        await self._agents.asave(copied)
        role_models = await self._load_model_roles(normalize_model_roles(copied.model_config))
        copied_bindings = agent_mcp_bindings(source)
        mcps = await self._mcp_snapshots(copied_bindings)
        self._spec_storage.save(copied, None, tools=tools, mcps=mcps, model_roles=role_models)
        return copied

    async def adiscover_mcp(
        self,
        agent_id: str,
        mcp_id: str,
        *,
        actor_id: str,
        is_admin: bool = False,
    ):
        """检查 Agent 操作权限后实时发现 MCP 工具。"""
        await self.aget(agent_id, actor_id=actor_id, is_admin=is_admin)
        return await self._mcp_service.adiscover(mcp_id)

    async def _snapshot_mcp_bindings(
        self,
        agent: AgentORM,
    ) -> list[dict[str, Any]]:
        """为启动重建生成 Agent 当前 MCP 绑定的完整连接快照。"""
        bindings = agent_mcp_bindings(agent)
        if not bindings:
            return []
        return await self._mcp_snapshots(bindings)

    async def _validate_mcp_bindings(
        self,
        bindings: list[dict[str, object]],
    ) -> None:
        """校验 MCP 绑定引用存在、启用且 namespace 合法。"""
        namespaces: set[str] = set()
        for binding in bindings:
            mcp_id = str(binding['mcp_id'])
            mcp = await self._mcps.aget_by_mcp_id(mcp_id)
            if mcp is None or mcp.deleted_at is not None:
                raise NotFoundError('mcp not found', code=40430)
            if not mcp.enabled:
                raise ConflictError('mcp is disabled', code=40930)
            if mcp.tool_namespace in namespaces:
                raise ConflictError('duplicate mcp tool namespace', code=40934)
            namespaces.add(mcp.tool_namespace)

    async def _validate_mcp_discovery(
        self,
        mcp_snapshots: list[dict[str, Any]],
    ) -> None:
        """发布前真 discovery 校验白名单工具存在且暴露名跨 MCP 不冲突。

        对每个 MCP 快照建短生命周期 MCPRuntime，发现当前工具目录，
        校验具体白名单工具名仍存在；同时收集所有
        ``{tool_namespace}_{原名}`` 暴露名，跨 MCP 检测重复。
        校验失败抛稳定业务错误，不改 published_version 或 published spec。
        """
        exposed: set[str] = set()
        runtimes: list[Any] = []
        try:
            for snapshot in mcp_snapshots:
                config = _mcp_config_from_snapshot(snapshot)
                auth = _decrypt_mcp_auth(snapshot)
                runtime = MCPFactory().create(config, auth=auth)
                runtimes.append(runtime)
                catalog = await runtime.aget_tool_catalog()
                advertised = {descriptor.name for descriptor in catalog}
                allowed_tools = list(snapshot.get('allowed_tools') or [])
                if allowed_tools != ['*']:
                    missing = [
                        name
                        for name in allowed_tools
                        if name not in advertised
                    ]
                    if missing:
                        raise ConflictError(
                            'MCP tool selection is stale',
                            code=40934,
                        )
                namespace = config.tool_namespace or ''
                for name in allowed_tools:
                    exposed_name = (
                        f'{namespace}_{name}' if namespace else name
                    )
                    if exposed_name in exposed:
                        raise ConflictError(
                            'duplicate mcp exposed tool name',
                            code=40934,
                        )
                    exposed.add(exposed_name)
        except (ConflictError, NotFoundError):
            raise
        except MCPError as exc:
            raise ConflictError(
                'MCP discovery validation failed', code=40934
            ) from exc
        except Exception as exc:
            raise ConflictError(
                'MCP discovery validation failed', code=40934
            ) from exc
        finally:
            for runtime in reversed(runtimes):
                try:
                    await runtime.aclose()
                except Exception:
                    pass

    async def _mcp_snapshots(
        self,
        bindings: list[dict[str, object]],
    ) -> list[dict[str, Any]]:
        """生成自包含 MCP 连接快照，凭据只保留加密直接密文。

        ``boagent_mcps`` 入库时已对 token/api_key/secret/password 加密；
        这里直接复制密文，不在快照里产出明文或 ``auth_ref`` 引用名。
        若发现引用名形态（``token_ref``/``api_key_ref``），明确报错，
        引导重新配置为加密直接凭据（D6）。
        """
        snapshots: list[dict[str, Any]] = []
        for binding in bindings:
            mcp = await self._mcps.aget_by_mcp_id(str(binding['mcp_id']))
            if mcp is None:
                raise NotFoundError('mcp not found', code=40430)
            auth = dict(mcp.auth_config or {})
            if auth.get('token_ref') or auth.get('api_key_ref'):
                raise ConflictError(
                    'MCP credential reference form is unsupported; '
                    'reconfigure the MCP with an encrypted direct credential',
                    code=40930,
                )
            snapshot = {
                'mcp_id': mcp.mcp_id,
                'allowed_tools': list(binding['allowed_tools']),
                'config': {
                    'transport': mcp.transport,
                    'tool_namespace': mcp.tool_namespace,
                    'url': mcp.url,
                    'command': mcp.command,
                    'args': list(mcp.args or []),
                    'env': dict(mcp.env or {}),
                    'cwd': mcp.cwd,
                    'headers': dict(mcp.headers or {}),
                    'auth_config': auth,
                    'timeout': mcp.timeout,
                },
            }
            snapshots.append(snapshot)
        return snapshots

    async def _tool_snapshots(
        self,
        tool_ids: list[str],
        *,
        require_available: bool = True,
    ) -> list[dict[str, Any]]:
        """按绑定 ID 顺序生成可供运行时装配的工具快照。"""
        if len(tool_ids) != len(set(tool_ids)):
            raise ConflictError('duplicate selected tool', code=40920)
        records = await self._tools.alist_by_tool_ids(tool_ids)
        records_by_id = {tool.tool_id: tool for tool in records}
        if len(records_by_id) != len(tool_ids):
            raise ConflictError('selected tool does not exist', code=40920)
        snapshots: list[dict[str, Any]] = []
        for tool_id in tool_ids:
            tool = records_by_id[tool_id]
            if require_available and (
                not tool.enabled
                or not tool.implementation_available
                or tool.deleted_at is not None
            ):
                raise ConflictError('selected tool is unavailable', code=40920)
            snapshots.append(self._tool_snapshot(tool))
        return snapshots

    async def apublish(
        self,
        agent_id: str,
        *,
        actor_id: str,
        is_admin: bool = False,
        release_note: str | None = None,
    ) -> AgentPublishedORM:
        """固化 Agent 草稿并物化当前发布 spec。"""
        agent = await self.aget(agent_id, actor_id=actor_id, is_admin=is_admin)
        if agent.status != 'draft':
            raise ConflictError('only draft agents can be published', code=40914)
        normalized_note = release_note.strip() if release_note else None
        if normalized_note == '':
            normalized_note = None
        if normalized_note is not None and len(normalized_note) > 500:
            raise ConflictError('release note is too long', code=40915)
        normalized_bindings = agent_mcp_bindings(agent)
        await self._validate_mcp_bindings(normalized_bindings)
        mcp_snapshots = await self._mcp_snapshots(normalized_bindings)
        await self._validate_mcp_discovery(mcp_snapshots)
        model_roles = normalize_model_roles(agent.model_config)
        role_models = await self._validate_model_roles(model_roles)
        tool_ids = list(agent.tool_ids or [])
        tool_snapshots = await self._tool_snapshots(tool_ids)
        skill_snapshots = await PublicSkillsCapability.alist_metadata(
            self._agents.session,
            list(agent.skill_ids or []),
        )
        snapshot = self._spec_storage.snapshot_from_agent(
            agent,
            tools=tool_snapshots,
            mcps=mcp_snapshots,
            skills=skill_snapshots,
        )
        published = AgentPublishedORM(
            version_id=new_id('agent_version'),
            agent_id=agent.agent_id,
            version=await self._published.aget_max_version(agent.agent_id) + 1,
            snapshot=snapshot,
            release_note=normalized_note,
            published_by=actor_id,
            published_at=now_ms(),
        )
        await self._published.asave(published)
        self._spec_storage.save_published(
            agent.agent_id,
            snapshot,
            None,
            role_models,
        )
        agent.published_version = published.version_id
        agent.status = 'published'
        agent.updated_at = now_ms()
        return published

    async def _load_model_roles(
        self,
        roles: Mapping[str, Mapping[str, Any]],
    ) -> dict[str, ModelORM]:
        """读取已配置的模型角色，不在草稿保存阶段强制可用状态。"""
        models: dict[str, ModelORM] = {}
        for role, role_config in roles.items():
            model = await self._get_model(str(role_config['model_id']))
            if model is not None:
                models[role] = model
        return models

    async def _validate_model_roles(
        self,
        roles: Mapping[str, Mapping[str, Any]],
    ) -> dict[str, ModelORM]:
        """校验 Agent 模型角色的当前状态和已确认能力。"""
        models: dict[str, ModelORM] = {}
        for role, role_config in roles.items():
            model = await self._get_model(str(role_config['model_id']))
            if model is None or model.deleted_at is not None or model.enabled != 1:
                raise ConflictError('configured model is unavailable', code=40910)
            expected_kind = 'chat' if role == 'chat' else 'image'
            actual_kind = (
                'image'
                if model.model_kind in {'image_generation', 'image_editing'}
                else model.model_kind
            )
            if actual_kind != expected_kind:
                raise ConflictError('configured model kind is invalid', code=40910)
            operations = (model.confirmed_capabilities or {}).get('operations', [])
            if role == 'chat':
                has_capability = not operations or any(
                    item.get('name') == 'chat' for item in operations
                )
            else:
                has_capability = any(item.get('name') == role for item in operations)
            if not has_capability:
                raise ConflictError('configured model capability is unconfirmed', code=40910)
            models[role] = model
        if 'chat' not in models:
            raise ConflictError('a enabled chat model is required', code=40910)
        return models

    @staticmethod
    def _tool_snapshot(tool: Any) -> dict[str, Any]:
        """转换工具目录记录为不含秘密的发布快照。"""
        if (
            not tool.enabled
            or not tool.implementation_available
            or tool.deleted_at is not None
        ):
            raise ConflictError('selected tool is unavailable', code=40920)
        config = dict(tool.config or {})
        headers = config.get('headers')
        if isinstance(headers, dict):
            config['headers'] = {
                key: value
                for key, value in headers.items()
                if key.lower() not in {
                    'authorization',
                    'proxy-authorization',
                    'x-api-key',
                    'api-key',
                }
            }
        auth = config.pop('auth', None)
        if isinstance(auth, dict):
            config['auth'] = {
                key: value
                for key, value in auth.items()
                if key.endswith('_ref')
            }
        return {
            'tool_id': tool.tool_id,
            'tool_type': tool.tool_type,
            'version': tool.version,
            'name': tool.name,
            'description': tool.description,
            'input_schema': dict(tool.input_schema or {}),
            'parameters': config.pop('parameters', []),
            'config': config,
        }
        """转换工具目录记录为不含秘密的发布快照。"""
        if (
            not tool.enabled
            or not tool.implementation_available
            or tool.deleted_at is not None
        ):
            raise ConflictError('selected tool is unavailable', code=40920)
        config = dict(tool.config or {})
        headers = config.get('headers')
        if isinstance(headers, dict):
            config['headers'] = {
                key: value
                for key, value in headers.items()
                if key.lower() not in {
                    'authorization',
                    'proxy-authorization',
                    'x-api-key',
                    'api-key',
                }
            }
        auth = config.pop('auth', None)
        if isinstance(auth, dict):
            config['auth'] = {
                key: value
                for key, value in auth.items()
                if key.endswith('_ref')
            }
        return {
            'tool_id': tool.tool_id,
            'tool_type': tool.tool_type,
            'version': tool.version,
            'name': tool.name,
            'description': tool.description,
            'input_schema': dict(tool.input_schema or {}),
            'parameters': config.pop('parameters', []),
            'config': config,
        }

    async def alist_versions(
        self,
        agent_id: str,
        *,
        actor_id: str,
        is_admin: bool = False,
    ) -> list[AgentPublishedORM]:
        """查询 Agent 的发布版本历史。"""
        await self.aget(agent_id, actor_id=actor_id, is_admin=is_admin)
        return await self._published.alist_for_agent(agent_id)

    async def aget_version(
        self,
        agent_id: str,
        version_id: str,
        *,
        actor_id: str,
        is_admin: bool = False,
    ) -> AgentPublishedORM:
        """按 Agent 查询一个发布版本。"""
        await self.aget(agent_id, actor_id=actor_id, is_admin=is_admin)
        version = await self._published.aget_for_agent(agent_id, version_id)
        if version is None:
            raise NotFoundError('agent version not found', code=40411)
        return version

    async def arollback(
        self,
        agent_id: str,
        version_id: str,
        *,
        actor_id: str,
        is_admin: bool = False,
    ) -> AgentORM:
        """将指定发布快照恢复为草稿，不改变线上版本。"""
        agent = await self.aget(agent_id, actor_id=actor_id, is_admin=is_admin)
        version = await self._published.aget_for_agent(agent_id, version_id)
        if version is None:
            raise NotFoundError('agent version not found', code=40411)
        snapshot = version.snapshot or {}
        restored_bindings = normalize_mcp_bindings(
            snapshot.get('mcp_bindings') or []
        )
        for field in (
            'name',
            'description',
            'agent_type',
            'workspace_enabled',
            'model_config',
            'agent_config',
            'prompt',
            'tool_ids',
        ):
            if field in snapshot:
                value = snapshot[field]
                if field in {'model_config', 'agent_config', 'prompt', 'tool_ids'}:
                    value = (
                        normalize_agent_config(value)
                        if field == 'agent_config'
                        else list(value)
                        if field == 'tool_ids'
                        else dict(value or {})
                    )
                elif field == 'workspace_enabled':
                    value = int(bool(value))
                setattr(agent, field, value)
        agent.mcp_bindings = restored_bindings
        agent.status = 'draft'
        agent.updated_at = now_ms()
        role_models = await self._load_model_roles(normalize_model_roles(agent.model_config))
        await self._validate_mcp_bindings(restored_bindings)
        mcps = await self._mcp_snapshots(restored_bindings)
        self._spec_storage.save(
            agent,
            None,
            tools=list(snapshot.get('tools') or []),
            mcps=mcps,
            model_roles=role_models,
        )
        return agent

    async def _get_model(self, model_id: str) -> ModelORM | None:
        """按模型目录 ID 查询模型记录。"""
        return await ModelRepository(self._agents.session).aget_by_model_id(model_id)


def _mcp_config_from_snapshot(snapshot: Mapping[str, Any]) -> MCPConfig:
    """从自包含 MCP 快照构造 MCPConfig，用于发布期 discovery 校验。"""
    config = snapshot.get('config')
    source = dict(config) if isinstance(config, Mapping) else dict(snapshot)
    try:
        return MCPConfig(
            mcp_id=str(snapshot['mcp_id']),
            transport=MCPTransport(source['transport']),
            tool_namespace=str(source.get('tool_namespace') or '') or None,
            url=source.get('url'),
            command=source.get('command'),
            args=tuple(source.get('args') or ()),
            env=dict(source.get('env') or {}),
            cwd=source.get('cwd'),
            headers=dict(source.get('headers') or {}),
            timeout=source.get('timeout'),
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise ConflictError('invalid MCP snapshot configuration', code=40934) from exc


def _decrypt_mcp_auth(snapshot: Mapping[str, Any]) -> str | None:
    """解密 MCP 快照中的加密直接凭据，引用名形态抛稳定错误。"""
    config = snapshot.get('config')
    if not isinstance(config, Mapping):
        return None
    auth_config = config.get('auth_config')
    if not isinstance(auth_config, Mapping) or not auth_config:
        return None
    for key in ('token', 'api_key', 'secret', 'password'):
        credential = auth_config.get(key)
        if isinstance(credential, str) and credential:
            try:
                return decrypt(credential)
            except Exception as exc:
                raise ConflictError(
                    'MCP credential is invalid', code=40934
                ) from exc
    if auth_config.get('token_ref') or auth_config.get('api_key_ref'):
        raise ConflictError(
            'MCP credential reference form is unsupported',
            code=40934,
        )
    return None
