import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'

import { CountUp } from '@/components/ui/count-up'
import { ProgressRing, StatCard } from '@/components/ui/stat-card'
import { useRiseAnimation } from '@/hooks/useRiseAnimation'
import { agentService } from '@/features/agents/services'
import type { DashboardStats } from '@/features/agents/types'
import { useAuthStore } from '@/shared/stores/auth'

const EMPTY_STATS: DashboardStats = {
  agent_total: 0,
  agent_running: 0,
  agent_enabled: 0,
  enabled_percent: 0,
  turn_total: 0,
  status_counts: { draft: 0, published: 0, archived: 0 },
  recent_agents: [],
}

export function IndexPage() {
  const navigate = useNavigate()
  const token = useAuthStore((state) => state.accessToken)
  const [stats, setStats] = useState<DashboardStats | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [reloadKey, setReloadKey] = useState(0)

  useEffect(() => {
    if (!token) {
      setIsLoading(false)
      return
    }
    let cancelled = false
    setIsLoading(true)
    setError(null)
    void agentService.stats(token)
      .then((data) => {
        if (!cancelled) setStats(data)
      })
      .catch((requestError: unknown) => {
        if (!cancelled) {
          setError(requestError instanceof Error ? requestError.message : '统计加载失败，请稍后重试')
        }
      })
      .finally(() => {
        if (!cancelled) setIsLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [token, reloadKey])

  useRiseAnimation([isLoading, stats?.agent_total ?? 0])

  const data = stats ?? EMPTY_STATS
  const runningPercent = data.agent_total
    ? Math.min(100, Math.round((data.agent_running / data.agent_total) * 100))
    : 0
  /** 首次加载中显示占位，避免先闪一个 0 再跳成真实值。 */
  const displayValue = (value: number) => (isLoading && !stats ? '—' : value)

  return (
    <div className="dashboard-page">
      <header className="page-head" data-rise>
        <div>
          <div className="page-head__eyebrow">工作台 / Dashboard</div>
          <h1 className="page-head__title">Agent 管理中心</h1>
          <p className="page-head__desc">编排、调试并运行你的定制化 AI Agent —— 多模型、工具、MCP、技能与记忆一体。</p>
        </div>
        <div className="head-actions">
          <button type="button" className="btn-c btn-c--ghost" onClick={() => navigate('/agents')}>浏览 Agent</button>
          <button type="button" className="btn-c btn-c--primary" onClick={() => navigate('/agents/new')}>＋ 创建 Agent</button>
        </div>
      </header>

      {error && (
        <div role="alert" className="dashboard-error">
          <span>{error}</span>
          <button type="button" className="btn-c btn-c--ghost" onClick={() => setReloadKey((key) => key + 1)}>
            重试
          </button>
        </div>
      )}

      <section className="bento" aria-label="Agent 统计">
        <StatCard label="运行中的 Agent" value={displayValue(data.agent_running)} delta={{ direction: 'up', text: '已启用且已发布' }} wide tall>
          <div className="stat-card__visual"><ProgressRing percent={runningPercent} /></div>
        </StatCard>
        <StatCard label="Agent 总数" value={displayValue(data.agent_total)} delta={{ direction: 'up', text: '不含已归档' }} />
        <StatCard label="启用中" value={displayValue(data.agent_enabled)} delta={{ direction: 'up', text: `占比 ${data.enabled_percent}%` }} />
        <StatCard label="累计对话轮数" value={displayValue(data.turn_total)} delta={{ direction: 'up', text: '已发布会话' }} />
      </section>

      <section className="dashboard-agents">
        <div className="section-title">
          <h2>最近 Agent</h2>
          <button type="button" className="btn-c btn-c--ghost" onClick={() => navigate('/agents')}>查看全部</button>
        </div>
        {!data.recent_agents.length ? (
          <div className="glass-card dashboard-empty" data-rise>
            <p>{isLoading ? '正在加载统计…' : '还没有 Agent，创建一个开始使用。'}</p>
            {!isLoading && (
              <button type="button" className="btn-c btn-c--primary" onClick={() => navigate('/agents/new')}>创建 Agent</button>
            )}
          </div>
        ) : (
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
            {data.recent_agents.map((agent) => (
              <article key={agent.agent_id} className="glass-card glass-card--lift dashboard-agent" data-rise>
                <div className="dashboard-agent__head">
                  <div className="ac-icon"><span>✦</span></div>
                  <div className="min-w-0">
                    <h3 className="dashboard-agent__title">{agent.name}</h3>
                    <p className="dashboard-agent__id">{agent.agent_id}</p>
                  </div>
                  <span className={`status-badge status-badge--${agent.enabled ? 'live' : 'idle'}`}><span className="status-badge__dot" />{agent.enabled ? '已启用' : '已停用'}</span>
                </div>
                <p className="dashboard-agent__desc">{agent.description || '暂无描述'}</p>
                <div className="dashboard-agent__foot">
                  <span>{agent.status}</span>
                  <span><CountUp target={agent.turn_count} delay={0} /> 轮对话</span>
                </div>
              </article>
            ))}
          </div>
        )}
      </section>
    </div>
  )
}
