"""装配 runtime spec 对应的 Model 和 AgentRuntime。"""

from collections.abc import Mapping
from typing import Any

from boagent.builtin_tools.registry import get_builtin_tool_class
from boagent.builtin_tools.registry import initialize_builtin_registry
from boagent.core.aicore.agent import get_creator
from boagent.core.aicore.model import ModelConfig
from boagent.core.aicore.model import ThinkingConfig
from boagent.core.aicore.model import create as create_model
from boagent.core.aicore.model.protocol import LangChainModel
from boagent.core.aicore.tool import HttpApiToolConfig
from boagent.core.aicore.tool import create_builtin_tool
from boagent.core.aicore.tool import create_http_tool
from boagent.core.aicore.tool import to_langchain_tool
from boagent.core.security.crypto import decrypt
from boagent.modules.execution.domain.errors import RuntimeConfigurationError
from boagent.modules.execution.domain.errors import UnsupportedResourceError
from boagent.modules.execution.domain.runtime import AgentAssembly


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

    def assemble(self, spec: Mapping[str, Any]) -> AgentAssembly:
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
        if any(spec[name] for name in ('mcps', 'skills')):
            raise UnsupportedResourceError('runtime resource assembly is not supported yet')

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
            creator = self._agent_creator_resolver(agent_type.strip())
            runtime = creator(model=model, tools=tools)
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
        )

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
        elif thinking is not None:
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
