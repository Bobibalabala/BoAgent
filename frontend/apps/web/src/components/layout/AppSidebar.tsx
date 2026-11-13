import { Bot, Boxes, Cable, LayoutDashboard, MessageSquareText, Settings2, Sparkles, Wrench } from 'lucide-react'
import { useEffect, useState, type ReactNode } from 'react'
import { NavLink } from 'react-router-dom'

import { useAuthStore } from '@/shared/stores/auth'
import { cn } from '@/shared/utils/cn'

interface NavEntry {
  to: string
  icon: ReactNode
  label: string
  section: 'workspace' | 'admin'
  adminOnly?: boolean
  /** 精确匹配路径：仅 `/` 需要，否则所有路由都会命中总览 */
  end?: boolean
}

const NAV_ITEMS: NavEntry[] = [
  { to: '/', icon: <LayoutDashboard />, label: '总览', section: 'workspace', end: true },
  { to: '/agents', icon: <Bot />, label: 'Agent 管理', section: 'workspace' },
  { to: '/sessions', icon: <MessageSquareText />, label: '会话管理', section: 'workspace' },
  { to: '/skills', icon: <Sparkles />, label: 'Skill 管理', section: 'workspace' },
  { to: '/models', icon: <Boxes />, label: '模型目录', section: 'workspace' },
  { to: '/tools', icon: <Wrench />, label: '工具目录', section: 'workspace' },
  { to: '/mcps', icon: <Cable />, label: 'MCP 管理', section: 'admin', adminOnly: true },
  { to: '/admin/tools', icon: <Settings2 />, label: '工具管理', section: 'admin', adminOnly: true },
  { to: '/admin/models', icon: <Settings2 />, label: '模型管理', section: 'admin', adminOnly: true },
]

export function AppSidebar() {
  const user = useAuthStore((state) => state.user)
  const role = user?.role
  const [collapsed, setCollapsed] = useState(false)

  useEffect(() => {
    const mq = window.matchMedia('(max-width: 1024px)')
    const onChange = (event: MediaQueryListEvent) => setCollapsed(event.matches)
    setCollapsed(mq.matches)
    mq.addEventListener('change', onChange)
    return () => mq.removeEventListener('change', onChange)
  }, [])

  const items = NAV_ITEMS.filter((item) => !item.adminOnly || role === 'admin')
  const workspace = items.filter((item) => item.section === 'workspace')
  const admin = items.filter((item) => item.section === 'admin')

  return (
    <aside className={cn('sidebar', collapsed && 'is-collapsed')}>
      <button
        type="button"
        className="collapse-btn"
        onClick={() => setCollapsed((value) => !value)}
        aria-label={collapsed ? '展开侧栏' : '收缩侧栏'}
      >
        <svg viewBox="0 0 1024 1024" fill="currentColor">
          <path d="M529.408 149.376a29.12 29.12 0 0 1 41.728 0 30.592 30.592 0 0 1 0 42.688L259.264 511.936l311.872 319.936a30.592 30.592 0 0 1-.512 43.264 29.12 29.12 0 0 1-41.216-.512L197.76 534.272a32 32 0 0 1 0-44.672l331.648-340.224zm256 0a29.12 29.12 0 0 1 41.728 0 30.592 30.592 0 0 1 0 42.688L515.264 511.936l311.872 319.936a30.592 30.592 0 0 1-.512 43.264 29.12 29.12 0 0 1-41.216-.512L453.76 534.272a32 32 0 0 1 0-44.672l331.648-340.224z" />
        </svg>
      </button>

      <div className="brand">
        <div className="brand-mark">B</div>
        <span className="brand-name">Bo<span>Agent</span></span>
      </div>

      <nav className="sidebar-nav" aria-label="主导航">
        <div className="nav-label">工作台</div>
        {workspace.map((item) => (
          <SidebarNavItem key={item.to} item={item} />
        ))}
        {admin.length > 0 && (
          <>
            <div className="nav-label">管理</div>
            {admin.map((item) => (
              <SidebarNavItem key={item.to} item={item} />
            ))}
          </>
        )}
      </nav>

      <div className="sidebar-foot">
        <div className="sidebar-foot__avatar" />
        <div>
          <div className="sidebar-foot__who">{user?.nickname ?? 'User'}</div>
          <div className="sidebar-foot__role">{role === 'admin' ? '管理员' : '成员'}</div>
        </div>
      </div>
    </aside>
  )
}

function SidebarNavItem({ item }: { item: NavEntry }) {
  return (
    <NavLink
      to={item.to}
      end={item.end}
      data-tooltip={item.label}
      className={({ isActive }) => cn('nav-item', isActive && 'is-active')}
    >
      {item.icon}
      <span className="nav-text">{item.label}</span>
    </NavLink>
  )
}
