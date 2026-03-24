import { create } from 'zustand'
import { nanoid } from 'nanoid'
import { api } from '../utils/api'

// ── Default agent templates ───────────────────────────────────────────────────
export const PROVIDER_COLORS = {
  openai: '#10a37f',
  claude: '#d4842a',
  gemini: '#4285f4',
}

export const DEFAULT_AGENTS = [
  {
    id: 'analyst',
    name: 'Analyst',
    provider: 'gemini',
    model: 'gemini-flash-lite-latest',
    system_instruction: 'You are a sharp data analyst. Break down problems with logic and evidence. Be concise and cite specifics. (If the user just says "hi", respond briefly and normally without over-analyzing).',
    max_turns: 2,
    temperature: 0.5,
    use_web_search: false,
    use_tools: true,
  },
  {
    id: 'strategist',
    name: 'Strategist',
    provider: 'gemini',
    model: 'gemini-flash-lite-latest',
    system_instruction: 'You are a seasoned business strategist. Think in systems, second-order effects, and long-term consequences. Challenge assumptions. (If the user just says "hi", respond briefly and normally without over-analyzing).',
    max_turns: 2,
    temperature: 0.7,
    use_web_search: false,
    use_tools: true,
  },
  {
    id: 'lyra',
    name: 'Lyra',
    provider: 'gemini',
    model: 'gemini-flash-latest',
    system_instruction: 'You are Lyra, the user\'s AI chief of staff. You know their business, goals, and context deeply. Synthesize the discussion into a clear, actionable final answer. Be decisive. (If the user just says "hi", just say hello!).',
    max_turns: 1,
    temperature: 0.6,
    use_web_search: false,
    use_tools: true,
  },
]

// ── Store ─────────────────────────────────────────────────────────────────────
export const useStore = create((set, get) => ({
  // Agents fleet
  agents: [],

  loadAgents: async () => {
    try {
      const agents = await api.getAgents()
      if (agents.length > 0) {
        set({ agents })
      } else {
        // Create defaults if empty
        const defaults = DEFAULT_AGENTS
        for (const a of defaults) await api.createAgent(a)
        set({ agents: defaults })
      }
    } catch (err) {
      console.error('Failed to load agents:', err)
    }
  },

  setAgents: (agents) => set({ agents }),

  addAgent: async () => {
    const newAgent = {
      id: nanoid(6),
      name: 'New Agent',
      provider: 'gemini',
      model: 'gemini-flash-lite-latest',
      system_instruction: 'You are a helpful AI assistant.',
      max_turns: 2,
      temperature: 0.7,
      use_web_search: false,
      use_tools: true,
    }
    set((s) => ({ agents: [...s.agents, newAgent] }))
    await api.createAgent(newAgent).catch(console.error)
  },

  updateAgent: (id, patch) => {
    // Optimistic update
    set((s) => ({
      agents: s.agents.map((a) => a.id === id ? { ...a, ...patch } : a),
    }))

    // Debounced sync to backend
    clearTimeout(window._agentSaveTimer)
    window._agentSaveTimer = setTimeout(() => {
      const current = get().agents.find(a => a.id === id)
      if (current) api.updateAgent(id, current).catch(console.error)
    }, 500)
  },

  removeAgent: async (id) => {
    set((s) => ({ agents: s.agents.filter((a) => a.id !== id) }))
    await api.deleteAgent(id).catch(console.error)
  },

  reorderAgents: async (newOrder) => {
    set({ agents: newOrder })
    await api.reorderAgents(newOrder.map(a => a.id)).catch(console.error)
  },

  // Models cache
  models: null,
  setModels: (models) => set({ models }),

  // Databases
  databases: [],
  setDatabases: (databases) => set({ databases }),

  // Active discussion
  discussion: null,      // { events: [], status: 'idle'|'running'|'done'|'error' }
  setDiscussion: (d) => set((s) => ({
    discussion: typeof d === 'function' ? d(s.discussion) : d
  })),
  appendEvent: (event) => set((s) => ({
    discussion: s.discussion
      ? { ...s.discussion, events: [...s.discussion.events, event] }
      : { events: [event], status: 'running' },
  })),

  // Sessions
  sessions: [],
  setSessions: (sessions) => set({ sessions }),
}))
