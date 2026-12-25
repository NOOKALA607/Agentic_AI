# MCP Real-Time Learning Lab

A small Model Context Protocol (MCP) learning application that combines a Streamlit chat interface, Gemini, and MCP tools. It demonstrates basic arithmetic and note-taking, plus a real-world customer-support scenario with order lookup and ticket creation.

## MCP vs. Agentic AI

**Agentic AI** describes AI systems that can work toward a goal by deciding what to do next, using tools, observing the results, and continuing or responding. How independently they act depends on how the application is designed.

**Model Context Protocol (MCP)** is a standard way for an AI application to discover and use external tools and context. An MCP server advertises capabilities (including their descriptions and input schemas); an MCP client connects to the server and makes tool requests on the model's behalf.

They are related, but not alternatives: **Agentic AI is the behavior; MCP is one way to connect that behavior to tools and data.** In this project, Gemini chooses whether to answer directly or call a customer-support tool, while `agent_client.py` uses MCP to discover and invoke tools exposed by `agent_server.py`. The Streamlit app is the host interface, and the client communicates with the server over stdio.

## Real-world MCP scenario

Try these prompts in the Streamlit UI:

- `Check the status of ORD-1001`
- `My order ORD-1002 is late; create a support ticket`
- `List the support tickets`
- `What is 5 + 7?`
- `Save a note: MCP makes tools discoverable`
- `List my saved notes`

The customer-support tools model a real workflow:

| Tool | MCP concept demonstrated |
|---|---|
| `lookup_order(order_id)` | Discovery and typed inputs; the model chooses structured arguments |
| `create_support_ticket(order_id, issue)` | Side-effecting tool execution and timestamped state |
| `list_support_tickets()` | Reading state created by an earlier MCP tool call |

The MCP client displays tool discovery and each tool call in the chat so that the request flow is visible.

## Request flow

```mermaid
flowchart TD
    U["User enters a request"] --> H["Streamlit host<br/>app.py"]
    H --> C["MCP client<br/>agent_client.py"]
    C -->|"Starts server process over stdio"| S["MCP server<br/>agent_server.py"]
    C -->|"list_tools(): names, descriptions, schemas"| D["Discovered MCP tools"]
    D --> M["Gemini chooses a response or tool"]
    H -->|"Question and chat history"| M
    M -->|"Answer directly"| A["Final answer"]
    M -->|"Tool name and arguments"| C
    C -->|"call_tool(name, arguments)"| T["Server runs selected tool"]
    T --> R["Tool result"]
    R -->|"Result sent back to Gemini"| M
    A --> UI["Answer and tool trace shown in Streamlit"]
    C -. "stdio connection stays open during request" .-> S
```

The MCP server does not run a web server or open a network port. `agent_client.py` starts `agent_server.py` as a subprocess and communicates with it over standard input/output (`stdio`). The model only receives the tool descriptions and schemas; the client invokes the server tool and returns its result to the model.

## Project files

| File | Purpose |
|---|---|
| [app.py](app.py) | Streamlit web UI and chat-session handling |
| [agent_client.py](agent_client.py) | MCP client, Gemini model loop, and tool routing |
| [agent_server.py](agent_server.py) | MCP server and the registered arithmetic, notes, order, and ticket tools |
| [requirements.txt](requirements.txt) | Runtime Python dependencies |
| [README.md](README.md) | Project setup and code documentation |
| [MCP_Env](MCP_Env) | Local Windows virtual environment |
| `notes.txt` | Generated at runtime; stores notes one line at a time |
| `support_tickets.txt` | Generated at runtime; stores created support tickets |

The `MCP_Env` directory is an environment-specific virtual environment and is normally excluded from source control.

## `app.py`

This is the Streamlit entry point.

```python
import asyncio
import streamlit as st
from agent_client import ask
```

- `asyncio` is used because `agent_client.ask()` is an asynchronous function.
- `streamlit as st` provides the chat UI.
- `from agent_client import ask` imports the model/MCP orchestration function.

```python
st.title("MCP Real-Time Learning Lab")
st.caption("Watch MCP discover tools, route a model request, execute the tool, and send results back.")
```

These lines create the page title and usage hint.

```python
history = st.session_state.setdefault("history", [])
```

`history` is stored in Streamlit's session state. It is initialized only once as a list and survives reruns of the page.

