import { useState, useEffect } from 'react'
import { Plus, Trash2, Search, Upload, Database, FileText, ChevronDown, ChevronUp } from 'lucide-react'
import { useStore } from '../store'
import { api } from '../utils/api'
import { Button, Input, Textarea, Spinner } from '../components/UI'
import '../styles/databases.css'

export default function DatabasesPage() {
  const databases = useStore((s) => s.databases)
  const setDatabases = useStore((s) => s.setDatabases)

  const [showCreate, setShowCreate] = useState(false)
  const [activeDb, setActiveDb] = useState(null)
  const [loading, setLoading] = useState(false)

  const refresh = () => api.listDatabases().then(setDatabases).catch(() => { })

  const handleDelete = async (id) => {
    if (!confirm(`Delete database "${id}"? This cannot be undone.`)) return
    await api.deleteDatabase(id)
    refresh()
    if (activeDb === id) setActiveDb(null)
  }

  return (
    <div className="page-layout">
      <div className="page-header">
        <div>
          <div className="page-title">Knowledge Databases</div>
          <div className="page-subtitle">Lyra's permanent memory — Supervisor Brain routes queries here</div>
        </div>
        <Button variant="amber" size="md" onClick={() => setShowCreate(true)}>
          <Plus size={14} /> New Database
        </Button>
      </div>

      <div className="page-body">
        {showCreate && (
          <CreateDbForm
            onCreated={() => { setShowCreate(false); refresh() }}
            onCancel={() => setShowCreate(false)}
          />
        )}

        {databases.length === 0 && !showCreate && (
          <div className="db-empty">
            <Database size={32} color="var(--text-muted)" />
            <p>No knowledge databases yet.</p>
            <p style={{ fontSize: 12, color: 'var(--text-dim)' }}>
              Run <code>python seed_lyra.py</code> to create defaults, or add one manually.
            </p>
            <Button variant="default" onClick={() => setShowCreate(true)}>
              <Plus size={14} /> Create First Database
            </Button>
          </div>
        )}

        <div className="db-grid">
          {databases.map((db) => (
            <DbCard
              key={db.id}
              db={db}
              isActive={activeDb === db.id}
              onExpand={() => setActiveDb(activeDb === db.id ? null : db.id)}
              onDelete={() => handleDelete(db.id)}
              onRefresh={refresh}
            />
          ))}
        </div>
      </div>
    </div>
  )
}

