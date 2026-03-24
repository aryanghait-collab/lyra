"""
Google Gemini agent — streaming with function calling.
"""
import json
from typing import AsyncIterator
import google.generativeai as genai
from google.generativeai.types import FunctionDeclaration, Tool
import asyncio
from app.config import settings
from app.models import AgentConfig, StreamEvent, StreamEventType
from app.tools.basic_tools import TOOL_DEFINITIONS, execute_tool


def _gemini_tools(agent: AgentConfig):
    if not agent.use_tools:
        return None
    declarations = []
    for t in TOOL_DEFINITIONS:
        params = t["parameters"]
        # Convert JSON Schema to Gemini format
        properties = {}
        for pname, pdef in params.get("properties", {}).items():
            properties[pname] = {"type": pdef.get("type", "string").upper(),
                                  "description": pdef.get("description", "")}
        declarations.append(FunctionDeclaration(
            name=t["name"],
            description=t["description"],
            parameters={
                "type": "OBJECT",
                "properties": properties,
                "required": params.get("required", []),
            },
        ))
    return [Tool(function_declarations=declarations)] if declarations else None


async def run_gemini_agent(
    agent: AgentConfig,
    messages: list[dict],
    context: str = "",
) -> AsyncIterator[StreamEvent]:
    genai.configure(api_key=settings.google_api_key)

    system = agent.system_instruction
    if context:
        system += f"\n\n### Relevant context from knowledge bases:\n{context}"

    model = genai.GenerativeModel(
        model_name=agent.model,
        system_instruction=system,
        tools=_gemini_tools(agent),
        generation_config=genai.GenerationConfig(temperature=agent.temperature),
    )

    # Convert messages to Gemini history format
    history = []
    for m in messages[:-1]:  # all but last
        role = "user" if m["role"] == "user" else "model"
        history.append({"role": role, "parts": [m["content"]]})

    last_message = messages[-1]["content"] if messages else ""
    chat = model.start_chat(history=history or None)

    full_content = ""
    tool_calls_made = []

    try:
        response = await chat.send_message_async(last_message, stream=True)
        async for chunk in response:
            # Text tokens
            if chunk.candidates:
                for candidate in chunk.candidates:
                    if candidate.content and candidate.content.parts:
                        for part in candidate.content.parts:
                            if part.text:
                                full_content += part.text
                                yield StreamEvent(
                                    type=StreamEventType.AGENT_TOKEN,
                                    agent_id=agent.id,
                                    agent_name=agent.name,
                                    content=part.text,
                                )
                            if part.function_call:
                                tool_calls_made.append(part.function_call)
    except Exception as e:
        yield StreamEvent(type=StreamEventType.ERROR, content=f"Gemini error: {str(e)}")
        return

    # Execute tool calls
    for fc in tool_calls_made:
        tool_name = fc.name
        tool_args = dict(fc.args) if fc.args else {}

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

        # Follow-up with function response
        try:
            follow_response = await chat.send_message_async(
                genai.protos.Content(parts=[
                    genai.protos.Part(
                        function_response=genai.protos.FunctionResponse(
                            name=tool_name,
                            response={"result": result},
                        )
                    )
                ]),
                stream=True,
            )
            async for fchunk in follow_response:
                if fchunk.candidates:
                    for candidate in fchunk.candidates:
                        if candidate.content and candidate.content.parts:
                            for part in candidate.content.parts:
                                if part.text:
                                    full_content += part.text
                                    yield StreamEvent(
                                        type=StreamEventType.AGENT_TOKEN,
                                        agent_id=agent.id,
                                        agent_name=agent.name,
                                        content=part.text,
                                    )
        except Exception as e:
            yield StreamEvent(type=StreamEventType.ERROR, content=f"Gemini tool follow-up error: {str(e)}")


def get_gemini_models() -> list[dict]:
    return [
        {"id": "gemini-2.0-flash", "name": "Gemini 2.0 Flash", "description": "Latest, fastest Gemini"},
        {"id": "gemini-1.5-pro", "name": "Gemini 1.5 Pro", "description": "Large context, highly capable"},
        {"id": "gemini-1.5-flash", "name": "Gemini 1.5 Flash", "description": "Fast & efficient"},
        {"id": "gemini-2.0-flash-thinking-exp", "name": "Gemini 2.0 Flash Thinking", "description": "Experimental reasoning"},
    ]
