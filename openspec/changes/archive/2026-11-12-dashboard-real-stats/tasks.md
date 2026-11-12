## 1. 后端：sessions 端口与聚合查询

- [x] 1.1 `backend/boagent/modules/sessions/infrastructure/repo.py`：`TurnRepository` 新增 `acount_all()` 与 `acount_by_agent(agent_ids)`，分别用 `select(func.count())` 和 `select(TurnORM.agent_id, func.count()).group_by(TurnORM.agent_id)` 实现，不 `commit`。
- [x] 1.2 `backend/boagent/modules/sessions/public.py`：`PublicSessionsCapability` 新增 `count_turns(session, *, agent_ids=None)` 与 `count_turns_by_agent(session, *, agent_ids)`；`agent_ids` 为空序列时直接返回 `0` / `{}`，不发查询。
- [x] 1.3 `backend/tests/modules/sessions/`：补测试覆盖「不限范围计数」「按 Agent 分组计数」「空序列短路不发查询」「只统计已存在 Turn」。

## 2. 后端：agents 聚合用例与路由

- [x] 2.1 `backend/boagent/modules/agents/infrastructure/repo.py`：新增聚合查询方法——按权限范围计数（总数 / enabled / running）、按 status 分组计数、按 `updated_at desc, agent_id asc` 取最近 N 条。全部在 SQL 层完成，不把全量行拉进内存。
- [x] 2.2 `backend/boagent/modules/agents/domain/`：新增 `DashboardStats` 只读数据结构（含 `agent_total`、`agent_running`、`agent_enabled`、`enabled_percent`、`turn_total`、`status_counts`、`recent_agents`）及 `enabled_percent` 计算规则，零框架依赖。
- [x] 2.3 `backend/boagent/modules/agents/application/service.py`：新增 `aget_dashboard_stats(*, actor_id, is_admin)`，编排 repo 聚合 + `PublicSessionsCapability` 的 Turn 统计；无可见 Agent 时跳过 Turn 查询；`status_counts` 补齐 `draft`/`published`/`archived` 缺失键。
- [x] 2.4 `backend/boagent/modules/agents/presentation/schemas.py`：新增 `DashboardStatsResponse` / `RecentAgentResponse`，字段与 design 的响应结构一致。
- [x] 2.5 `backend/boagent/modules/agents/presentation/router.py`：新增 `GET /stats`，**必须**注册在 `@router.get('/{agent_id}')` 之前；仅装配与返回信封，不含业务逻辑。
- [x] 2.6 `backend/tests/modules/agents/test_router.py` 或新增 `test_stats.py`：覆盖路由不被 `{agent_id}` 拦截、未登录被拒、「编辑后仍可运行」计入 running、禁用与纯 draft 不计入、百分比取整与 0 除、archived 排除、`recent_agents` 排序与 5 条上限、每 Agent `turn_count`、普通用户只见自己的 Agent。
- [x] 2.7 `docs/modules/agents/api.md`：补 `GET /stats` 路由行与响应字段说明、口径定义。

## 3. 后端：导入与测试验证

- [x] 3.1 运行 `backend/.venv/bin/python scripts/check_imports.py`，退出码必须为 0。
- [x] 3.2 运行 `backend/.venv/bin/python -m pytest tests/ -m "not integration" -v --tb=short`，全绿。

## 4. 前端：数据层

- [x] 4.1 `features/agents/types.ts`：新增 `DashboardStats`、`RecentAgentStat` 接口，字段与后端响应一致，禁止 `any`。
- [x] 4.2 `features/agents/services.ts`：新增 `agentService.stats(token)`，走 `api.get<DashboardStats>('/agents/stats', token)`。
- [x] 4.3 `features/agents/services.test.ts`：补测试断言请求路径 `/api/v1/agents/stats`、方法 GET、带 token。

## 5. 前端：总览页重写

- [x] 5.1 `pages/index.tsx`：删除 `sparkData`、`modelRows`、`useAgentStore` 依赖与假调用次数；改为局部 `useState` + `useEffect` 调 `agentService.stats`，持有 `data` / `isLoading` / `error`。
- [x] 5.2 `pages/index.tsx`：4 张统计卡改为真实值——运行中（`wide tall`，进度环 `agent_running / agent_total`）、Agent 总数、启用中、累计对话轮数；加载中显示占位而非 0。
- [x] 5.3 `pages/index.tsx`：「最近 Agent」改用 `recent_agents`，每卡展示真实 `turn_count`；空数据保留创建入口。
- [x] 5.4 `pages/index.tsx`：错误态 `role="alert"` + 重试按钮，重试复用同一 `load()`。
- [x] 5.5 `components/ui/stat-card.tsx`：删除 `Sparkline`、`ModelDistribution`、`ModelDistRow` 导出；`CountUp` 在 `target` 变化时重置播放状态。
- [x] 5.6 `index.css`：删除 `.spark`、`.stat-card__visual + .spark`、`.model-dist`、`.model-row*` 规则。
- [x] 5.7 `components/layout/AppSidebar.tsx`：`NAV_ITEMS` 工作台分组首位加「总览」(`/`)，`SidebarNavItem` 支持 `end` 仅对 `/` 生效。

## 6. 前端：测试与构建

- [x] 6.1 新增 `pages/index.test.tsx`：覆盖真实值渲染、加载态、错误 + 重试后数值更新、空数据空态。
- [x] 6.2 `components/layout/AppSidebar.test.tsx`：补「总览」为首项、`/agents` 下不命中总览、`/` 下命中总览。
- [x] 6.3 `npm test`（`frontend/apps/web`）全绿；`npm run build` 通过（含 `tsc`）。

## 7. 文档同步

- [x] 7.1 检查 `openspec/specs/layout-foundation/spec.md` 与 `glass-dashboard-components` 的 Purpose 段是否需在归档时补充；本次交付内只保证 delta 与实现一致。
- [x] 7.2 若总览页的统计口径出现在其它文档中，一并同步（预期无，以 grep 结果为准）。
