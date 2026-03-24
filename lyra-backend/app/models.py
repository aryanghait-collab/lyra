from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, Literal, Any
from enum import Enum


# ─── Enums ────────────────────────────────────────────────────────────────────

class Provider(str, Enum):
    OPENAI = "openai"
    CLAUDE = "claude"
    GEMINI = "gemini"


class OpenAIModel(str, Enum):
    GPT4O = "gpt-4o"
    GPT4O_MINI = "gpt-4o-mini"
    GPT4_TURBO = "gpt-4-turbo"
    GPT4 = "gpt-4"
    O1 = "o1"
    O1_MINI = "o1-mini"
    O3_MINI = "o3-mini"


class ClaudeModel(str, Enum):
    CLAUDE_SONNET_4 = "claude-sonnet-4-5"
    CLAUDE_OPUS_4 = "claude-opus-4-5"
    CLAUDE_HAIKU = "claude-haiku-4-5-20251001"
    CLAUDE_SONNET_35 = "claude-3-5-sonnet-20241022"
    CLAUDE_HAIKU_35 = "claude-3-5-haiku-20241022"


class GeminiModel(str, Enum):
    GEMINI_2_FLASH = "gemini-flash-latest"
    GEMINI_15_PRO = "gemini-pro-latest"
    GEMINI_15_FLASH = "gemini-flash-lite-latest"
    GEMINI_2_FLASH_THINKING = "gemini-2.5-flash"


# ─── Agent Config ─────────────────────────────────────────────────────────────

class AgentConfig(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str                          # unique slug, e.g. "analyst-1"
    name: str                        # display name
    provider: Provider
    model: str                       # model string
    system_instruction: str          # role / persona
    max_turns: int = Field(3, ge=1, le=10)  # how many times this agent speaks
    temperature: float = Field(0.7, ge=0.0, le=2.0)
    use_web_search: bool = False
    use_tools: bool = True


# ─── Database Config ──────────────────────────────────────────────────────────

class DatabaseCreate(BaseModel):
    id: str               # slug, e.g. "personality"
    name: str             # display name
    description: str      # what it contains — supervisor reads this
    collection_name: str  # ChromaDB collection


class DatabaseInfo(DatabaseCreate):
    document_count: int = 0


class DocumentAdd(BaseModel):
    db_id: str
    content: str
    metadata: dict[str, Any] = {}
    doc_id: Optional[str] = None


class DocumentQuery(BaseModel):
    db_id: str
    query: str
    n_results: int = 5


# ─── Discussion ───────────────────────────────────────────────────────────────

class DiscussionRequest(BaseModel):
    user_message: str
    agents: list[AgentConfig]
    session_id: Optional[str] = None


# ─── Stream Events ────────────────────────────────────────────────────────────

class StreamEventType(str, Enum):
    SUPERVISOR_THINKING = "supervisor_thinking"
    SUPERVISOR_DB_ACCESS = "supervisor_db_access"
    AGENT_TURN_START = "agent_turn_start"
    AGENT_TOKEN = "agent_token"
    AGENT_TURN_END = "agent_turn_end"
    TOOL_CALL = "tool_call"
    TOOL_RESULT = "tool_result"
    CONCLUSION_START = "conclusion_start"
    CONCLUSION_TOKEN = "conclusion_token"
    CONCLUSION_END = "conclusion_end"
    ERROR = "error"
    DONE = "done"


class StreamEvent(BaseModel):
    type: StreamEventType
    agent_id: Optional[str] = None
    agent_name: Optional[str] = None
    content: Optional[str] = None
    metadata: dict[str, Any] = {}
