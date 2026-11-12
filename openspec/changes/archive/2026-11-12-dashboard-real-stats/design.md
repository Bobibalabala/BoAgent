## Context

总览页 `IndexPage`（`/`）目前有三类问题：

1. **假数据**：`sparkData` 固定 12 个数字、`modelRows` 写死 GPT-4o/Claude/GLM 百分比、每卡调用次数固定为 `0`。
2. **口径错误**：「运行中」用 `status === 'published' && enabled` 判断；但 `docs/modules/agents/tables.md` 明确可 stream 条件为 `enabled = 1` 且 `published_version` 非空，编辑后 `status` 会退回 `draft` 但仍可运行。「启用占比」「当前页 Agent」基于当前分页 20 条，非全量。
3. **导航缺失**：`AppSidebar` 工作台分组没有「总览」，登录落在 `/` 时没有任何导航项高亮。

约束：

- 后端按模块化单体分层（`backend/boagent/modules/modules.md`）：跨模块只能走 `modules.shared` → 对方 `PublicXxxCapability`；仓储只操作单表、不 `commit`；只读跨表 JOIN 允许。
- Agent 数据在 `agents` 模块，Turn 数据在 `sessions` 模块，`agents` 不能直接查 `boagent_turns`。
- 现有 `GET /agents/` 分页接口固定 `page_size=20`（默认值），不带分页上限校验，无法用它凑出可靠的全量统计。
- 前端禁止新增组件库、禁止 CSS Modules / styled-components，样式落在 `index.css` 的 C 方案类名体系里。
- 本次改的是行为与数据契约，按 `CLAUDE.md` 走 OpenSpec。

## Goals / Non-Goals

**Goals:**

- 总览页的每个数字都能在后端找到唯一真实来源，且是**当前用户权限范围内的全量**。
- 「运行中的 Agent」与后端可 stream 条件严格一致。
- 侧边栏「工作台」分组第一项为「总览」，`/` 精确匹配高亮。
- 删除所有前端假数据与对应的死代码（`Sparkline`、`ModelDistribution`、`sparkData`、`modelRows`、假调用次数）。
- 统计接口在 SQL 层聚合，不把全量 Agent 拉进内存。

**Non-Goals:**

- 不做时间维度趋势（近 7 天调用曲线等），没有历史聚合表，避免引入新表或全表扫描。
- 不做模型分布（已确认删除该卡片）。
- 不改 `GET /agents/` 的分页行为与排序。
- 不改 sessions/execution 的写入路径。
- 不新增数据库表或迁移。

## Decisions

### 1. 新增 `GET /api/v1/agents/stats`，而不是前端拼

**方案 A（采纳）**：在 `agents` 模块新增聚合端点。

- 路由必须注册在 `@router.get('/{agent_id}')` **之前**，否则 `/stats` 会被 `{agent_id}` 吞掉。
- `presentation/router.py` 只做参数与响应装配，聚合逻辑在 `AgentService.aget_dashboard_stats()`。
- 跨模块的 Turn 统计调用 `PublicSessionsCapability`。

**方案 B（否决）**：前端用 `page_size=100` 拉全量再聚合。会随数据增长失真且慢，且 `agents` 路由没有 `page_size` 上限校验，等于把聚合成本推给浏览器。

**方案 C（否决）**：把统计塞进 `GET /agents/` 的响应里。会污染列表契约，且列表带 `keyword` 时统计口径会漂移。

### 2. Turn 统计归属 sessions 模块

`boagent_turns` 属于 `sessions`。按模块规范，`agents.application` 不能 import `sessions.infrastructure`，只能 `from boagent.modules.shared import PublicSessionsCapability`。

`PublicSessionsCapability` 新增两个类方法，`session` 由调用方传入：

```python
@classmethod
async def count_turns(cls, session, *, agent_ids: Sequence[str] | None = None) -> int: ...
@classmethod
async def count_turns_by_agent(cls, session, *, agent_ids: Sequence[str]) -> dict[str, int]: ...
```

- `agent_ids=None` 表示不限范围（管理员视角）。
- `count_turns_by_agent` 返回 `dict[agent_id, count]`，用一条 `GROUP BY agent_id` 查询。
- 底层落在 `TurnRepository`（新增 `acount_by_agent`），Capability 组合 repo，不写 SQL。
- 只统计 `boagent_turns` 全表。`session.owner_id` 的权限过滤由调用方（`agents` 的 application）负责：普通用户传入自己可见的 `agent_ids`，管理员传 `None`。

**替代方案（否决）**：在 `agents` 里直接 JOIN `boagent_turns`（规范允许只读跨表 JOIN）。否决原因是会让 `agents` 的 repo 依赖 `sessions` 的表，把模块边界变成隐式耦合；端口查询只多一次索引扫描，代价可接受。

### 3. 统计响应结构（响应信封 `data`）

```json
{
  "agent_total": 12,
  "agent_running": 5,
  "agent_enabled": 8,
  "enabled_percent": 67,
  "turn_total": 1234,
  "status_counts": {"draft": 4, "published": 5, "archived": 0},
  "recent_agents": [
    {
      "agent_id": "agent.xxx",
      "name": "客服助手",
      "description": "...",
      "status": "draft",
      "enabled": true,
      "published_version": "ver.xxx",
      "updated_at": 1791547200000,
      "turn_count": 42
    }
  ]
}
```

口径定义：

