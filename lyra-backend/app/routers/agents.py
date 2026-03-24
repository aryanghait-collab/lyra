"""
Agents router — provider model listings and validation.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from typing import List

from app.database import get_session, AgentProfile
from app.models import AgentConfig
from app.agents.openai_agent import get_openai_models
from app.agents.claude_agent import get_claude_models
from app.agents.gemini_agent import get_gemini_models

router = APIRouter(prefix="/agents", tags=["Agents"])

# ─── CRUD ─────────────────────────────────────────────────────────────────────

@router.get("", response_model=List[AgentConfig])
async def get_agents(db: AsyncSession = Depends(get_session)):
    """Get all user configured agents ordered by index."""
    result = await db.execute(select(AgentProfile).order_by(AgentProfile.order_index))
    agents = result.scalars().all()
    return agents

@router.post("", response_model=AgentConfig)
async def create_agent(agent: AgentConfig, db: AsyncSession = Depends(get_session)):
    """Create a new agent."""
    result = await db.execute(select(AgentProfile.order_index).order_by(AgentProfile.order_index.desc()).limit(1))
    max_order = result.scalar() or 0
    
    db_agent = AgentProfile(
        id=agent.id,
        name=agent.name,
        provider=agent.provider.value,
        model=agent.model,
        system_instruction=agent.system_instruction,
        max_turns=agent.max_turns,
        temperature=agent.temperature,
        use_web_search=agent.use_web_search,
        use_tools=agent.use_tools,
        order_index=max_order + 1
    )
    db.add(db_agent)
    await db.commit()
    return db_agent

@router.put("/reorder/batch")
async def reorder_agents(agent_ids: List[str], db: AsyncSession = Depends(get_session)):
    """Batch update order index for agents."""
    result = await db.execute(select(AgentProfile))
    agents = result.scalars().all()
    agent_map = {a.id: a for a in agents}
    
    for i, a_id in enumerate(agent_ids):
        if a_id in agent_map:
            agent_map[a_id].order_index = i
            
    await db.commit()
    return {"status": "success"}

@router.put("/{agent_id}", response_model=AgentConfig)
async def update_agent(agent_id: str, agent: AgentConfig, db: AsyncSession = Depends(get_session)):
    """Update an existing agent."""
    result = await db.execute(select(AgentProfile).where(AgentProfile.id == agent_id))
    db_agent = result.scalar_one_or_none()
    if not db_agent:
        raise HTTPException(status_code=404, detail="Agent not found")
        
    db_agent.name = agent.name
    db_agent.provider = agent.provider.value
    db_agent.model = agent.model
    db_agent.system_instruction = agent.system_instruction
    db_agent.max_turns = agent.max_turns
    db_agent.temperature = agent.temperature
    db_agent.use_web_search = agent.use_web_search
    db_agent.use_tools = agent.use_tools
    
    await db.commit()
    return db_agent

@router.delete("/{agent_id}")
async def delete_agent(agent_id: str, db: AsyncSession = Depends(get_session)):
    """Delete an agent."""
    result = await db.execute(select(AgentProfile).where(AgentProfile.id == agent_id))
    db_agent = result.scalar_one_or_none()
    if db_agent:
        await db.delete(db_agent)
        await db.commit()
    return {"status": "success"}

# ─── MODELS ───────────────────────────────────────────────────────────────────


@router.get("/models/openai")
async def openai_models():
    """List available OpenAI models."""
    return {"provider": "openai", "models": get_openai_models()}


@router.get("/models/claude")
async def claude_models():
    """List available Anthropic Claude models."""
    return {"provider": "claude", "models": get_claude_models()}


@router.get("/models/gemini")
async def gemini_models():
    """List available Google Gemini models."""
    return {"provider": "gemini", "models": get_gemini_models()}


@router.get("/models")
async def all_models():
    """List all models across all providers."""
    return {
        "openai": get_openai_models(),
        "claude": get_claude_models(),
        "gemini": get_gemini_models(),
    }


@router.get("/tools")
async def list_tools():
    """List all available tools agents can use."""
    from app.tools.basic_tools import TOOL_DEFINITIONS
    return {"tools": TOOL_DEFINITIONS}
