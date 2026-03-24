import { useState, useRef, useEffect, useCallback } from 'react'
import { Send, StopCircle, Brain, ChevronDown, Zap, Globe, Wrench } from 'lucide-react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { useStore, PROVIDER_COLORS } from '../store'
import { streamDiscussion } from '../utils/api'
import { Button, Spinner } from '../components/UI'
import '../styles/chat.css'

const EVENT_TYPES = {
  SUPERVISOR_THINKING: 'supervisor_thinking',
  SUPERVISOR_DB_ACCESS: 'supervisor_db_access',
  AGENT_TURN_START: 'agent_turn_start',
  AGENT_TOKEN: 'agent_token',
  AGENT_TURN_END: 'agent_turn_end',
  TOOL_CALL: 'tool_call',
  TOOL_RESULT: 'tool_result',
  CONCLUSION_START: 'conclusion_start',
  CONCLUSION_TOKEN: 'conclusion_token',
  CONCLUSION_END: 'conclusion_end',
  ERROR: 'error',
  DONE: 'done',
}

export default function ChatPage() {
  const agents = useStore((s) => s.agents)
  const discussion = useStore((s) => s.discussion)
  const setDiscussion = useStore((s) => s.setDiscussion)
  const appendEvent = useStore((s) => s.appendEvent)

  const [input, setInput] = useState('')
  const [isRunning, setIsRunning] = useState(false)
  const stopRef = useRef(null)
  const bottomRef = useRef(null)
  const textareaRef = useRef(null)

  // Auto-scroll
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [discussion?.events?.length])

  const handleSubmit = useCallback(() => {
    if (!input.trim() || isRunning || !agents.length) return

    setIsRunning(true)
    setDiscussion({ events: [], status: 'running', userMessage: input.trim() })

    const payload = {
      user_message: input.trim(),
      agents,
    }
    setInput('')

    stopRef.current = streamDiscussion(
      payload,
      (event) => appendEvent(event),
      () => {
        setIsRunning(false)
        setDiscussion((prev) => prev ? { ...prev, status: 'done' } : prev)
      },
      (err) => {
        appendEvent({ type: 'error', content: err.message })
        setIsRunning(false)
      }
    )
  }, [input, isRunning, agents, setDiscussion, appendEvent])

  const handleStop = () => {
    stopRef.current?.()
    setIsRunning(false)
  }

  const handleKey = (e) => {
    if (e.key === 'Enter' && (e.metaKey || e.ctrlKey)) handleSubmit()
  }

  return (
    <div className="chat-page">
      {/* ── Header ─────────────────────────────────────────────────────── */}
      <div className="page-header">
        <div>
          <div className="page-title">Discussion</div>
          <div className="page-subtitle">
            {agents.length} agent{agents.length !== 1 ? 's' : ''} in fleet ·{' '}
            {agents[agents.length - 1]?.name || 'last agent'} will conclude
          </div>
        </div>
        {agents.length > 0 && (
          <div style={{ display: 'flex', gap: 6 }}>
            {agents.map((a) => (
              <AgentPill key={a.id} agent={a} />
            ))}
          </div>
        )}
      </div>

      {/* ── Stream area ────────────────────────────────────────────────── */}
      <div className="chat-stream">
        {!discussion && (
          <EmptyState agents={agents} />
        )}

        {discussion && (
          <>
            {/* User message */}
            <div className="user-message fade-in">
              <div className="user-message-label">YOU</div>
              <div className="user-message-text">{discussion.userMessage}</div>
            </div>

            {/* Events */}
            <DiscussionFeed events={discussion.events} isRunning={isRunning} />
          </>
        )}

        <div ref={bottomRef} />
      </div>

      <div style={{ position: 'fixed', bottom: 10, right: 10, fontSize: 10, color: 'var(--text-muted)', background: 'black', padding: 4, zIndex: 1000 }}>
        Events: {discussion?.events?.length || 0} | Status: {discussion?.status}
      </div>

      {/* ── Input ──────────────────────────────────────────────────────── */}
      <div className="chat-input-area">
        <div className="chat-input-box">
          <textarea
            ref={textareaRef}
            className="chat-textarea"
            placeholder="Ask Lyra anything… ⌘↵ to send"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKey}
            disabled={isRunning}
            rows={3}
          />
          <div className="chat-input-actions">
            <span className="chat-hint">⌘↵ send</span>
            {isRunning ? (
              <Button variant="danger" size="sm" onClick={handleStop}>
                <StopCircle size={13} /> Stop
              </Button>
            ) : (
              <Button
                variant="amber"
                size="sm"
                onClick={handleSubmit}
                disabled={!input.trim() || !agents.length}
              >
                <Send size={13} /> Send
              </Button>
            )}
          </div>
        </div>
        {!agents.length && (
          <p className="chat-warn">⚠ Add agents in the Agent Fleet tab before sending</p>
        )}
      </div>
    </div>
  )
}

