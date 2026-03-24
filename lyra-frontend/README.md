# Lyra Frontend — React + Vite

Intelligence Center UI for the Lyra AI Fleet backend.

## Stack
- **React 18** + **Vite 6**
- **Zustand** — global state (agents fleet, discussion, databases)
- **React Router v6** — client-side routing
- **react-markdown** + **remark-gfm** — conclusion rendering
- **lucide-react** — icons
- Pure CSS — no UI framework, full design control

## Design Aesthetic
Dark intelligence-center. Deep black (#080808) base, amber gold (#f0a500) accents,  
Syne display font + DM Sans body + JetBrains Mono for code/labels.

Discussion turns render in **gray** (dim, supporting).  
The final conclusion renders in a **gold-bordered highlighted panel** with full white text.

## Pages
| Route | Purpose |
|-------|---------|
| `/` | Live discussion — SSE stream, agent bubbles, conclusion panel |
| `/agents` | Fleet builder — add/remove/reorder agents, set provider/model/role |
| `/databases` | Knowledge DB manager — create, add documents, semantic search |
| `/sessions` | History — browse past discussions, view conclusions |

## Quick Start

```bash
# Install deps
npm install

# Start dev server (proxies /api → localhost:8000)
npm run dev

# Build for production
npm run build
```

## SSE Event Rendering

| Event Type | Visual |
|-----------|--------|
| `supervisor_thinking` / `supervisor_db_access` | Collapsible gray brain panel |
| `agent_turn_start/token/end` | Gray bordered bubble with streaming text |
| `tool_call` / `tool_result` | Expandable tool panel inside agent bubble |
| `conclusion_start/token/end` | **Amber-bordered lit panel, white markdown text** |
| `error` | Red error banner |
| `done` | Stream complete, session ID captured |

## Production Deployment

Set `VITE_API_URL=https://your-backend.com` in `.env` before building.

```bash
VITE_API_URL=https://api.yourdomain.com npm run build
# Serve the dist/ folder with any static host (Nginx, Vercel, Netlify, etc.)
```