```python
for m in history:
    st.chat_message(m["role"]).write(m["content"])
```

Before processing a new question, this loop redraws all previous user and assistant messages.

```python
if question := st.chat_input("Ask something"):
```

The walrus operator assigns the submitted text to `question` and enters the block only if the text is non-empty.

```python
st.chat_message("user").write(question)
pending = history + [{"role": "user", "content": question}]
```

The user's question is displayed immediately. `pending` creates a new list containing the existing history plus the new user message. The existing `history` list is not modified before the request succeeds.

```python
with st.spinner("Working"):
    answer, calls = asyncio.run(ask(pending))
```

Streamlit's spinner is displayed while `asyncio.run()` executes `ask(pending)`. `answer` is the final text returned by the model, and `calls` is a list of MCP tool-execution records.

```python
except Exception as e:
    st.error(f"Request failed: {e}")
    st.stop()
```

API, MCP, network, or server errors are converted into a visible red error message. `st.stop()` prevents the remaining UI code from running.

```python
with st.chat_message("assistant"):
    for c in calls:
        st.code(c)
    st.write(answer)
```

The assistant response is shown in a chat bubble. Every tool call is shown in a code block before the model's final answer.

```python
history[:] = pending + [{"role": "assistant", "content": answer or "Done."}]
```

This updates the session history only after a successful request. If the model returns an empty answer, `"Done."` is used as the visible fallback.

## `agent_client.py`

This file connects the UI to Gemini and the MCP server.

```python
from pathlib import Path
from google import genai
from google.genai import types
from mcp import Client, StdioServerParameters
from mcp.client.stdio import stdio_client
```

- `google-genai` provides the asynchronous Gemini API client and typed request objects.
- `Client` manages MCP protocol communication.
- `StdioServerParameters` describes how to start the child process.
- `stdio_client` creates the stdio transport.

```python
SERVER = StdioServerParameters(
    command=sys.executable,
    args=[str(Path(__file__).with_name("agent_server.py"))]
)
```

The server starts with the same Python interpreter that is running `agent_client.py`. `Path(__file__).with_name("agent_server.py")` resolves the server beside the client, regardless of the directory from which Streamlit was launched.

```python
MODEL = "gemini-3.8-flash"
```

This selects Gemini 3.8 Flash for each model request.

```python
async def ask(history):
```

`ask()` accepts a chat-history list and performs the complete model/tool loop asynchronously. It converts the UI's `user` and `assistant` roles to Gemini's `user` and `model` roles.

```python
async with genai.Client().aio as llm:
```

The async Gemini client is closed automatically when the request finishes. The MCP client similarly starts and closes `agent_server.py` for each request.

```python
types.FunctionDeclaration(
    name=tool.name,
    description=tool.description or "",
    parameters_json_schema=tool.input_schema,
)
```

`client.list_tools()` asks the MCP server for its tools. The client passes each tool's name, description, and JSON schema to Gemini as a function declaration. Gemini can choose a tool, but the MCP client remains responsible for executing it.

```python
reply = await llm.models.generate_content(
    model=MODEL,
    contents=contents,
    config=types.GenerateContentConfig(tools=tools),
)
```

The model loop is limited to five rounds to prevent runaway tool requests.

If Gemini returns a function call, the client invokes it with `client.call_tool()`, collects the MCP result, and sends that result back as a function response. Gemini then uses the result to produce an answer or request another tool. Calls and results are also returned to the UI as a visible trace.

If five tool rounds are exhausted, the function returns:

```text
Stopped after 5 tool rounds.
```

along with the tool-call trace.

## `agent_server.py`

This file defines the MCP server and exposes Python functions as tools.

```python
from pathlib import Path
from mcp.server import MCPServer
```

- `Path` creates an operating-system-independent file path.
- `MCPServer` provides MCP server registration and stdio execution.

```python
mcp = MCPServer("Notes")
```

This creates a server named `Notes`. The name identifies the server but is not the name of an individual tool.

```python
NOTES = Path(__file__).with_name("notes.txt")
```

The notes file is placed beside `agent_server.py`. For example, if `agent_server.py` is in `D:\Projects\MCP`, `NOTES` resolves to `D:\Projects\MCP\notes.txt`.

### `add(a: float, b: float) -> float`

