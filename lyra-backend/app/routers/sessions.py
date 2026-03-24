"""
Sessions router — list, retrieve, and delete discussion session logs.
"""
from fastapi import APIRouter, HTTPException
from sqlalchemy import select, desc
from app.database import AsyncSessionLocal, SessionLog

router = APIRouter(prefix="/sessions", tags=["Sessions"])


@router.get("")
async def list_sessions(limit: int = 20, offset: int = 0):
    """List past discussion sessions, newest first."""
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(SessionLog)
            .order_by(desc(SessionLog.created_at))
            .limit(limit)
            .offset(offset)
        )
        rows = result.scalars().all()
    return {
        "sessions": [
            {
                "id": r.id,
                "user_message": r.user_message[:120] + "..." if len(r.user_message or "") > 120 else r.user_message,
                "agent_count": len(r.agents_config or []),
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rows
        ],
        "total": len(rows),
    }


@router.get("/{session_id}")
async def get_session(session_id: str):
    """Retrieve full session log including discussion and conclusion."""
    async with AsyncSessionLocal() as session:
        row = await session.get(SessionLog, session_id)
        if not row:
            raise HTTPException(404, f"Session '{session_id}' not found.")
    return {
        "id": row.id,
        "user_message": row.user_message,
        "agents_config": row.agents_config,
        "discussion_log": row.discussion_log,
        "conclusion": row.conclusion,
        "created_at": row.created_at.isoformat() if row.created_at else None,
    }


@router.delete("/{session_id}")
async def delete_session(session_id: str):
    """Delete a session log."""
    async with AsyncSessionLocal() as session:
        row = await session.get(SessionLog, session_id)
        if not row:
            raise HTTPException(404, f"Session '{session_id}' not found.")
        await session.delete(row)
        await session.commit()
    return {"deleted": session_id}
