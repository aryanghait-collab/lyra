"""
Basic tool definitions — shared across all agent providers.
Each tool returns a string result.
"""
import json
import httpx
from datetime import datetime
from app.config import settings


TOOL_DEFINITIONS = [
    {
        "name": "web_search",
        "description": "Search the web for current information, news, market data, or any real-time facts.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query"},
                "max_results": {"type": "integer", "default": 5},
            },
            "required": ["query"],
        },
    },
    {
        "name": "get_current_datetime",
        "description": "Get the current date and time.",
        "parameters": {"type": "object", "properties": {}, "required": []},
    },
    {
        "name": "calculate",
        "description": "Evaluate a math expression safely. e.g. '120 * 0.15 + 200'",
        "parameters": {
            "type": "object",
            "properties": {
                "expression": {"type": "string", "description": "Math expression to evaluate"},
            },
            "required": ["expression"],
        },
    },
    {
        "name": "summarize_text",
        "description": "Condense a long block of text to key points.",
        "parameters": {
            "type": "object",
            "properties": {
                "text": {"type": "string"},
                "max_sentences": {"type": "integer", "default": 5},
            },
            "required": ["text"],
        },
    },
]


async def execute_tool(tool_name: str, tool_args: dict) -> str:
    try:
        if tool_name == "web_search":
            return await _web_search(tool_args.get("query", ""), tool_args.get("max_results", 5))
        elif tool_name == "get_current_datetime":
            return datetime.now().strftime("%A, %B %d %Y — %H:%M:%S")
        elif tool_name == "calculate":
            return _safe_calc(tool_args.get("expression", ""))
        elif tool_name == "summarize_text":
            return _simple_summarize(tool_args.get("text", ""), tool_args.get("max_sentences", 5))
        else:
            return f"Unknown tool: {tool_name}"
    except Exception as e:
        return f"Tool error: {str(e)}"


async def _web_search(query: str, max_results: int = 5) -> str:
    # Try Tavily first
    if settings.tavily_api_key:
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                resp = await client.post(
                    "https://api.tavily.com/search",
                    json={
                        "api_key": settings.tavily_api_key,
                        "query": query,
                        "max_results": max_results,
                        "search_depth": "basic",
                        "include_answer": True,
                    },
                )
                data = resp.json()
                results = []
                if data.get("answer"):
                    results.append(f"Summary: {data['answer']}\n")
                for r in data.get("results", [])[:max_results]:
                    results.append(f"• [{r['title']}]({r['url']})\n  {r.get('content', '')[:300]}")
                return "\n".join(results) or "No results found."
        except Exception:
            pass

    # Fallback: Serper
    if settings.serper_api_key:
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                resp = await client.post(
                    "https://google.serper.dev/search",
                    headers={"X-API-KEY": settings.serper_api_key, "Content-Type": "application/json"},
                    json={"q": query, "num": max_results},
                )
                data = resp.json()
                results = []
                for r in data.get("organic", [])[:max_results]:
                    results.append(f"• {r['title']}: {r.get('snippet', '')}")
                return "\n".join(results) or "No results found."
        except Exception:
            pass

    return "Web search unavailable. Please configure TAVILY_API_KEY or SERPER_API_KEY in .env"


def _safe_calc(expression: str) -> str:
    allowed = set("0123456789+-*/.() ")
    if not all(c in allowed for c in expression):
        return "Error: Only basic math operators allowed."
    try:
        result = eval(expression, {"__builtins__": {}})
        return str(result)
    except Exception as e:
        return f"Calculation error: {e}"


def _simple_summarize(text: str, max_sentences: int = 5) -> str:
    sentences = [s.strip() for s in text.replace("\n", " ").split(".") if len(s.strip()) > 20]
    chosen = sentences[:max_sentences]
    return ". ".join(chosen) + "." if chosen else text[:500]