```python
@mcp.tool()
def add(a: float, b: float) -> float:
```

`@mcp.tool()` registers the function with MCP. Parameter annotations and the return annotation are used to describe the tool's input and output.

```python
"""Add two numbers."""
return a + b
```

The docstring becomes the tool description available to MCP clients and the model. The function adds the two values and returns a Python `float`.

Examples:

- `add(5, 7)` returns `12.0`
- `add(2.5, 3.5)` returns `6.0`

### `add_note(text: str) -> str`

```python
@mcp.tool()
def add_note(text: str) -> str:
```

This registers a tool that accepts one string named `text` and returns a string.

```python
with NOTES.open("a", encoding="utf-8") as f:
    f.write(text.replace("\n", " ") + "\n")
```

- `"a"` means append mode.
- The file is created automatically if it does not exist.
- `"utf-8"` ensures text is written using a standard Unicode encoding.
- Embedded newline characters are replaced with spaces because every note occupies one line.
- `"\n"` terminates the note line.
- The `with` block closes the file automatically after writing.

```python
return "Saved."
```

The MCP call receives a successful text result of `Saved.`.

### `list_notes() -> str`

```python
@mcp.tool()
def list_notes() -> str:
```

This tool has no input parameters.

```python
NOTES.read_text(encoding="utf-8")
```

If the file exists, the entire file is read as a UTF-8 string.

```python
NOTES.exists() else ""
```

The expression is evaluated as:

- If `notes.txt` exists, read all notes.
- Otherwise, use an empty string.

```python
or "No notes yet."
```

If the file exists but is empty, or if it does not exist, the tool returns `"No notes yet."` instead of an empty result.

### Server entry point

```python
if __name__ == "__main__":
    mcp.run()
```

`mcp.run()` starts only when `agent_server.py` is executed directly. It starts the MCP server using the default stdio transport. `agent_client.py` starts this file as a subprocess, so this block is what begins MCP communication.

## `requirements.txt`

```text
mcp[cli]>=2,<3
google-genai
streamlit
```

- `mcp[cli]>=2,<3`: installs MCP 2.x packages and CLI extras.
- `google-genai`: installs Google's official Gemini API client.
- `python-dotenv`: loads the local `.env` file.
- `streamlit`: installs the chat UI framework.

## Gemini API and free tier

The example uses the Gemini Developer API with the `gemini-3.8-flash` model. Google's current [Gemini API pricing](https://ai.google.dev/gemini-api/docs/pricing) lists free input and output for this model on the Free tier, subject to access and usage limits. Free-tier prompts may be used to improve Google's products; review Google's [Gemini API terms](https://aistudio.google.com/docs/terms) before sending sensitive data.

## Setup on Windows

PowerShell commands:

```powershell
cd D:\Projects\Agentic_AI\MCP

# Create a project virtual environment
python -m venv .venv

# Activate it
.\.venv\Scripts\Activate.ps1

# Install dependencies
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

# Create .env from the template, then replace the placeholder with your key
Copy-Item .env.example .env
# Edit .env and set GEMINI_API_KEY=your-actual-key

# Start the application
streamlit run app.py
```

The repository already contains `MCP_Env` if you prefer to use that existing environment:

```powershell
cd D:\Projects\Agentic_AI\MCP
.\MCP_Env\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
# Edit .env and set GEMINI_API_KEY=your-actual-key
streamlit run app.py
```

Streamlit normally opens the app at `http://localhost:8501`.

## Running and testing individual tools

The normal way to use the tools is through the Streamlit UI:

- Enter `What is 5 + 7?` to exercise `add`.
- Enter `Save a note: learn MCP resources` to exercise `add_note`.
- Enter `List my saved notes` to exercise `list_notes`.

To keep API keys private:

- Put the key in `MCP/.env`; `.gitignore` excludes this file from source control.
- The committed `.env.example` contains only a placeholder. Never put a real key in it.
- `agent_client.py` loads the local `.env` file, and the Gemini SDK reads `GEMINI_API_KEY` from the environment.
- Free-tier availability and quotas depend on Google's current model access and usage limits; check the pricing link above.

## Runtime data

The application creates `notes.txt` beside `agent_server.py` only when `add_note()` first writes to it. Each note is stored on a separate line. The file is plain text, so it has no database schema or locking mechanism.