// ── Discussion Feed ────────────────────────────────────────────────────────────
function DiscussionFeed({ events, isRunning }) {
  // Group events into logical blocks
  const blocks = groupEvents(events)

  return (
    <div className="discussion-feed">
      {blocks.map((block, i) => (
        <Block key={i} block={block} />
      ))}
      {isRunning && blocks.length === 0 && (
        <div className="thinking-row">
          <Spinner size={12} />
          <span>Supervisor routing…</span>
        </div>
      )}
    </div>
  )
}

function Block({ block }) {
  if (block.type === 'supervisor') return <SupervisorBlock block={block} />
  if (block.type === 'agent') return <AgentBlock block={block} />
  if (block.type === 'conclusion') return <ConclusionBlock block={block} />
  if (block.type === 'error') return <ErrorBlock block={block} />
  return null
}

function SupervisorBlock({ block }) {
  const [expanded, setExpanded] = useState(false)
  if (!block.messages.length) return null
  return (
    <div className="supervisor-block fade-in">
      <button className="supervisor-toggle" onClick={() => setExpanded(!expanded)}>
        <Brain size={11} />
        <span>Supervisor Brain</span>
        <span className="supervisor-count">{block.messages.length} thoughts</span>
        <ChevronDown size={11} style={{ marginLeft: 'auto', transform: expanded ? 'rotate(180deg)' : 'none', transition: 'transform 0.2s' }} />
      </button>
      {expanded && (
        <div className="supervisor-messages">
          {block.messages.map((m, i) => (
            <div key={i} className={`supervisor-msg supervisor-msg-${m.subtype}`}>
              {m.subtype === 'db_access' && <span className="db-tag">{m.db_id || 'db'}</span>}
              {m.content}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

function AgentBlock({ block }) {
  const color = PROVIDER_COLORS[block.provider] || '#888'
  const [toolsOpen, setToolsOpen] = useState(false)

  return (
    <div className="agent-block fade-in">
      <div className="agent-header">
        <span className="agent-dot" style={{ background: color }} />
        <span className="agent-name">{block.agentName}</span>
        <span className="agent-provider">{block.provider}</span>
        <span className="agent-model mono">{block.model}</span>
        {block.tools.length > 0 && (
          <button className="tools-toggle" onClick={() => setToolsOpen(!toolsOpen)}>
            <Wrench size={10} />
            {block.tools.length} tool{block.tools.length !== 1 ? 's' : ''}
          </button>
        )}
        {block.streaming && <Spinner size={11} />}
      </div>

      {toolsOpen && block.tools.length > 0 && (
        <div className="tools-panel">
          {block.tools.map((t, i) => (
            <div key={i} className="tool-item">
              <span className="tool-name">{t.name}</span>
              {t.result && <span className="tool-result">{t.result.slice(0, 120)}{t.result.length > 120 ? '…' : ''}</span>}
            </div>
          ))}
        </div>
      )}

      <div className="agent-content discussion-text">
        {block.content || (block.streaming ? <span className="cursor-blink">▍</span> : null)}
      </div>
    </div>
  )
}

function ConclusionBlock({ block }) {
  return (
    <div className="conclusion-block fade-in">
      <div className="conclusion-header">
        <div className="conclusion-label-row">
          <span className="conclusion-badge">FINAL ANSWER</span>
          <span className="conclusion-agent">{block.agentName}</span>
          {block.streaming && <Spinner size={12} />}
        </div>
      </div>
      <div className="conclusion-content">
        <div className="md-content conclusion-md">
          <ReactMarkdown remarkPlugins={[remarkGfm]}>
            {block.content || (block.streaming ? '▍' : '')}
          </ReactMarkdown>
        </div>
      </div>
    </div>
  )
}

function ErrorBlock({ block }) {
  return (
    <div className="error-block fade-in">
      ⚠ {block.content}
    </div>
  )
}

// ── Group raw events into renderable blocks ────────────────────────────────────
function groupEvents(events) {
  if (!events) return []
  const blocks = []
  let supervisorBlock = null
  let agentBlock = null
  let conclusionBlock = null

  try {
    for (const ev of events) {
      if (!ev || !ev.type) continue
      switch (ev.type) {
        case 'supervisor_thinking':
        case 'supervisor_db_access':
          if (!supervisorBlock) {
            supervisorBlock = { type: 'supervisor', messages: [] }
            blocks.push(supervisorBlock)
          }
          if (ev.content && ev.content !== '__db_queries__') {
            supervisorBlock.messages.push({
              subtype: ev.type === 'supervisor_db_access' ? 'db_access' : 'thinking',
              content: ev.content,
              db_id: ev.metadata?.db_id,
            })
          }
          break

        case 'agent_turn_start':
          agentBlock = {
            type: 'agent',
            agentId: ev.agent_id,
            agentName: ev.agent_name,
            provider: ev.metadata?.provider,
            model: ev.metadata?.model,
            content: '',
            streaming: true,
            tools: [],
          }
          blocks.push(agentBlock)
          break

        case 'agent_token':
          if (agentBlock && agentBlock.agentId === ev.agent_id) {
            agentBlock.content += ev.content || ''
          }
          break

        case 'agent_turn_end':
          if (agentBlock && agentBlock.agentId === ev.agent_id) {
            agentBlock.streaming = false
          }
          agentBlock = null
          break

        case 'tool_call':
          if (agentBlock) {
            agentBlock.tools.push({ name: ev.content, args: ev.metadata?.args, result: null })
          }
          break

        case 'tool_result':
          if (agentBlock && agentBlock.tools.length) {
            agentBlock.tools[agentBlock.tools.length - 1].result = ev.content
          }
          break

        case 'conclusion_start':
          conclusionBlock = {
            type: 'conclusion',
            agentId: ev.agent_id,
            agentName: ev.agent_name,
            content: '',
            streaming: true,
          }
          blocks.push(conclusionBlock)
          break

        case 'conclusion_token':
          if (conclusionBlock) {
            conclusionBlock.content += ev.content || ''
          }
          break

        case 'conclusion_end':
          if (conclusionBlock) conclusionBlock.streaming = false
          break

        case 'error':
          blocks.push({ type: 'error', content: ev.content })
          break
      }
    }
  } catch (err) {
    console.error('Error in groupEvents:', err, { events })
    blocks.push({ type: 'error', content: `UI Process Error: ${err.message}` })
  }

  return blocks
}

// ── Sub-components ────────────────────────────────────────────────────────────
function AgentPill({ agent }) {
  const color = PROVIDER_COLORS[agent.provider] || '#888'
  return (
    <div className="agent-pill" style={{ borderColor: color + '44' }}>
      <span style={{ width: 6, height: 6, borderRadius: '50%', background: color, flexShrink: 0 }} />
      <span style={{ fontSize: 11, color: 'var(--text-dim)' }}>{agent.name}</span>
    </div>
  )
}

function EmptyState({ agents }) {
  return (
    <div className="empty-state">
      <div className="empty-icon">
        <Brain size={32} color="var(--amber-dim)" />
      </div>
      <div className="empty-title">Fleet Standing By</div>
      <div className="empty-sub">
        {agents.length === 0
          ? 'Add agents in the Agent Fleet tab, then ask anything.'
          : `${agents.length} agent${agents.length !== 1 ? 's' : ''} ready. The last agent (${agents[agents.length - 1]?.name}) will give the final answer.`}
      </div>
      {agents.length > 0 && (
        <div className="empty-agents">
          {agents.map((a, i) => (
            <div key={a.id} className="empty-agent-row">
              <span style={{
                width: 8, height: 8, borderRadius: '50%', flexShrink: 0,
                background: PROVIDER_COLORS[a.provider] || '#888',
              }} />
              <span style={{ color: 'var(--text-mid)', fontSize: 12 }}>{a.name}</span>
              <span style={{ color: 'var(--text-muted)', fontSize: 11, marginLeft: 4 }}>
                ({a.max_turns} turn{a.max_turns !== 1 ? 's' : ''})
              </span>
              {i === agents.length - 1 && (
                <span style={{ fontSize: 10, color: 'var(--amber-mid)', marginLeft: 4 }}>← concludes</span>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
