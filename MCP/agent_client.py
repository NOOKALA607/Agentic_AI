import sys
from pathlib import Path
from dotenv import load_dotenv
from google import genai
from google.genai import types
from mcp import Client, StdioServerParameters
from mcp.client.stdio import stdio_client

load_dotenv(Path(__file__).with_name(".env"))

SERVER = StdioServerParameters(command=sys.executable,
                               args=[str(Path(__file__).with_name("agent_server.py"))])
MODEL = "gemini-3.8-flash"

async def ask(history):
    """Run model -> tool -> model until there is a final answer."""
    contents = [
        types.Content(
            role="user" if message["role"] == "user" else "model",
            parts=[types.Part.from_text(text=message["content"])],
        )
        for message in history
    ]
    calls = []
    async with genai.Client().aio as llm:
        async with Client(stdio_client(SERVER)) as client:
            discovered = (await client.list_tools()).tools
            tools = [
                types.Tool(
                    function_declarations=[
                        types.FunctionDeclaration(
                            name=tool.name,
                            description=tool.description or "",
                            parameters_json_schema=tool.input_schema,
                        )
                        for tool in discovered
                    ]
                )
            ]
            calls.append(
                "MCP discovery: " +
                ", ".join(tool.name for tool in discovered)
            )
            for _ in range(5):  # stop runaway loops
                reply = await llm.models.generate_content(
                    model=MODEL,
                    contents=contents,
                    config=types.GenerateContentConfig(tools=tools),
                )
                if not reply.candidates or reply.candidates[0].content is None:
                    raise RuntimeError("Gemini returned no response content.")

                model_content = reply.candidates[0].content
                contents.append(model_content)
                function_calls = reply.function_calls or []
                if not function_calls:
                    return reply.text or "", calls

                results = []
                for function_call in function_calls:
                    if not function_call.name:
                        raise RuntimeError("Gemini returned a tool call without a name.")
                    arguments = function_call.args or {}
                    result = await client.call_tool(function_call.name, arguments)
                    output = "\n".join(
                        block.text for block in result.content if block.type == "text"
                    )
                    calls.append(
                        f"{function_call.name}({arguments}) returned {output}"
                    )
                    results.append(
                        types.Part.from_function_response(
                            name=function_call.name,
                            response={
                                "result": output,
                                "is_error": bool(result.is_error),
                            },
                        )
                    )
                contents.append(types.Content(role="tool", parts=results))
    return "Stopped after 5 tool rounds.", calls
