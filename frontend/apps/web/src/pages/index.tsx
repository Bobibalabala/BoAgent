import { useEffect } from 'react'
import { useNavigate } from 'react-router-dom'

import { CountUp } from '@/components/ui/count-up'
import { ModelDistribution, ProgressRing, Sparkline, StatCard } from '@/components/ui/stat-card'
import { useRiseAnimation } from '@/hooks/useRiseAnimation'
import { useAgentStore } from '@/features/agents/stores'
import { useAuthStore } from '@/shared/stores/auth'

const sparkData = [40, 55, 35, 70, 50, 80, 60, 95, 65, 75, 50, 88]
const modelRows = [
  { name: 'GPT-4o', percent: 46, gradient: 'linear-gradient(90deg, var(--teal), var(--cyan))' },
  { name: 'Claude', percent: 28, gradient: 'linear-gradient(90deg, var(--violet), var(--teal))' },
  { name: 'GLM', percent: 16, gradient: 'linear-gradient(90deg, var(--cyan), var(--violet))' },
  { name: '其它', percent: 10, gradient: 'linear-gradient(90deg, var(--fg-faint), transparent)' },
]

export function IndexPage() {
  const navigate = useNavigate()
  const agents = useAgentStore((state) => state.agents)
  const total = useAgentStore((state) => state.total)
  const fetchAgents = useAgentStore((state) => state.fetchAgents)
  const token = useAuthStore((state) => state.accessToken)

  useEffect(() => {
    if (token && agents.length === 0) void fetchAgents(token)
  }, [agents.length, fetchAgents, token])

  useRiseAnimation([agents.length])

  const runningCount = agents.filter((agent) => agent.status === 'published' && agent.enabled).length
  const enabledPercent = total ? Math.round((agents.filter((agent) => agent.enabled).length / total) * 100) : 0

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

      <section className="bento" aria-label="Agent 统计">
        <StatCard label="运行中的 Agent" value={runningCount} delta={{ direction: 'up', text: '已发布且启用' }} wide tall>
          <div className="stat-card__visual"><ProgressRing percent={Math.min(100, Math.round((runningCount / Math.max(total, 1)) * 100))} /></div>
          <Sparkline data={sparkData} />
        </StatCard>
        <StatCard label="Agent 总数" value={total} delta={{ direction: 'up', text: '全部状态' }} />
        <StatCard label="当前页 Agent" value={agents.length} delta={{ direction: 'up', text: '本页数据' }} />
        <StatCard label="启用占比" value={enabledPercent} suffix="%" delta={{ direction: 'up', text: '当前页估算' }} />
        <StatCard label="模型分布" wide>
          <ModelDistribution rows={modelRows} />
        </StatCard>
      </section>

      <section className="dashboard-agents">
        <div className="section-title">
          <h2>最近 Agent</h2>
          <button type="button" className="btn-c btn-c--ghost" onClick={() => navigate('/agents')}>查看全部</button>
        </div>
        {!agents.length ? (
          <div className="glass-card dashboard-empty" data-rise>
            <p>还没有 Agent，创建一个开始使用。</p>
            <button type="button" className="btn-c btn-c--primary" onClick={() => navigate('/agents/new')}>创建 Agent</button>
          </div>
        ) : (
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
            {agents.slice(0, 3).map((agent) => (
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
                  <span><CountUp target={0} delay={0} /> 次调用</span>
                </div>
              </article>
            ))}
          </div>
        )}
      </section>
    </div>
  )
}
