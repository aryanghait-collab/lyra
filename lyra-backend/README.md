# Lyra — AI Agent Fleet Backend

A FastAPI backend powering a fleet of AI agents that know everything about your business.

## Architecture

```
User Query
    │
    ▼
┌─────────────────────────────────────────┐
│         SUPERVISOR BRAIN (Claude Haiku)  │
│  • Reads query + all DB descriptions    │
│  • Decides which DBs to query           │
│  • Compiles context for agents          │
│  • After discussion → writes back new   │
│    knowledge to appropriate DBs         │
└──────────┬──────────────────────────────┘
           │ context injected into system prompts
           ▼
┌─────────────────────────────────────────┐
│         MULTI-AGENT DISCUSSION          │
│                                         │
│  Agent 1 (e.g. OpenAI / Analyst)       │
│  Agent 2 (e.g. Claude / Strategist)    │
│  Agent N (e.g. Gemini / Devil's Adv.)  │
│       ↑ round-robin, each gets         │
│         max_turns turns to speak        │
└──────────┬──────────────────────────────┘
           │
           ▼
┌─────────────────────────────────────────┐
│       CONCLUDER (last agent)            │
│  Reads full transcript → gives final   │
│  synthesized answer                     │
└─────────────────────────────────────────┘
           │
           ▼
       SSE Stream → Frontend
       (discussion grayed, answer highlighted)
```

## Knowledge Databases

Each database is a ChromaDB collection with semantic search. The Supervisor Brain reads their descriptions and decides which to query per-request.

Default databases (run `seed_lyra.py` to create):

| ID | Name | Purpose |
|----|------|---------|
| `personality` | Personality | Lyra's traits, decision style, values |
| `about_user` | About User | Your goals, preferences, context |
| `about_company` | About Company | Business ops, team, vendors, clients |
| `tone` | Tone & Style | How agents should communicate |
| `knowledge_base` | Domain Knowledge | Tech stack, SOPs, industry expertise |

Users can create unlimited custom databases via the API.

## API Endpoints

### Discussion (SSE Stream)
```
POST /discussion/stream
```
Body:
```json
{
  "user_message": "What's our Q3 strategy?",
  "session_id": "optional-uuid",
  "agents": [
    {
      "id": "analyst",
      "name": "Data Analyst",
      "provider": "openai",
      "model": "gpt-4o",
      "system_instruction": "You are a sharp data analyst...",
      "max_turns": 2,
      "temperature": 0.7,
      "use_web_search": true,
      "use_tools": true
    },
    {
      "id": "strategist",
      "name": "Strategist",
      "provider": "claude",
      "model": "claude-sonnet-4-5",
      "system_instruction": "You are a seasoned business strategist...",
      "max_turns": 2,
      "temperature": 0.8
    },
    {
      "id": "concluder",
      "name": "Lyra",
      "provider": "claude",
      "model": "claude-opus-4-5",
      "system_instruction": "You are Lyra, the user's AI chief of staff...",
      "max_turns": 1
    }
  ]
}
```

### Models
```
GET /agents/models          → all providers
GET /agents/models/openai   → OpenAI models
GET /agents/models/claude   → Claude models
GET /agents/models/gemini   → Gemini models
GET /agents/tools           → available tools
```

### Knowledge Databases
```
POST   /databases                    → create DB
GET    /databases                    → list all DBs
GET    /databases/{db_id}            → get DB info
DELETE /databases/{db_id}            → delete DB

POST   /databases/documents/add      → add/upsert document
POST   /databases/documents/query    → semantic search
```

### Sessions
```
GET    /sessions             → list past sessions
GET    /sessions/{id}        → full session log
DELETE /sessions/{id}        → delete session
```

## SSE Stream Event Types

| Event | UI Treatment |
|-------|-------------|
| `supervisor_thinking` | Gray italic header |
| `supervisor_db_access` | Gray small badge |
| `agent_turn_start` | Gray bubble header |
| `agent_token` | Gray streaming text |
| `agent_turn_end` | Close gray bubble |
| `tool_call` | Gray inline badge |
| `tool_result` | Gray inline result |
| `conclusion_start` | **Switch to highlighted panel** |
| `conclusion_token` | **White/black streaming text** |
| `conclusion_end` | Final answer complete |
| `error` | Red banner |
| `done` | Session ID in metadata |

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Configure environment
cp .env.example .env
# Edit .env with your API keys

# 3. Start the server
uvicorn main:app --reload --port 8000

# 4. Seed default databases (first time only)
python seed_lyra.py

# 5. Explore the API
open http://localhost:8000/docs
```

## Environment Variables

```env
# AI Providers (at least one required)
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
GOOGLE_API_KEY=AIza...

# Web Search (optional but recommended)
TAVILY_API_KEY=tvly-...       # https://tavily.com — free tier available
SERPER_API_KEY=...            # fallback

# App
APP_SECRET_KEY=change-me
CORS_ORIGINS=http://localhost:3000,http://localhost:5173

# Storage (defaults are fine for dev)
DATABASE_URL=sqlite+aiosqlite:///./data/lyra.db
VECTOR_DB_PATH=./data/databases
```

## Available Tools

All agents have access to:
- `web_search` — real-time web search (Tavily/Serper)
- `get_current_datetime` — current date/time
- `calculate` — safe math evaluation
- `summarize_text` — condense long text

## Data Persistence

- **SQLite** (`./data/lyra.db`): DB registry, session logs
- **ChromaDB** (`./data/databases/`): Vector embeddings for semantic search
- Both are local files — no external services needed

For production: swap `DATABASE_URL` for PostgreSQL, mount a persistent volume for `./data/`.

## Frontend Integration Example

```javascript
const response = await fetch('/discussion/stream', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ user_message: query, agents })
})

const reader = response.body.getReader()
const decoder = new TextDecoder()

while (true) {
  const { done, value } = await reader.read()
  if (done) break
  
  const lines = decoder.decode(value).split('\n')
  for (const line of lines) {
    if (!line.startsWith('data: ')) continue
    const event = JSON.parse(line.slice(6))
    
    switch (event.type) {
      case 'agent_token':
        // Append to gray discussion bubble
        appendToDiscussion(event.agent_name, event.content)
        break
      case 'conclusion_token':
        // Append to highlighted answer panel
        appendToAnswer(event.content)
        break
      case 'supervisor_db_access':
        // Show which DB was queried
        showDBBadge(event.metadata.db_id)
        break
      case 'done':
        console.log('Session:', event.metadata.session_id)
        break
    }
  }
}
```