function DbCard({ db, isActive, onExpand, onDelete, onRefresh }) {
  return (
    <div className={`db-card ${isActive ? 'db-card-active' : ''}`}>
      <div className="db-card-header" onClick={onExpand}>
        <div className="db-card-icon">
          <Database size={15} />
        </div>
        <div className="db-card-info">
          <div className="db-card-name">{db.name}</div>
          <div className="db-card-id mono">{db.id}</div>
        </div>
        <div className="db-card-count">{db.document_count} docs</div>
        <div className="db-card-actions">
          <button className="icon-btn icon-btn-danger" onClick={(e) => { e.stopPropagation(); onDelete() }}>
            <Trash2 size={13} />
          </button>
          {isActive ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
        </div>
      </div>
      <div className="db-card-desc">{db.description}</div>
      {isActive && <DbPanel db={db} onRefresh={onRefresh} />}
    </div>
  )
}

function DbPanel({ db, onRefresh }) {
  const [tab, setTab] = useState('add')
  const [docContent, setDocContent] = useState('')
  const [queryStr, setQueryStr] = useState('')
  const [queryResults, setQueryResults] = useState(null)
  const [loading, setLoading] = useState(false)
  const [msg, setMsg] = useState(null)

  const handleAdd = async () => {
    if (!docContent.trim()) return
    setLoading(true)
    console.log('handleAdd clicked', { db_id: db.id, content: docContent.trim() })
    try {
      console.log('Calling api.addDocument...')
      await api.addDocument({ db_id: db.id, content: docContent.trim() })
      setDocContent('')
      setMsg({ type: 'ok', text: 'Document added.' })
      onRefresh()
    } catch (e) {
      setMsg({ type: 'err', text: e.message })
    } finally {
      setLoading(false)
    }
  }

  const handleQuery = async () => {
    if (!queryStr.trim()) return
    setLoading(true)
    setQueryResults(null)
    try {
      const res = await api.queryDatabase({ db_id: db.id, query: queryStr.trim(), n_results: 5 })
      setQueryResults(res.results)
    } catch (e) {
      setMsg({ type: 'err', text: e.message })
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="db-panel">
      <div className="db-panel-tabs">
        {['add', 'search'].map((t) => (
          <button key={t} className={`db-tab ${tab === t ? 'db-tab-active' : ''}`} onClick={() => setTab(t)}>
            {t === 'add' ? <><Upload size={11} /> Add Document</> : <><Search size={11} /> Search</>}
          </button>
        ))}
      </div>

      {msg && (
        <div className={`db-msg db-msg-${msg.type}`}>{msg.text}</div>
      )}

      {tab === 'add' && (
        <div className="db-panel-body">
          <Textarea
            label="Document Content"
            value={docContent}
            onChange={(e) => setDocContent(e.target.value)}
            placeholder="Paste any text — facts, procedures, descriptions, context…"
            style={{ minHeight: 120 }}
          />
          <Button variant="amber" size="sm" onClick={handleAdd} disabled={!docContent.trim() || loading}>
            {loading ? <Spinner size={12} /> : <Upload size={12} />}
            Add to {db.name}
          </Button>
        </div>
      )}

      {tab === 'search' && (
        <div className="db-panel-body">
          <div style={{ display: 'flex', gap: 8 }}>
            <Input
              value={queryStr}
              onChange={(e) => setQueryStr(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleQuery()}
              placeholder="Search this database…"
              style={{ flex: 1 }}
            />
            <Button variant="default" size="md" onClick={handleQuery} disabled={!queryStr.trim() || loading}>
              {loading ? <Spinner size={12} /> : <Search size={13} />}
            </Button>
          </div>
          {queryResults && (
            <div className="db-results">
              {queryResults.length === 0
                ? <p className="db-no-results">No results found.</p>
                : queryResults.map((r, i) => (
                  <div key={i} className="db-result-item">
                    <div className="db-result-score">Score: {(r.score * 100).toFixed(0)}%</div>
                    <div className="db-result-content">{r.content}</div>
                  </div>
                ))
              }
            </div>
          )}
        </div>
      )}
    </div>
  )
}

function CreateDbForm({ onCreated, onCancel }) {
  const [form, setForm] = useState({ id: '', name: '', description: '', collection_name: '' })
  const [loading, setLoading] = useState(false)
  const [err, setErr] = useState(null)

  const setField = (k, v) => {
    setForm((f) => {
      const next = { ...f, [k]: v }
      // Auto-fill collection_name from id
      if (k === 'id') next.collection_name = v.toLowerCase().replace(/\s+/g, '_').replace(/[^a-z0-9_]/g, '')
      return next
    })
  }

  const handleCreate = async () => {
    if (!form.id || !form.name || !form.description) { setErr('ID, name, and description are required.'); return }
    setLoading(true)
    setErr(null)
    try {
      await api.createDatabase({ ...form, collection_name: form.collection_name || form.id })
      onCreated()
    } catch (e) {
      setErr(e.message)
      setLoading(false)
    }
  }

  return (
    <div className="create-db-form">
      <div className="create-db-title">New Knowledge Database</div>
      {err && <div className="db-msg db-msg-err">{err}</div>}
      <div className="create-db-grid">
        <Input label="ID (slug)" value={form.id} onChange={(e) => setField('id', e.target.value)} placeholder="e.g. vendors" />
        <Input label="Display Name" value={form.name} onChange={(e) => setField('name', e.target.value)} placeholder="e.g. Vendor Directory" />
        <Input label="Collection Name" value={form.collection_name} onChange={(e) => setField('collection_name', e.target.value)} placeholder="auto-filled from ID" />
      </div>
      <Textarea
        label="Description (Supervisor reads this to decide when to query)"
        value={form.description}
        onChange={(e) => setField('description', e.target.value)}
        placeholder="Describe what this database contains. Be specific — the Supervisor uses this to route queries correctly."
        style={{ minHeight: 80 }}
      />
      <div style={{ display: 'flex', gap: 8 }}>
        <Button variant="amber" onClick={handleCreate} disabled={loading}>
          {loading ? <Spinner size={12} /> : <Plus size={13} />} Create Database
        </Button>
        <Button variant="ghost" onClick={onCancel}>Cancel</Button>
      </div>
    </div>
  )
}
