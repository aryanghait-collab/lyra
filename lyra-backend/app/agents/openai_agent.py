"""
OpenAI agent — supports streaming, tool use, and function calling.
"""
import json
import asyncio
from typing import AsyncIterator
from openai import AsyncOpenAI
from app.config import settings
from app.models import AgentConfig, StreamEvent, StreamEventType
from app.tools.basic_tools import TOOL_DEFINITIONS, execute_tool


def _openai_tools(agent: AgentConfig) -> list[dict]:
    if not agent.use_tools:
        return []
    return [{"type": "function", "function": t} for t in TOOL_DEFINITIONS]


async def run_openai_agent(
    agent: AgentConfig,
    messages: list[dict],
    context: str = "",
) -> AsyncIterator[StreamEvent]:
    client = AsyncOpenAI(api_key=settings.openai_api_key)

    system = agent.system_instruction
    if context:
        system += f"\n\n### Relevant context from knowledge bases:\n{context}"

    all_messages = [{"role": "system", "content": system}] + messages
    tools = _openai_tools(agent)
    kwargs = dict(
        model=agent.model,
        messages=all_messages,
        temperature=agent.temperature,
        stream=True,
    )
    if tools:
        kwargs["tools"] = tools
        kwargs["tool_choice"] = "auto"

    # Accumulate for tool calls
    full_content = ""
    tool_calls_accumulator: dict[int, dict] = {}

    stream = await client.chat.completions.create(**kwargs)

    async for chunk in stream:
        delta = chunk.choices[0].delta if chunk.choices else None
        if not delta:
            continue

        # Text token
        if delta.content:
            full_content += delta.content
            yield StreamEvent(
                type=StreamEventType.AGENT_TOKEN,
                agent_id=agent.id,
                agent_name=agent.name,
                content=delta.content,
            )

        # Tool call accumulation
        if delta.tool_calls:
            for tc in delta.tool_calls:
                idx = tc.index
                if idx not in tool_calls_accumulator:
                    tool_calls_accumulator[idx] = {"id": "", "name": "", "arguments": ""}
                if tc.id:
                    tool_calls_accumulator[idx]["id"] = tc.id
                if tc.function and tc.function.name:
                    tool_calls_accumulator[idx]["name"] = tc.function.name
                if tc.function and tc.function.arguments:
                    tool_calls_accumulator[idx]["arguments"] += tc.function.arguments

    # Execute tool calls
    if tool_calls_accumulator:
        for idx, tc in tool_calls_accumulator.items():
            tool_name = tc["name"]
            try:
                tool_args = json.loads(tc["arguments"])
            except Exception:
                tool_args = {}

            yield StreamEvent(
                type=StreamEventType.TOOL_CALL,
                agent_id=agent.id,
                agent_name=agent.name,
                content=tool_name,
                metadata={"args": tool_args},
            )

            result = await execute_tool(tool_name, tool_args)

            yield StreamEvent(
                type=StreamEventType.TOOL_RESULT,
                agent_id=agent.id,
                agent_name=agent.name,
                content=result[:1000],
                metadata={"tool": tool_name},
            )

            # Follow-up call with tool results
            follow_up_messages = all_messages + [
                {"role": "assistant", "content": None,
                 "tool_calls": [{"id": tc["id"], "type": "function",
                                  "function": {"name": tool_name, "arguments": tc["arguments"]}}]},
                {"role": "tool", "tool_call_id": tc["id"], "content": result},
            ]

            follow_stream = await client.chat.completions.create(
                model=agent.model,
                messages=follow_up_messages,
                temperature=agent.temperature,
                stream=True,
            )
            async for fc in follow_stream:
                fd = fc.choices[0].delta if fc.choices else None
                if fd and fd.content:
                    full_content += fd.content
                    yield StreamEvent(
                        type=StreamEventType.AGENT_TOKEN,
                        agent_id=agent.id,
                        agent_name=agent.name,
                        content=fd.content,
                    )


def get_openai_models() -> list[dict]:
    return [
        {"id": "gpt-4o", "name": "GPT-4o", "description": "Most capable multimodal model"},
        {"id": "gpt-4o-mini", "name": "GPT-4o Mini", "description": "Fast & affordable"},
        {"id": "gpt-4-turbo", "name": "GPT-4 Turbo", "description": "Large context window"},
        {"id": "gpt-4", "name": "GPT-4", "description": "Original GPT-4"},
        {"id": "o1", "name": "o1", "description": "Advanced reasoning"},
        {"id": "o1-mini", "name": "o1-mini", "description": "Fast reasoning"},
        {"id": "o3-mini", "name": "o3-mini", "description": "Latest compact reasoning"},
    ]