| 字段 | 定义 |
|---|---|
| `agent_total` | 未软删除且 `status != 'archived'` 的 Agent 数（与列表口径一致） |
| `agent_running` | `enabled = 1 AND published_version IS NOT NULL`，且未软删除、未归档 |
| `agent_enabled` | `enabled = 1`，且未软删除、未归档 |
| `enabled_percent` | `round(agent_enabled / agent_total * 100)`，`agent_total = 0` 时为 `0` |
| `turn_total` | 当前用户可见 Agent 的 Turn 总数 |
| `status_counts` | 按 `status` 分组的计数，基数键固定为 `draft` / `published` / `archived`，缺失补 0 |
| `recent_agents` | 未软删除、未归档，按 `updated_at DESC, agent_id ASC` 取 5 条；每条带各自 `turn_count` |

普通用户只统计 `owner_id = 当前用户`；管理员统计全量（与 `AgentService.alist` 的权限口径保持一致）。

**为什么 `recent_agents` 放在 stats 里**：总览页要「最近 Agent + 每卡轮数」，单独拆一个 `GET /agents/recent` 会让两处各自算权限。放一起只查一次、口径只有一处。列表页的 `GET /agents/` 排序不变。

**为什么 `status_counts` 保留但页面不用**：它是 Agent 全量口径的真实分布，前端本期不渲染（用户已确认删除条形图卡），但它是后续替换「模型分布」位置的现成数据，且服务端算一次几乎零成本。前端本期不消费，加在契约里避免二次改接口。

### 4. 前端数据获取：独立 dashboard 服务，不进 agent 列表 store

`useAgentStore` 管的是列表页的分页/搜索/keyword 状态。总览页需要的是另一套数据，塞进同一 store 会让两个页面的 `isLoading`、`error`、`agents` 互相踩。

新增 `features/agents/services.ts` 的 `agentService.stats(token)` + `features/agents/types.ts` 的 `DashboardStats` 类型；总览页用局部 `useState` 持有数据、`isLoading`、`error`。

理由：只有总览页用这份数据，不需要全局缓存；`useAgentStore` 不做任何改动。

**替代方案（否决）**：新建 `features/dashboard/` 模块。为一个只读接口开一整个 feature 目录，收益低于成本；`features/agents/` 已经是 Agent 域的归属地。

### 5. 卡片布局

删掉模型分布后，bento 从「4 列 + wide/tall」变成 4 张等宽卡 + 1 张大卡：

- 第 1 张（`wide tall`）：运行中的 Agent，含进度环（`running / total`）与 delta 文案「已启用且已发布」。
- 第 2–4 张：Agent 总数、启用中、累计对话轮数。
- 「启用占比」并入「运行中」卡片的进度环语义，不单独占一张卡，避免四张卡里两张都是百分比。
- 删除 `Sparkline`、`ModelDistribution` 组件导出与 `.spark`、`.model-dist`、`.model-row*`、`.stat-card__visual + .spark` 样式。

`ProgressRing` 保留，`stat-card.tsx` 其余导出不变。

### 6. 侧边栏

`NAV_ITEMS` 工作台分组首位插入 `{ to: '/', icon: <LayoutDashboard />, label: '总览' }`。

`NavLink` 对 `/` 默认前缀匹配会让所有路由都命中，因此 `SidebarNavItem` 增加 `end` 属性：仅 `/` 需要 `end: true`，其余项保持前缀匹配（`/agents/new` 仍高亮「Agent 管理」）。

### 7. 加载与错误态

- 加载中：统计卡渲染骨架（value 传 `'—'`），不闪 `0`。
- 失败：页面级 `role="alert"` 提示 + 「重试」按钮，重试调用同一个 `load()`。
- 空数据：`agent_total === 0` 时，bento 区仍渲染（全 0），「最近 Agent」显示现有空状态卡。

`CountUp` 的 `started` ref 在同一实例上只跑一次（见 `components/ui/count-up.tsx`），重试后数值变化不会重播动画——这是现有行为，本期不改；统计卡改用 `value={number}` 时依赖 `StatCard` 的 `CountUp`，因此**重试路径上数值直接渲染**（`rise={false}` 时仍需保证数值可见）。为规避这个坑，`StatCard` 的 `value` 保持传数字，`CountUp` 内部 `target` 变化时重置 `started`（一行修复：`useEffect` 依赖里带上 `target` 时把 `started.current = false`）。这是本次唯一需要动的共享 UI 组件行为。

## Risks / Trade-offs

- [每次进总览页 3~4 条聚合查询] → 都有索引支撑（`boagent_agents` 主键与 `owner_id`、`boagent_turns.agent_id` 无独立索引，按 `agent_id` 分组会走 `(session_id, turn_index)` 之外的扫描）。当前数据量下可接受；若后续变慢，再考虑给 `boagent_turns.agent_id` 加索引或加物化统计表。
- [新增 `agent_id` 维度的 Turn 统计会扫 `boagent_turns`] → 迁移与索引调整不在本期；在 design 里显式记为已知代价。
- [`/stats` 与 `/{agent_id}` 路由冲突] → 必须把 `/stats` 注册在 `/{agent_id}` 之前，测试用 `GET /api/v1/agents/stats` 断言 `200` 且返回统计字段而非 404。
- [`CountUp` 的 `started` ref 修复会改变既有组件行为] → 影响面只有「`target` 变化后重新动画」，现有调用方（总览页旧实现）本来也不需要；用 `count-up` 的单测守住。
- [删除 `Sparkline` / `ModelDistribution` 是 breaking 的组件导出] → 仓库内只有 `pages/index.tsx` 引用，已确认无其它调用方。

## Migration Plan

无数据库迁移。部署顺序无要求：后端先上（新增只读端点，旧前端不调用），前端后上。回滚只需回退前端提交；后端多出的 `/stats` 端点无副作用。

## Open Questions

- 无。模型分布已确认删除；统计范围已确认为「当前用户全量、管理员全量」，与列表页权限口径一致。
