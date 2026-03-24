import { useState } from 'react'
import { Plus, Trash2, GripVertical, ChevronDown, ChevronUp, Copy } from 'lucide-react'
import { useStore, PROVIDER_COLORS } from '../store'
import { Button, Input, Textarea, Select, Toggle } from '../components/UI'
import '../styles/agents.css'

const PROVIDERS = [
  { value: 'openai', label: 'OpenAI' },
  { value: 'claude', label: 'Claude (Anthropic)' },
  { value: 'gemini', label: 'Gemini (Google)' },
]

export default function AgentsPage() {
  const agents = useStore((s) => s.agents)
  const models = useStore((s) => s.models)
  const addAgent = useStore((s) => s.addAgent)
  const removeAgent = useStore((s) => s.removeAgent)
  const updateAgent = useStore((s) => s.updateAgent)
  const reorderAgents = useStore((s) => s.reorderAgents)

  const [expandedId, setExpandedId] = useState(null)
  const [dragIdx, setDragIdx] = useState(null)
  const [dragOverIdx, setDragOverIdx] = useState(null)

  const getModelsForProvider = (provider) => {
    if (!models) return []
    const list = models[provider] || []
    return list.map((m) => ({ value: m.id, label: m.name }))
  }

  const handleDragStart = (i) => setDragIdx(i)
  const handleDragOver = (e, i) => { e.preventDefault(); setDragOverIdx(i) }
  const handleDrop = (i) => {
    if (dragIdx === null || dragIdx === i) { setDragIdx(null); setDragOverIdx(null); return }
    const next = [...agents]
    const [moved] = next.splice(dragIdx, 1)
    next.splice(i, 0, moved)
    reorderAgents(next)
    setDragIdx(null)
    setDragOverIdx(null)
  }

  const duplicateAgent = (agent) => {
    const { nanoid } = window // fallback
    const copy = { ...agent, id: Math.random().toString(36).slice(2, 8), name: agent.name + ' Copy' }
    reorderAgents([...agents, copy])
  }

  return (
    <div className="page-layout">
      <div className="page-header">
        <div>
          <div className="page-title">Agent Fleet</div>
          <div className="page-subtitle">
            Drag to reorder · Last agent in list is the concluder
          </div>
        </div>
        <Button variant="amber" size="md" onClick={addAgent}>
          <Plus size={14} /> Add Agent
        </Button>
      </div>

      <div className="page-body">
        {agents.length === 0 && (
          <div className="agents-empty">
            <p>No agents yet. Add one to get started.</p>
            <Button variant="default" onClick={addAgent}><Plus size={14} /> Add your first agent</Button>
          </div>
        )}

        <div className="agents-list">
          {agents.map((agent, i) => (
            <div
              key={agent.id}
              draggable
              onDragStart={() => handleDragStart(i)}
              onDragOver={(e) => handleDragOver(e, i)}
              onDrop={() => handleDrop(i)}
              onDragEnd={() => { setDragIdx(null); setDragOverIdx(null) }}
              className={`agent-card ${dragOverIdx === i ? 'drag-over' : ''} ${dragIdx === i ? 'dragging' : ''}`}
            >
              {/* Card Header */}
              <div className="agent-card-header">
                <div className="agent-drag-handle"><GripVertical size={14} /></div>

                <span className="agent-index">
                  {i === agents.length - 1 ? '★' : `${i + 1}`}
                </span>

                <div className="agent-card-dot" style={{ background: PROVIDER_COLORS[agent.provider] || '#888' }} />

                <div className="agent-card-info">
                  <span className="agent-card-name">{agent.name}</span>
                  <span className="agent-card-meta">
                    {agent.provider} · {agent.model} · {agent.max_turns} turn{agent.max_turns !== 1 ? 's' : ''}
                    {agent.use_web_search && ' · 🌐'}
                  </span>
                </div>

                {i === agents.length - 1 && (
                  <span className="concluder-badge">Concluder</span>
                )}

                <div className="agent-card-actions">
                  <button className="icon-btn" onClick={() => duplicateAgent(agent)} title="Duplicate">
                    <Copy size={13} />
                  </button>
                  <button className="icon-btn icon-btn-danger" onClick={() => removeAgent(agent.id)} title="Remove">
                    <Trash2 size={13} />
                  </button>
                  <button className="icon-btn" onClick={() => setExpandedId(expandedId === agent.id ? null : agent.id)}>
                    {expandedId === agent.id ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
                  </button>
                </div>
              </div>

              {/* Expanded editor */}
              {expandedId === agent.id && (
                <AgentEditor
                  agent={agent}
                  modelOptions={getModelsForProvider(agent.provider)}
                  onChange={(patch) => updateAgent(agent.id, patch)}
                  onClose={() => setExpandedId(null)}
                />
              )}
            </div>
          ))}
        </div>

        {agents.length > 0 && (
          <div className="fleet-summary">
            <div className="fleet-summary-title">Discussion Flow</div>
            <div className="fleet-flow">
              {agents.map((a, i) => (
                <div key={a.id} className="fleet-flow-step">
                  <div className="fleet-flow-dot" style={{ borderColor: PROVIDER_COLORS[a.provider] || '#888' }}>
                    <div style={{ width: 6, height: 6, borderRadius: '50%', background: PROVIDER_COLORS[a.provider] || '#888' }} />
                  </div>
                  <div className="fleet-flow-info">
                    <span className="fleet-flow-name">{a.name}</span>
                    <span className="fleet-flow-turns">{a.max_turns}×</span>
                  </div>
                  {i < agents.length - 1 && <div className="fleet-flow-arrow">→</div>}
                  {i === agents.length - 1 && <div className="fleet-flow-conclude">CONCLUDE</div>}
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}

function AgentEditor({ agent, modelOptions, onChange, onClose }) {
  return (
    <div className="agent-editor">
      <div className="agent-editor-grid">
        <Input
          label="Agent Name"
          value={agent.name}
          onChange={(e) => onChange({ name: e.target.value })}
          placeholder="e.g. Strategist"
        />
        <Select
          label="Provider"
          value={agent.provider}
          onChange={(e) => {
            const provider = e.target.value
            // reset model to first available
            const defaultModels = { openai: 'gpt-4o-mini', claude: 'claude-3-5-haiku-20241022', gemini: 'gemini-2.0-flash' }
            onChange({ provider, model: defaultModels[provider] })
          }}
          options={PROVIDERS}
        />
        <Select
          label="Model"
          value={agent.model}
          onChange={(e) => onChange({ model: e.target.value })}
          options={modelOptions.length ? modelOptions : [{ value: agent.model, label: agent.model }]}
        />
        <div className="agent-editor-col">
          <Input
            label="Max Turns"
            type="number"
            min={1} max={10}
            value={agent.max_turns}
            onChange={(e) => onChange({ max_turns: parseInt(e.target.value) || 1 })}
          />
        </div>
        <div className="agent-editor-col">
          <div className="input-wrap">
            <label className="input-label">Temperature ({agent.temperature})</label>
            <input
              type="range" min="0" max="2" step="0.05"
              value={agent.temperature}
              onChange={(e) => onChange({ temperature: parseFloat(e.target.value) })}
              className="range-input"
            />
          </div>
        </div>
      </div>

      <Textarea
        label="System Instruction (Role)"
        value={agent.system_instruction}
        onChange={(e) => onChange({ system_instruction: e.target.value })}
        placeholder="Describe this agent's role, persona, and expertise…"
        style={{ minHeight: 100 }}
      />

      <div className="agent-toggles">
        <Toggle
          label="Web Search"
          checked={agent.use_web_search}
          onChange={(v) => onChange({ use_web_search: v })}
        />
        <Toggle
          label="Tools (calc, datetime, summarize)"
          checked={agent.use_tools}
          onChange={(v) => onChange({ use_tools: v })}
        />
      </div>

      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: 16, paddingTop: 16, borderTop: '1px solid var(--border-dim)' }}>
        <span style={{ fontSize: 11, color: 'var(--text-dim)', fontStyle: 'italic' }}>
          ✓ Changes are auto-saved instantly
        </span>
        <Button variant="default" size="sm" onClick={onClose}>
          Close Panel
        </Button>
      </div>
    </div>
  )
}
