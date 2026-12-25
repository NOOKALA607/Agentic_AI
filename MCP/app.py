import asyncio
import streamlit as st
from agent_client import ask

st.set_page_config(page_title="MCP Real-Time Learning Lab", layout="wide")
st.title("MCP Real-Time Learning Lab")
st.caption("Watch MCP discover tools, route a model request, execute the tool, and send results back.")

with st.sidebar:
    st.header("Real-world scenarios")
    st.markdown(
        """
        **Customer support**
        - `Check the status of ORD-1001`
        - `My order ORD-1002 is late; create a support ticket`
        - `List the support tickets`

        **MCP basics**
        - `What is 5 + 7?`
        - `Save a note: MCP makes tools discoverable`
        - `List my saved notes`
        """
    )

with st.expander("How MCP concepts appear in this example"):
    st.markdown(
        """
        1. **Host**: Streamlit collects the user's question.
        2. **Client**: `agent_client.py` starts the MCP server over stdio.
        3. **Discovery**: The model receives tool names, descriptions, and JSON input schemas.
        4. **Routing**: Gemini decides whether to answer directly or call a tool.
        5. **Execution**: The MCP server runs the selected Python function.
        6. **Feedback**: The tool result is returned to the model for a final answer.
        """
    )
history = st.session_state.setdefault("history", [])

for m in history:
    st.chat_message(m["role"]).write(m["content"])

if question := st.chat_input("Ask something"):
    st.chat_message("user").write(question)
    pending = history + [{"role": "user", "content": question}]
    try:
        with st.spinner("Working"):
            answer, calls = asyncio.run(ask(pending))
    except Exception as e:
        st.error(f"Request failed: {e}")
        st.stop()
    with st.chat_message("assistant"):
        for c in calls:
            st.code(c)
        st.write(answer)
    history[:] = pending + [{"role": "assistant", "content": answer or "Done."}]
