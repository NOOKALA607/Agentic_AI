import sys
from pathlib import Path
from anthropic import AsyncAnthropic
from mcp import Client, StdioServerParameters
from mcp.client.stdio import stdio_client

SERVER = StdioServerParameters(command=sys.executable,
                               args=[str(Path(__file__).with_name("agent_server.py"))])
MODEL = "claude-haiku-5-5"

async def ask(history):
    """Run model -> tool -> model until there is a final answer."""
    llm, messages, calls = AsyncAnthropic(), list(history), []
    async with Client(stdio_client(SERVER)) as client:
        discovered = (await client.list_tools()).tools
        tools = [{"name": t.name, "description": t.description or "",
                  "input_schema": t.input_schema}
                 for t in discovered]
        calls.append(
            "MCP discovery: " +
            ", ".join(f"{tool.name}" for tool in discovered)
        )
        for _ in range(5):  # stop runaway loops
            reply = await llm.messages.create(
                model=MODEL, max_tokens=2000, tools=tools, messages=messages)
            if reply.stop_reason != "tool_use":
                text = "".join(b.text for b in reply.content if b.type == "text")
                return text, calls
            messages.append({"role": "assistant", "content": reply.content})
            results = []
            for b in reply.content:
                if b.type == "tool_use":
                    r = await client.call_tool(b.name, b.input)
                    out = "\n".join(c.text for c in r.content if c.type == "text")
                    calls.append(f"{b.name}({b.input}) returned {out}")
                    results.append({"type": "tool_result", "tool_use_id": b.id,
                                    "content": out, "is_error": bool(r.is_error)})
            messages.append({"role": "user", "content": results})
    return "Stopped after 5 tool rounds.", calls
