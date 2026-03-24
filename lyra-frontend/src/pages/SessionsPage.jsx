import { useState, useEffect } from 'react'
import { History, Trash2, ChevronRight, User, Brain, Clock } from 'lucide-react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { api } from '../utils/api'
import { Button, Spinner } from '../components/UI'
import { PROVIDER_COLORS } from '../store'
import '../styles/sessions.css'

export default function SessionsPage() {
  const [sessions, setSessions] = useState([])
  const [loading, setLoading] = useState(true)
  const [activeId, setActiveId] = useState(null)
  const [activeSession, setActiveSession] = useState(null)
  const [sessionLoading, setSessionLoading] = useState(false)

  const load = async () => {
    setLoading(true)
    try {
      const res = await api.listSessions(30)
      setSessions(res.sessions)
    } catch {}
    finally { setLoading(false) }
  }

  useEffect(() => { load() }, [])

  const handleOpen = async (id) => {
    if (activeId === id) { setActiveId(null); setActiveSession(null); return }
    setActiveId(id)
    setSessionLoading(true)
    try {
      const s = await api.getSession(id)
      setActiveSession(s)
    } catch {}
    finally { setSessionLoading(false) }
  }

  const handleDelete = async (id, e) => {
    e.stopPropagation()
    if (!confirm('Delete this session?')) return
    await api.deleteSession(id)
    if (activeId === id) { setActiveId(null); setActiveSession(null) }
    load()
  }

  return (
    <div className="page-layout">
      <div className="page-header">
        <div>
          <div className="page-title">Session History</div>
          <div className="page-subtitle">All past discussions and conclusions</div>
        </div>
        <Button variant="ghost" size="sm" onClick={load}>Refresh</Button>
      </div>

      <div className="page-body">
        {loading && (
          <div style={{ display: 'flex', justifyContent: 'center', padding: 60 }}>
            <Spinner size={20} />
          </div>
        )}

        {!loading && sessions.length === 0 && (
          <div className="sessions-empty">
            <History size={32} color="var(--text-muted)" />
            <p>No sessions yet. Start a discussion to see history here.</p>
          </div>
        )}

        <div className="sessions-list">
          {sessions.map((s) => (
            <div key={s.id}>
              <div
                className={`session-row ${activeId === s.id ? 'session-row-active' : ''}`}
                onClick={() => handleOpen(s.id)}
              >
                <ChevronRight size={13} className={`session-chevron ${activeId === s.id ? 'rotated' : ''}`} />
                <div className="session-info">
                  <div className="session-message">{s.user_message}</div>
                  <div className="session-meta">
                    <Clock size={10} />
                    {s.created_at ? new Date(s.created_at).toLocaleString() : ''}
                    <span>·</span>
                    {s.agent_count} agent{s.agent_count !== 1 ? 's' : ''}
                  </div>
                </div>
                <button className="icon-btn icon-btn-danger" onClick={(e) => handleDelete(s.id, e)}>
                  <Trash2 size={12} />
                </button>
              </div>

              {activeId === s.id && (
                <div className="session-detail">
                  {sessionLoading && (
                    <div style={{ display: 'flex', justifyContent: 'center', padding: 30 }}>
                      <Spinner size={16} />
                    </div>
                  )}
                  {activeSession && !sessionLoading && (
                    <SessionDetail session={activeSession} />
                  )}
                </div>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}

function SessionDetail({ session }) {
  return (
    <div className="session-detail-body">
      {/* Agent configs */}
      {session.agents_config?.length > 0 && (
        <div className="session-agents">
          {session.agents_config.map((a) => (
            <span key={a.id} className="session-agent-tag">
              <span style={{
                width: 6, height: 6, borderRadius: '50%',
                background: PROVIDER_COLORS[a.provider] || '#888', flexShrink: 0,
              }} />
              {a.name}
            </span>
          ))}
        </div>
      )}

      {/* Discussion log */}
      {session.discussion_log?.length > 0 && (
        <div className="session-discussion">
          <div className="session-section-label">Discussion</div>
          {session.discussion_log.map((turn, i) => (
            <div key={i} className="session-turn">
              <div className="session-turn-agent">{turn.name}</div>
              <div className="session-turn-content">{turn.content}</div>
            </div>
          ))}
        </div>
      )}

      {/* Conclusion */}
      {session.conclusion && (
        <div className="session-conclusion">
          <div className="session-section-label amber">Final Answer</div>
          <div className="md-content session-conclusion-md">
            <ReactMarkdown remarkPlugins={[remarkGfm]}>{session.conclusion}</ReactMarkdown>
          </div>
        </div>
      )}
    </div>
  )
}
