## Why

登录后的总览页（`/`，`IndexPage`）当前混用了真实数据和硬编码假数据：sparkline、模型分布、每卡调用次数均为固定值，「运行中」的判断条件（`status === 'published' && enabled`）也与后端实际可运行条件（`enabled = 1` 且 `published_version` 非空，见 `docs/modules/agents/tables.md`）不一致；统计口径基于当前分页的 20 条而非全量。侧边栏也没有「总览」入口，登录落在 `/` 时无任何导航项高亮，只能靠 logo 返回。

## What Changes

- 新增后端聚合统计接口 `GET /api/v1/agents/stats`，返回全量 Agent 统计、累计 Turn 数与最近 Agent，跨模块 Turn 统计走 `modules.shared.PublicSessionsCapability`。
- `PublicSessionsCapability` 新增 Turn 聚合查询：按所有者统计总 Turn 数、按 Agent ID 批量统计 Turn 数。
- 重写总览页：删除 sparkline、模型分布卡、假调用次数；卡片改为真实数据（运行中 / Agent 总数 / 启用中 / 启用占比 / 累计对话轮数）；「最近 Agent」改为按 `updated_at desc` 排序并展示真实每卡 Turn 数。
- 「运行中」口径修正为 `enabled && published_version`，与后端可 stream 条件一致。
- 侧边栏「工作台」分组新增「总览」入口（`/`），加入 `end` 精确匹配避免所有路由都高亮。
- 删除 `components/ui/stat-card.tsx` 中不再使用的 `Sparkline`、`ModelDistribution` 及对应 CSS。
- 文档：`docs/modules/agents/api.md` 补 stats 路由与响应结构。

## Capabilities

### New Capabilities
- `dashboard-overview`: 总览页的数据契约、统计口径与页面组成，包括后端聚合接口和前端渲染规则。

### Modified Capabilities
- `glass-dashboard-components`: 移除 Sparkline 与模型分布行两个组件要求，统计卡数据来源改为真实聚合数据。
- `layout-foundation`: 侧边栏工作台分组新增「总览」导航项及其激活规则。

## Impact

- 后端：`modules/agents`（presentation/application/schemas）、`modules/sessions`（`public.py`、`infrastructure/repo.py`）、`modules/shared.py` 无需改动（能力已在 `__all__` 中）。
- 前端：`pages/index.tsx`、`features/agents/{types,services,stores}.ts`、`components/ui/stat-card.tsx`、`components/layout/AppSidebar.tsx`、`index.css`。
- API：新增 `GET /api/v1/agents/stats`，无破坏性变更。
- 测试：`backend/tests/modules/agents/test_router.py`、`frontend/apps/web/src/features/agents/services.test.ts`、新增 `pages/index.test.tsx`、`components/layout/AppSidebar.test.tsx`。
- 数据库：无新表、无迁移。
