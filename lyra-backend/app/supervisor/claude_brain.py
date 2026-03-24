"""
Supervisor (Brain) Agent — the intelligence layer that:
  1. Reads the user query and decides WHICH knowledge DBs to query.
  2. Retrieves context and injects it into agent system prompts.
  3. After discussion, calls the concluding agent with the full transcript.
  4. Decides WHAT new data to write back into which DB (if any).

The supervisor itself uses Claude Sonnet (configurable) via direct API call —
NOT streamed, just a fast JSON decision.
"""
import json
import re
from typing import AsyncIterator
import anthropic
from app.config import settings
from app.models import StreamEvent, StreamEventType, AgentConfig
from app.databases.vector_store import (
    get_all_db_descriptions, query_database, add_document
)


# ── Decision Prompt ────────────────────────────────────────────────────────────

SUPERVISOR_SYSTEM = """You are Lyra's Supervisor Brain. You have access to a set of named knowledge databases.

Your jobs:
1. Given a user query, decide which databases to query (can be multiple or none).
2. After a discussion, decide what new knowledge (if any) to write back to which DB.

Always respond in valid JSON only. No prose outside JSON.
"""


async def supervisor_decide_dbs(user_message: str) -> AsyncIterator[StreamEvent]:
    """Yields supervisor thinking events + returns {db_id: query_string} map."""
    db_descriptions = await get_all_db_descriptions()

    if not db_descriptions:
        yield StreamEvent(type=StreamEventType.SUPERVISOR_THINKING,
                          content="No knowledge databases configured yet. Proceeding without context.")
        return

    yield StreamEvent(
        type=StreamEventType.SUPERVISOR_THINKING,
        content=f"Analysing query against {len(db_descriptions)} knowledge databases...",
    )

    prompt = f"""User query: "{user_message}"

Available knowledge databases:
{json.dumps(db_descriptions, indent=2)}

Respond with JSON:
{{
  "reasoning": "brief explanation of which DBs are relevant and why",
  "databases_to_query": {{
    "<db_id>": "<specific sub-query to run against this db>",
    ...
  }}
}}

Only include databases that are genuinely relevant. If none apply, return an empty dict."""

    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    msg = client.messages.create(
        model="claude-3-5-haiku-20241022",
        max_tokens=512,
        system=SUPERVISOR_SYSTEM,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.1,
    )
    raw = msg.content[0].text.strip()

    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        data = json.loads(match.group()) if match else {}

    reasoning = data.get("reasoning", "")
    db_queries: dict[str, str] = data.get("databases_to_query", {})

    if reasoning:
        yield StreamEvent(type=StreamEventType.SUPERVISOR_THINKING, content=reasoning)

    for db_id, sub_query in db_queries.items():
        yield StreamEvent(
            type=StreamEventType.SUPERVISOR_DB_ACCESS,
            content=f"Querying '{db_id}': {sub_query}",
            metadata={"db_id": db_id, "query": sub_query},
        )

    # Store result on the event for the orchestrator to read
    yield StreamEvent(
        type=StreamEventType.SUPERVISOR_DB_ACCESS,
        content="__db_queries__",
        metadata={"db_queries": db_queries},
    )


async def retrieve_context(db_queries: dict[str, str]) -> str:
    """Run queries against selected DBs and return compiled context string."""
    if not db_queries:
        return ""
    sections = []
    for db_id, query in db_queries.items():
        results = await query_database(db_id, query, n_results=4)
        if results:
            snippets = "\n".join(
                f"  - {r['content'][:400]}" for r in results
            )
            sections.append(f"[{db_id}]\n{snippets}")
    return "\n\n".join(sections)


async def supervisor_write_back(
    user_message: str,
    conclusion: str,
    discussion_summary: str,
) -> AsyncIterator[StreamEvent]:
    """Decides if new info should be persisted; writes back if so."""
    db_descriptions = await get_all_db_descriptions()
    if not db_descriptions:
        return

    prompt = f"""User asked: "{user_message}"

Discussion summary: {discussion_summary[:800]}
Final conclusion: {conclusion[:1200]}

Available databases:
{json.dumps(db_descriptions, indent=2)}

Should any NEW or UPDATED knowledge be stored? Respond JSON:
{{
  "writes": [
    {{"db_id": "<db_id>", "content": "<text to store>", "metadata": {{}}}}
  ]
}}
Return empty writes array if nothing new is worth persisting."""

    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    msg = client.messages.create(
        model="claude-3-5-haiku-20241022",
        max_tokens=512,
        system=SUPERVISOR_SYSTEM,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.1,
    )
    raw = msg.content[0].text.strip()
    try:
        data = json.loads(raw)
    except Exception:
        return

    for write in data.get("writes", []):
        db_id = write.get("db_id")
        content = write.get("content", "")
        metadata = write.get("metadata", {})
        if db_id and content:
            from app.models import DocumentAdd
            doc = DocumentAdd(db_id=db_id, content=content, metadata=metadata)
            await add_document(doc)
            yield StreamEvent(
                type=StreamEventType.SUPERVISOR_DB_ACCESS,
                content=f"Stored new knowledge in '{db_id}'",
                metadata={"db_id": db_id, "content_preview": content[:100]},
            )
