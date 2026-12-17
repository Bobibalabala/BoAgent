"""装配 runtime spec 对应的 Model 和 AgentRuntime。"""

import logging
from collections.abc import Mapping
from typing import Any

from boagent.builtin_tools.registry import get_builtin_tool_class
from boagent.builtin_tools.registry import initialize_builtin_registry
from boagent.core.aicore.agent import get_creator
from boagent.core.aicore.media.image.factory import create_image_provider
from boagent.core.aicore.media.image.types import ImageProvider
from boagent.core.aicore.model import ModelConfig
from boagent.core.aicore.model import ThinkingConfig
from boagent.core.aicore.model import create as create_model
from boagent.core.aicore.mcp import MCPConfig
from boagent.core.aicore.mcp import MCPConnectionError
from boagent.core.aicore.mcp import MCPError
from boagent.core.aicore.mcp import MCPFactory
from boagent.core.aicore.mcp import MCPResourceError
from boagent.core.aicore.mcp import MCPRuntime
from boagent.core.aicore.mcp import MCPTransport
from boagent.core.aicore.tool import HttpApiToolConfig
from boagent.core.aicore.tool import create_builtin_tool
from boagent.core.aicore.tool import create_http_tool
from boagent.core.aicore.tool import to_langchain_tool
from boagent.core.aicore.workspace import WorkspaceRuntime
from boagent.core.security.crypto import decrypt
from boagent.modules.execution.application.image_generation import ImageEditingContext
from boagent.modules.execution.application.image_generation import ImageGenerationContext
from boagent.modules.execution.application.image_generation import ScopedImageEditingTool
from boagent.modules.execution.application.image_generation import ScopedImageGenerationTool
from boagent.modules.execution.domain.errors import RuntimeConfigurationError
from boagent.modules.execution.domain.errors import UnsupportedResourceError
from boagent.modules.execution.domain.runtime import AgentAssembly


logger = logging.getLogger(__name__)
_IMAGE_GENERATION_DEFAULT_TIMEOUT = 120.0


def _image_generation_timeout(value: Any) -> float:
    """解析生图角色超时，缺省值覆盖慢速图片生成接口。"""
    if not isinstance(value, Mapping):
        return _IMAGE_GENERATION_DEFAULT_TIMEOUT
    timeout = value.get('timeout')
    if isinstance(timeout, (int, float)) and not isinstance(timeout, bool) and timeout > 0:
        return float(timeout)
    return _IMAGE_GENERATION_DEFAULT_TIMEOUT


def _is_secret_header(key: str) -> bool:
    return key.lower().replace('-', '_') in {
        'authorization', 'proxy_authorization', 'api_key', 'x_api_key',
        'token', 'access_token', 'secret', 'password',
    }


