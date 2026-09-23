"""Model 运行时配置。"""

from dataclasses import dataclass
from dataclasses import field
from types import MappingProxyType
from typing import Any
from typing import Literal
from typing import Mapping

from boagent.core.aicore.model.errors import ModelConfigError

ModelKind = Literal['chat', 'embedding']
ThinkingEffort = Literal['low', 'medium', 'high']
_RETRY_POLICY_KEYS = {'max_retries'}


@dataclass(frozen=True, slots=True)
class ThinkingConfig:
    """描述模型 thinking 能力的运行时配置。"""

    enabled: bool = False
    effort: ThinkingEffort | None = None

    def __post_init__(self) -> None:
        """校验 thinking 配置。"""
        if self.effort is not None and self.effort not in {
            'low',
            'medium',
            'high',
        }:
            raise ModelConfigError(f'unsupported thinking effort: {self.effort}')


@dataclass(frozen=True, slots=True)
class ModelConfig:
    """描述一次 LangChain 模型实例化所需的运行时配置。"""

    provider: str
    model_kind: ModelKind
    model_name: str
    credential: str | None = None
    base_url: str | None = None
    options: Mapping[str, Any] = field(default_factory=dict)
    thinking: ThinkingConfig | None = None
    timeout: float | None = None
    retry_policy: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """校验并冻结模型配置。"""
        provider = self.provider.strip().lower()
        model_kind = self.model_kind.strip().lower()
        model_name = self.model_name.strip()

        if not provider:
            raise ModelConfigError('provider is required')
        if model_kind not in {'chat', 'embedding'}:
            raise ModelConfigError(f'unsupported model kind: {model_kind}')
        if not model_name:
            raise ModelConfigError('model_name is required')
        if self.timeout is not None and self.timeout <= 0:
            raise ModelConfigError('timeout must be greater than zero')
        retry_policy = dict(self.retry_policy)
        unknown_retry_keys = retry_policy.keys() - _RETRY_POLICY_KEYS
        if unknown_retry_keys:
            names = ', '.join(sorted(unknown_retry_keys))
            raise ModelConfigError(f'unsupported retry policy options: {names}')
        max_retries = retry_policy.get('max_retries')
        if max_retries is not None and (
            not isinstance(max_retries, int)
            or isinstance(max_retries, bool)
            or max_retries < 0
        ):
            raise ModelConfigError('retry_policy.max_retries must be a non-negative integer')
        if provider == 'openai_compatible' and not self.base_url:
            raise ModelConfigError('base_url is required for openai_compatible')

        object.__setattr__(self, 'provider', provider)
        object.__setattr__(self, 'model_kind', model_kind)
        object.__setattr__(self, 'model_name', model_name)
        object.__setattr__(self, 'options', MappingProxyType(dict(self.options)))
        object.__setattr__(
            self,
            'retry_policy',
            MappingProxyType(retry_policy),
        )

    @property
    def registry_key(self) -> tuple[str, ModelKind]:
        """返回 Builder 查找键。"""
        return self.provider, self.model_kind

    def safe_repr(self) -> str:
        """返回不包含凭据的诊断表示。"""
        return (
            f'ModelConfig(provider={self.provider!r}, '
            f'model_kind={self.model_kind!r}, model_name={self.model_name!r}, '
            f'base_url={self.base_url!r})'
        )
