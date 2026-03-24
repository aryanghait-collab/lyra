"""
Discussion Orchestrator — the core pipeline:

1. Supervisor scans DBs → retrieves context
2. Each agent takes `max_turns` turns in sequence (round-robin discussion)
3. Last agent is designated the "concluder" who gives the final answer
4. Supervisor writes back new knowledge if applicable

All events are yielded as StreamEvent objects → SSE to frontend.
"""
import asyncio
import uuid
from typing import AsyncIterator
from app.models import AgentConfig, DiscussionRequest, StreamEvent, StreamEventType, Provider
from app.supervisor.brain import supervisor_decide_dbs, retrieve_context, supervisor_write_back
from app.agents.openai_agent import run_openai_agent
from app.agents.claude_agent import run_claude_agent
from app.agents.gemini_agent import run_gemini_agent
from app.database import AsyncSessionLocal, SessionLog
import json


async def _run_agent(
    agent: AgentConfig,
    messages: list[dict],
    context: str,
) -> AsyncIterator[StreamEvent]:
    if agent.provider == Provider.OPENAI:
        async for event in run_openai_agent(agent, messages, context):
            yield event
    elif agent.provider == Provider.CLAUDE:
        async for event in run_claude_agent(agent, messages, context):
            yield event
    elif agent.provider == Provider.GEMINI:
        async for event in run_gemini_agent(agent, messages, context):
            yield event


async def run_discussion(request: DiscussionRequest) -> AsyncIterator[StreamEvent]:
    session_id = request.session_id or str(uuid.uuid4())
    agents = request.agents
    user_message = request.user_message

    if not agents:
        yield StreamEvent(type=StreamEventType.ERROR, content="No agents configured.")
        return

    # ── Step 1: Supervisor DB routing ─────────────────────────────────────────
    db_queries: dict[str, str] = {}
    async for event in supervisor_decide_dbs(user_message):
        if (event.type == StreamEventType.SUPERVISOR_DB_ACCESS
                and event.content == "__db_queries__"):
            db_queries = event.metadata.get("db_queries", {})
        else:
            yield event

    context = await retrieve_context(db_queries)

    # ── Step 2: Multi-agent discussion ────────────────────────────────────────
    # Build a shared conversation thread. Each agent adds their turn.
    # Format: [{role: "user"/"assistant", content: "...", agent_id: ...}]
    conversation_history: list[dict] = [
        {"role": "user", "content": user_message}
    ]
    discussion_log: list[dict] = []

    concluder = agents[-1]
    discussion_agents = agents[:-1]

    # Round-robin: each agent speaks max_turns times
    turn_schedule = []
    if discussion_agents:
        max_turns = max(a.max_turns for a in discussion_agents)
        for turn_round in range(max_turns):
            for agent in discussion_agents:
                if turn_round < agent.max_turns:
                    turn_schedule.append(agent)

    non_concluding_turns = turn_schedule


    for agent in non_concluding_turns:
        yield StreamEvent(
            type=StreamEventType.AGENT_TURN_START,
            agent_id=agent.id,
            agent_name=agent.name,
            metadata={"provider": agent.provider, "model": agent.model},
        )

        agent_content = ""
        async for event in _run_agent(agent, conversation_history, context):
            if event.type == StreamEventType.AGENT_TOKEN:
                agent_content += event.content or ""
            yield event

        yield StreamEvent(
            type=StreamEventType.AGENT_TURN_END,
            agent_id=agent.id,
            agent_name=agent.name,
            content=agent_content,
        )

        # Add agent response to conversation history
        contribution = f"[{agent.name}]: {agent_content}"
        conversation_history.append({"role": "assistant", "content": contribution})
        discussion_log.append({"agent_id": agent.id, "name": agent.name, "content": agent_content})

    # ── Step 3: Conclusion ─────────────────────────────────────────────────────
    # Build full transcript for the concluder
    transcript = "\n\n".join(
        f"**{e['name']}**: {e['content']}" for e in discussion_log
    )
    conclude_prompt = (
        f"Based on the following discussion between agents, provide a comprehensive, "
        f"definitive final answer to the user's question.\n\n"
        f"User question: {user_message}\n\n"
        f"Discussion transcript:\n{transcript}\n\n"
        f"Provide your synthesized conclusion now."
    )
    conclude_messages = [{"role": "user", "content": conclude_prompt}]

    yield StreamEvent(
        type=StreamEventType.CONCLUSION_START,
        agent_id=concluder.id,
        agent_name=concluder.name,
        metadata={"provider": concluder.provider, "model": concluder.model},
    )

    conclusion_text = ""
    async for event in _run_agent(concluder, conclude_messages, context):
        if event.type == StreamEventType.AGENT_TOKEN:
            conclusion_text += event.content or ""
            yield StreamEvent(
                type=StreamEventType.CONCLUSION_TOKEN,
                agent_id=concluder.id,
                agent_name=concluder.name,
                content=event.content,
            )
        elif event.type not in (StreamEventType.AGENT_TURN_START, StreamEventType.AGENT_TURN_END):
            yield event  # pass tool calls through

    yield StreamEvent(
        type=StreamEventType.CONCLUSION_END,
        agent_id=concluder.id,
        agent_name=concluder.name,
        content=conclusion_text,
    )

    # ── Step 4: Supervisor write-back ─────────────────────────────────────────
    async for event in supervisor_write_back(
        user_message=user_message,
        conclusion=conclusion_text,
        discussion_summary=transcript[:1000],
    ):
        yield event

    # ── Step 5: Persist session log ───────────────────────────────────────────
    async with AsyncSessionLocal() as db:
        log = SessionLog(
            id=session_id,
            user_message=user_message,
            agents_config=[a.model_dump() for a in agents],
            discussion_log=discussion_log,
            conclusion=conclusion_text,
        )
        db.add(log)
        await db.commit()

    yield StreamEvent(type=StreamEventType.DONE, metadata={"session_id": session_id})