class AgentAssembler:
    """将已加载的 runtime spec 转换为可执行 AgentRuntime。"""

    def __init__(
        self,
        *,
        model_creator: Any = create_model,
        agent_creator_resolver: Any = get_creator,
        decryptor: Any = decrypt,
    ) -> None:
        """设置可替换的 AICore 工厂和凭据解密器。"""
        self._model_creator = model_creator
        self._agent_creator_resolver = agent_creator_resolver
        self._decryptor = decryptor

    def assemble(
        self,
        spec: Mapping[str, Any],
        *,
        extra_tools: list[Any] | None = None,
        workspace: WorkspaceRuntime | None = None,
        image_generation_context: ImageGenerationContext | None = None,
        image_editing_context: ImageEditingContext | None = None,
    ) -> AgentAssembly:
        """创建 chat 模型并由 AICore Creator 创建 AgentRuntime。"""
        agent_info = spec['agent_info']
        model_spec = spec['model']
        if not isinstance(agent_info.get('agent_id'), str):
            raise RuntimeConfigurationError('agent_id is required')
        agent_type = agent_info.get('agent_type')
        if not isinstance(agent_type, str) or not agent_type.strip():
            raise RuntimeConfigurationError('agent_type is required')
        if model_spec.get('model_kind') != 'chat':
            raise RuntimeConfigurationError('agent runtime requires a chat model')
        if spec.get('skills') and workspace is None:
            raise RuntimeConfigurationError('bound Skills require a materialized workspace')

        provider = model_spec.get('provider')
        model_name = model_spec.get('primary_model')
        if not isinstance(provider, str) or not isinstance(model_name, str):
            raise RuntimeConfigurationError('runtime model is required')
        ciphertext = model_spec.get('api_key')
        try:
            credential = self._decryptor(ciphertext) if ciphertext else None
        except Exception as exc:
            raise RuntimeConfigurationError('runtime model credential is invalid') from exc
        options = model_spec.get('config') or {}
        if not isinstance(options, Mapping):
            raise RuntimeConfigurationError('model config must be an object')
        model_config = self._model_config(
            provider=provider,
            model_name=model_name,
            model_kind=model_spec['model_kind'],
            base_url=model_spec.get('base_url'),
            credential=credential,
            options=options,
        )
        try:
            model = self._model_creator(model_config)
            tools = self._create_tools(spec.get('tools') or [])
            close_callbacks: list[Any] = []
            if image_generation_context is not None or image_editing_context is not None:
                image_tools, image_close_callbacks = self._create_image_generation_tools(
                    spec,
                    image_generation_context,
                    image_editing_context,
                )
                tools.extend(image_tools)
                close_callbacks.extend(image_close_callbacks)
            if extra_tools:
                tools.extend(extra_tools)
            creator = self._agent_creator_resolver(agent_type.strip())
            creator_options = {'workspace': workspace} if workspace is not None else {}
            runtime = creator(model=model, tools=tools, **creator_options)
        except RuntimeConfigurationError:
            raise
        except Exception as exc:
            raise RuntimeConfigurationError('failed to initialize Agent runtime') from exc
        return AgentAssembly(
            agent_id=agent_info['agent_id'],
            agent_type=agent_type.strip(),
            version=str(agent_info.get('version', 'draft')),
            model=model,
            runtime=runtime,
            workspace=workspace,
            close_callbacks=tuple(close_callbacks),
        )

    async def aassemble(
        self,
        spec: Mapping[str, Any],
        *,
        workspace: WorkspaceRuntime | None = None,
        image_generation_context: ImageGenerationContext | None = None,
        image_editing_context: ImageEditingContext | None = None,
    ) -> AgentAssembly:
        """异步装配 MCP 工具并创建 Agent Runtime。"""
        mcps = spec.get('mcps') or []
        if not isinstance(mcps, list):
            raise UnsupportedResourceError('mcp spec must be an array')
        if spec.get('skills') and workspace is None:
            raise RuntimeConfigurationError('bound Skills require a materialized workspace')
        if not mcps:
            return self.assemble(
                spec,
                workspace=workspace,
                image_generation_context=image_generation_context,
                image_editing_context=image_editing_context,
            )
        runtimes: list[MCPRuntime] = []
        try:
            mcp_tools: list[Any] = []
            for mcp_spec in mcps:
                if not isinstance(mcp_spec, Mapping):
                    raise UnsupportedResourceError('mcp spec must be an object')
                config = self._mcp_config(mcp_spec)
                allowed = mcp_spec.get('allowed_tools', ['*'])
                runtime: MCPRuntime | None = None
                try:
                    runtime = MCPFactory().create(
                        config,
                        auth=self._mcp_auth(mcp_spec),
                    )
                    tools = await runtime.aget_tools(allowed_tools=allowed)
                except MCPConnectionError as exc:
                    logger.warning(
                        'MCP %r is unavailable; skipping its tools (%s)',
                        config.mcp_id,
                        type(exc).__name__,
                    )
                    if runtime is not None:
                        try:
                            await runtime.aclose()
                        except MCPResourceError as close_exc:
                            logger.warning(
                                'Failed to close unavailable MCP %r (%s)',
                                config.mcp_id,
                                type(close_exc).__name__,
                            )
                    continue
                except MCPError:
                    if runtime is not None:
                        await runtime.aclose()
                    raise
                runtimes.append(runtime)
                mcp_tools.extend(tools)
            plain_spec = dict(spec)
            plain_spec['mcps'] = []
            assembly = self.assemble(
                plain_spec,
                extra_tools=mcp_tools,
                workspace=workspace,
                image_generation_context=image_generation_context,
                image_editing_context=image_editing_context,
            )
            return AgentAssembly(
                agent_id=assembly.agent_id,
                agent_type=assembly.agent_type,
                version=assembly.version,
                model=assembly.model,
                runtime=assembly.runtime,
                mcp_runtimes=tuple(runtimes),
                workspace=workspace,
            )
        except (RuntimeConfigurationError, UnsupportedResourceError):
            for runtime in reversed(runtimes):
                await runtime.aclose()
            raise
        except MCPError as exc:
            for runtime in reversed(runtimes):
                await runtime.aclose()
            raise RuntimeConfigurationError('MCP runtime assembly failed') from exc
        except Exception as exc:
            for runtime in reversed(runtimes):
                await runtime.aclose()
            raise RuntimeConfigurationError('MCP runtime assembly failed') from exc

    def _mcp_config(self, value: Mapping[str, Any]) -> MCPConfig:
        config = value.get('config')
        source = dict(config) if isinstance(config, Mapping) else dict(value)
        try:
            headers = {
                key: self._decryptor(item)
                if self._is_secret_key(key) and isinstance(item, str)
                else item
                for key, item in dict(source.get('headers') or {}).items()
            }
            return MCPConfig(
                mcp_id=str(value['mcp_id']),
                transport=MCPTransport(source['transport']),
                tool_namespace=str(source.get('tool_namespace') or '') or None,
                url=source.get('url'),
                command=source.get('command'),
                args=tuple(source.get('args') or ()),
                env=dict(source.get('env') or {}),
                cwd=source.get('cwd'),
                headers=headers,
                timeout=source.get('timeout'),
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise RuntimeConfigurationError('invalid MCP runtime configuration') from exc

    @staticmethod
    def _is_secret_key(key: str) -> bool:
        return key.lower().replace('-', '_') in {
            'authorization',
            'proxy_authorization',
            'api_key',
            'x_api_key',
            'token',
            'access_token',
            'secret',
            'password',
        }

    def _mcp_auth(self, value: Mapping[str, Any]) -> str | None:
        """从 spec 的加密直接凭据还原 MCP 执行期认证。

        只接受 ``config.auth_config`` 中的 Fernet 加密直接凭据
        （token/api_key/secret/password 之一）；引用名（*_ref）形态不解析，
        遇到时抛稳定配置错误，引导重新配置为加密直接凭据。
        """
        config = value.get('config')
        if not isinstance(config, Mapping):
            return None
        auth_config = config.get('auth_config')
        if not isinstance(auth_config, Mapping) or not auth_config:
            return None
        for key in ('token', 'api_key', 'secret', 'password'):
            credential = auth_config.get(key)
            if isinstance(credential, str) and credential:
                try:
                    return self._decryptor(credential)
                except Exception as exc:
                    raise RuntimeConfigurationError(
                        'MCP runtime credential is invalid'
                    ) from exc
        if auth_config.get('token_ref') or auth_config.get('api_key_ref'):
            raise RuntimeConfigurationError(
                'MCP credential reference form is unsupported; '
                'reconfigure the MCP with an encrypted direct credential'
            )
        return None

    @staticmethod
    def _create_image_generation_tools(
        spec: Mapping[str, Any],
        context: ImageGenerationContext | None,
        editing_context: ImageEditingContext | None = None,
    ) -> tuple[list[Any], list[Any]]:
        """按 runtime spec 的 image_generation 角色创建内置工具。"""
        roles = (spec.get('model', {}) or {}).get('roles', {})
        generation_role = roles.get('image_generation') if isinstance(roles, Mapping) else None
        editing_role = roles.get('image_editing') if isinstance(roles, Mapping) else None
        tools: list[Any] = []
        close_callbacks: list[Any] = []
        if isinstance(generation_role, Mapping):
            if context is None:
                raise RuntimeConfigurationError('image generation context is unavailable')
            adapter = AgentAssembler._create_image_adapter(
                generation_role,
                error_prefix='image generation',
            )
            tools.append(to_langchain_tool(ScopedImageGenerationTool(
                adapter=adapter,
                storage=context.storage,
                owner_id=context.owner_id,
                agent_id=context.agent_id,
                register_asset=context.register_asset,
            )))
            close_callbacks.append(adapter.aclose)
        if editing_context is not None and isinstance(editing_role, Mapping):
            editing_adapter = AgentAssembler._create_image_adapter(
                editing_role,
                error_prefix='image editing',
            )
            tools.append(to_langchain_tool(ScopedImageEditingTool(
                adapter=editing_adapter,
                context=editing_context,
            )))
            close_callbacks.append(editing_adapter.aclose)
        return tools, close_callbacks

    @staticmethod
    def _create_image_adapter(
        role: Mapping[str, Any],
        *,
        error_prefix: str,
    ) -> ImageProvider:
        """从模型管理解析出的 role 配置创建 AICore image provider。"""
        provider = role.get('provider')
        model_name = role.get('model_name')
        credential = role.get('api_key')
        base_url = role.get('base_url')
        if not isinstance(provider, str) or not isinstance(model_name, str) or not model_name:
            raise RuntimeConfigurationError(f'{error_prefix} model configuration is invalid')
        if credential is not None and not isinstance(credential, str):
            raise RuntimeConfigurationError(f'{error_prefix} credential is invalid')
        if base_url is not None and not isinstance(base_url, str):
            raise RuntimeConfigurationError(f'{error_prefix} base URL is invalid')
        try:
            decrypted_credential = decrypt(credential) if credential else None
            return create_image_provider(
                provider=provider,
                model_name=model_name,
                api_key=decrypted_credential,
                base_url=base_url or None,
                timeout=_image_generation_timeout(role.get('config')),
            )
        except Exception as exc:
            raise RuntimeConfigurationError(
                f'{error_prefix} provider configuration is invalid'
            ) from exc

    @staticmethod
    def _create_tools(tool_specs: list[Any]) -> list[Any]:
        """按工具类型创建本次 Agent 装配使用的 LangChain 工具。"""
        tools: list[Any] = []
        initialize_builtin_registry()
        for tool_spec in tool_specs:
            if not isinstance(tool_spec, Mapping):
                raise UnsupportedResourceError('tool spec must be an object')
            tool_type = tool_spec.get('tool_type')
            tool_id = tool_spec.get('tool_id')
            if not isinstance(tool_type, str) or not isinstance(tool_id, str):
                raise UnsupportedResourceError('tool type and id are required')
            if tool_type == 'builtin':
                tool_class = get_builtin_tool_class(tool_id)
                if tool_class is None:
                    raise RuntimeConfigurationError('builtin tool is unavailable')
                tools.append(to_langchain_tool(create_builtin_tool(tool_class)))
                continue
            if tool_type == 'http':
                try:
                    config = HttpApiToolConfig(
                        tool_id=tool_id,
                        name=tool_spec['name'],
                        description=tool_spec['description'],
                        parameters=tool_spec.get('parameters', []),
                        input_schema=tool_spec['input_schema'],
                        url=tool_spec['config']['url'],
                        method=tool_spec['config'].get('method', 'GET'),
                        parameter_mapping=tool_spec['config'].get(
                            'parameter_mapping',
                        ),
                        headers=tool_spec['config'].get('headers'),
                        response_mode=tool_spec['config'].get('response_mode', 'auto'),
                        timeout=tool_spec['config'].get('timeout', 30),
                    )
                    tools.append(to_langchain_tool(create_http_tool(config)))
                except (KeyError, TypeError, ValueError) as exc:
                    raise UnsupportedResourceError('invalid HTTP tool spec') from exc
                continue
            raise UnsupportedResourceError('unsupported tool type')
        return tools

    @staticmethod
    def _model_config(
        *,
        provider: str,
        model_name: str,
        model_kind: str,
        base_url: str | None,
        credential: str | None,
        options: Mapping[str, Any],
    ) -> ModelConfig:
        allowed = {
            'temperature',
            'max_tokens',
            'top_p',
            'timeout',
            'retry_policy',
            'thinking',
        }
        unknown = options.keys() - allowed
        if unknown:
            raise RuntimeConfigurationError('model config contains unsupported options')
        thinking = options.get('thinking')
        if isinstance(thinking, Mapping):
            thinking = ThinkingConfig(**thinking)
        elif thinking is None:
            thinking = ThinkingConfig(enabled=False)
        else:
            raise RuntimeConfigurationError('thinking config must be an object')
        return ModelConfig(
            provider=provider,
            model_kind=model_kind,
            model_name=model_name,
            credential=credential,
            base_url=base_url,
            temperature=options.get('temperature'),
            max_tokens=options.get('max_tokens'),
            top_p=options.get('top_p'),
            timeout=options.get('timeout'),
            retry_policy=options.get('retry_policy') or {},
            thinking=thinking,
        )
