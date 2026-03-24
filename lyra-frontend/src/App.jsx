import { Routes, Route, NavLink, useLocation } from 'react-router-dom'
import { useEffect } from 'react'
import {
  MessageSquare, Brain, Database, History, Zap, ChevronRight
} from 'lucide-react'
import { useStore } from './store'
import { api } from './utils/api'
import './styles/components.css'

// Pages
import ChatPage from './pages/ChatPage'
import AgentsPage from './pages/AgentsPage'
import DatabasesPage from './pages/DatabasesPage'
import SessionsPage from './pages/SessionsPage'

const NAV = [
  { to: '/', icon: MessageSquare, label: 'Discussion' },
  { to: '/agents', icon: Zap, label: 'Agent Fleet' },
  { to: '/databases', icon: Database, label: 'Knowledge DBs' },
  { to: '/sessions', icon: History, label: 'History' },
]

export default function App() {
  const setModels = useStore((s) => s.setModels)
  const setDatabases = useStore((s) => s.setDatabases)
  const loadAgents = useStore((s) => s.loadAgents)

  useEffect(() => {
    // Initial data load
    Promise.all([
      api.getModels(),
      api.listDatabases(),
      loadAgents()
    ]).then(([modelsObj, dbList]) => {
      setModels(modelsObj)
      setDatabases(dbList)
    }).catch(console.error)
  }, [setModels, setDatabases, loadAgents])

  return (
    <div className="app-shell">
      <Sidebar />
      <div className="main-content">
        <Routes>
          <Route path="/" element={<ChatPage />} />
          <Route path="/agents" element={<AgentsPage />} />
          <Route path="/databases" element={<DatabasesPage />} />
          <Route path="/sessions" element={<SessionsPage />} />
        </Routes>
      </div>
    </div>
  )
}

function Sidebar() {
  const agents = useStore((s) => s.agents)
  const discussion = useStore((s) => s.discussion)
  const isRunning = discussion?.status === 'running'

  return (
    <aside className="sidebar">
      <div className="sidebar-logo">
        <div className="sidebar-logo-mark">Multi-Agent</div>
        <div className="sidebar-logo-sub">AI Fleet Command</div>
      </div>

      <nav className="sidebar-nav">
        <div className="nav-section-label">Navigation</div>
        {NAV.map(({ to, icon: Icon, label }) => (
          <NavLink
            key={to}
            to={to}
            end={to === '/'}
            className={({ isActive }) => `nav-item${isActive ? ' active' : ''}`}
          >
            <Icon size={15} />
            {label}
          </NavLink>
        ))}

        <div className="nav-section-label" style={{ marginTop: 8 }}>Active Fleet</div>
        {agents.map((a) => (
          <div key={a.id} className="nav-item" style={{ cursor: 'default', paddingTop: 5, paddingBottom: 5 }}>
            <span style={{
              width: 7, height: 7, borderRadius: '50%', flexShrink: 0,
              background: a.provider === 'openai' ? '#10a37f' : a.provider === 'claude' ? '#d4842a' : '#4285f4',
            }} />
            <span className="truncate" style={{ fontSize: 12, color: 'var(--text-mid)' }}>{a.name}</span>
            <span style={{ marginLeft: 'auto', fontSize: 10, fontFamily: 'var(--font-mono)', color: 'var(--text-muted)' }}>
              {a.max_turns}t
            </span>
          </div>
        ))}
      </nav>

      <div className="sidebar-footer">
        <span className="status-dot" style={{ background: isRunning ? 'var(--amber-core)' : 'var(--green-bright)' }} />
        {isRunning ? 'Fleet running…' : 'Fleet ready'}
      </div>
    </aside>
  )
}
