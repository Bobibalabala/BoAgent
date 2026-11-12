"""总览统计的领域结构与口径规则。

不依赖 FastAPI、SQLAlchemy 或任何外部模块；仓储与应用层把查询结果
转换成这里的结构，表现层再序列化成响应。
"""

from dataclasses import dataclass
from dataclasses import field

STATUS_KEYS: tuple[str, ...] = ('draft', 'published', 'archived')


@dataclass(frozen=True)
class RecentAgentStat:
    """总览页「最近 Agent」条目。"""

    agent_id: str
    name: str
    description: str | None
    status: str
    enabled: bool
    published_version: str | None
    updated_at: int
    turn_count: int


@dataclass(frozen=True)
class DashboardStats:
    """总览页统计聚合结果。"""

    agent_total: int = 0
    agent_running: int = 0
    agent_enabled: int = 0
    enabled_percent: int = 0
    turn_total: int = 0
    status_counts: dict[str, int] = field(default_factory=dict)
    recent_agents: list[RecentAgentStat] = field(default_factory=list)


def enabled_percent(enabled: int, total: int) -> int:
    """计算启用占比，四舍五入到整数；总数为 0 时返回 0。"""
    if total <= 0:
        return 0
    return round(enabled / total * 100)


def normalize_status_counts(counts: dict[str, int]) -> dict[str, int]:
    """把状态计数补齐成固定键集合，缺失键补 0。

    固定键集合让前端不必处理键缺失；未知状态值原样保留，避免统计撒谎。
    """
    normalized = {key: int(counts.get(key, 0)) for key in STATUS_KEYS}
    for status, total in counts.items():
        if status not in normalized:
            normalized[status] = int(total)
    return normalized
