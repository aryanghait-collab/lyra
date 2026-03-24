"""
Anthropic Claude agent — streaming with tool use.
"""
import json
from typing import AsyncIterator
import anthropic
from app.config import settings
from app.models import AgentConfig, StreamEvent, StreamEventType
from app.tools.basic_tools import TOOL_DEFINITIONS, execute_tool


def _anthropic_tools(agent: AgentConfig) -> list[dict]:
    if not agent.use_tools:
        return []
    tools = []
    for t in TOOL_DEFINITIONS:
        tools.append({
            "name": t["name"],
            "description": t["description"],
            "input_schema": t["parameters"],
        })
    return tools


async def run_claude_agent(
    agent: AgentConfig,
    messages: list[dict],
    context: str = "",
) -> AsyncIterator[StreamEvent]:
    client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)

    system = agent.system_instruction
    if context:
        system += f"\n\n### Relevant context from knowledge bases:\n{context}"

    # Convert OpenAI-style messages to Anthropic format
    anthropic_messages = []
    for m in messages:
        role = "user" if m["role"] == "user" else "assistant"
        anthropic_messages.append({"role": role, "content": m["content"]})

    tools = _anthropic_tools(agent)
    kwargs = dict(
        model=agent.model,
        max_tokens=2048,
        system=system,
        messages=anthropic_messages,
        temperature=agent.temperature,
    )
    if tools:
        kwargs["tools"] = tools

    full_content = ""

    async with client.messages.stream(**kwargs) as stream:
        async for event in stream:
            if hasattr(event, "type"):
                if event.type == "content_block_delta":
                    delta = event.delta
                    if hasattr(delta, "text"):
                        full_content += delta.text
                        yield StreamEvent(
                            type=StreamEventType.AGENT_TOKEN,
                            agent_id=agent.id,
                            agent_name=agent.name,
                            content=delta.text,
                        )

        # Check for tool use in final message
        final_msg = await stream.get_final_message()

    # Handle tool calls
    tool_use_blocks = [b for b in final_msg.content if b.type == "tool_use"]
    if tool_use_blocks:
        for tb in tool_use_blocks:
            yield StreamEvent(
                type=StreamEventType.TOOL_CALL,
                agent_id=agent.id,
                agent_name=agent.name,
                content=tb.name,
                metadata={"args": tb.input},
            )
            result = await execute_tool(tb.name, tb.input)
            yield StreamEvent(
                type=StreamEventType.TOOL_RESULT,
                agent_id=agent.id,
                agent_name=agent.name,
                content=result[:1000],
                metadata={"tool": tb.name},
            )

            # Follow-up with tool result
            follow_messages = anthropic_messages + [
                {"role": "assistant", "content": final_msg.content},
                {"role": "user", "content": [
                    {"type": "tool_result", "tool_use_id": tb.id, "content": result}
                ]},
            ]
            follow_kwargs = {**kwargs, "messages": follow_messages}
            async with client.messages.stream(**follow_kwargs) as follow_stream:
                async for fevent in follow_stream:
                    if hasattr(fevent, "type") and fevent.type == "content_block_delta":
                        delta = fevent.delta
                        if hasattr(delta, "text"):
                            full_content += delta.text
                            yield StreamEvent(
                                type=StreamEventType.AGENT_TOKEN,
                                agent_id=agent.id,
                                agent_name=agent.name,
                                content=delta.text,
                            )


def get_claude_models() -> list[dict]:
    return [
        {"id": "claude-sonnet-4-5", "name": "Claude Sonnet 4.5", "description": "Latest Sonnet — smart & fast"},
        {"id": "claude-opus-4-5", "name": "Claude Opus 4.5", "description": "Most powerful Claude"},
        {"id": "claude-haiku-4-5-20251001", "name": "Claude Haiku 4.5", "description": "Fastest Claude"},
        {"id": "claude-3-5-sonnet-20241022", "name": "Claude 3.5 Sonnet", "description": "Balanced & capable"},
        {"id": "claude-3-5-haiku-20241022", "name": "Claude 3.5 Haiku", "description": "Ultra-fast"},
    ]
