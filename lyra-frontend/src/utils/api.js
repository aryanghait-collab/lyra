const BASE = import.meta.env.VITE_API_URL || '/api'

async function request(path, options = {}) {
  console.log(`API REQUEST: ${path}`, options)
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...options.headers },
    ...options,
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }))
    throw new Error(err.detail || 'Request failed')
  }
  return res.json()
}

// ── Models & Agents ────────────────────────────────────────────────────────
export const api = {
  getModels: () => request('/agents/models'),
  getTools: () => request('/agents/tools'),

  // ── Agents CRUD ────────────────────────────────────────────────────────────
  getAgents: () => request('/agents'),
  createAgent: (body) => request('/agents', { method: 'POST', body: JSON.stringify(body) }),
  updateAgent: (id, body) => request(`/agents/${id}`, { method: 'PUT', body: JSON.stringify(body) }),
  deleteAgent: (id) => request(`/agents/${id}`, { method: 'DELETE' }),
  reorderAgents: (ids) => request('/agents/reorder/batch', { method: 'PUT', body: JSON.stringify(ids) }),

  // ── Databases ──────────────────────────────────────────────────────────────
  listDatabases: () => request('/databases'),
  createDatabase: (body) => request('/databases', { method: 'POST', body: JSON.stringify(body) }),
  deleteDatabase: (id) => request(`/databases/${id}`, { method: 'DELETE' }),
  addDocument: (body) => request('/databases/documents/add', { method: 'POST', body: JSON.stringify(body) }),
  queryDatabase: (body) => request('/databases/documents/query', { method: 'POST', body: JSON.stringify(body) }),

  // ── Sessions ───────────────────────────────────────────────────────────────
  listSessions: (limit = 20) => request(`/sessions?limit=${limit}`),
  getSession: (id) => request(`/sessions/${id}`),
  deleteSession: (id) => request(`/sessions/${id}`, { method: 'DELETE' }),
}

// ── SSE Stream ────────────────────────────────────────────────────────────────
export function streamDiscussion(payload, onEvent, onDone, onError) {
  const controller = new AbortController()

  fetch(`${BASE}/discussion/stream`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
    signal: controller.signal,
  })
    .then(async (res) => {
      if (!res.ok) throw new Error(`HTTP ${res.status}`)
      const reader = res.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''

      while (true) {
        const { done, value } = await reader.read()
        if (done) break
        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split('\n')
        buffer = lines.pop() // keep incomplete line
        for (const line of lines) {
          if (!line.startsWith('data: ')) {
            console.log('Skipping line:', line)
            continue
          }
          try {
            const event = JSON.parse(line.slice(6))
            console.log('Parsed event successfully:', event)
            onEvent(event)
            if (event.type === 'done' || event.type === 'error') {
              onDone(event)
              return
            }
          } catch { }
        }
      }
      onDone(null)
    })
    .catch((err) => {
      if (err.name !== 'AbortError') onError(err)
    })

  return () => controller.abort()
}
