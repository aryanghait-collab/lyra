import json
from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from app.models import DiscussionRequest, StreamEvent
from app.streaming.orchestrator import run_discussion

router = APIRouter(prefix="/discussion", tags=["Discussion"])


@router.post("/stream")
async def stream_discussion(request: DiscussionRequest):
    """
    Stream a multi-agent discussion as Server-Sent Events (SSE).

    Each event is a JSON-encoded StreamEvent.
    Frontend should parse `data:` lines.

    Event types:
    - supervisor_thinking      → gray, italic
    - supervisor_db_access     → gray, small
    - agent_turn_start         → show agent header (gray bg)
    - agent_token              → streaming text (gray)
    - agent_turn_end           → close agent bubble
    - tool_call / tool_result  → small inline badge
    - conclusion_start         → switch to highlighted panel
    - conclusion_token         → streaming white/black text
    - conclusion_end           → final answer complete
    - done                     → session_id in metadata
    - error                    → red
    """
    async def event_generator():
        async for event in run_discussion(request):
            payload = event.model_dump_json()
            yield f"data: {payload}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",  # disable nginx buffering
        },
    )
