import uuid

import httpx
import streamlit as st


st.set_page_config(page_title="Techsprint Multilingual AI Chat", page_icon="🤖")

st.title("Techsprint Multilingual Multi-Agent Assistant")
st.caption("LangGraph supervisor + Legal / Healthcare / Procedure agents (FastAPI backend)")


def get_backend_url() -> str:
    default = "http://localhost:8000"
    st.sidebar.subheader("Backend")
    return st.sidebar.text_input("FastAPI URL", value=default)


def get_user_and_session():
    if "user_id" not in st.session_state:
        st.session_state.user_id = f"user-{uuid.uuid4().hex[:8]}"
    if "session_id" not in st.session_state:
        st.session_state.session_id = f"session-{uuid.uuid4().hex[:8]}"

    st.sidebar.subheader("Session")
    st.sidebar.text_input("User ID", value=st.session_state.user_id, key="user_id_input")
    st.sidebar.text_input("Session ID", value=st.session_state.session_id, key="session_id_input")
    st.sidebar.markdown(
        "This chat is backed by the Techsprint LangGraph supervisor and "
        "supports multilingual input (auto-detected and translated to English)."
    )

    # Sync back
    st.session_state.user_id = st.session_state.user_id_input
    st.session_state.session_id = st.session_state.session_id_input


backend_url = get_backend_url()
get_user_and_session()

if "messages" not in st.session_state:
    st.session_state.messages = []

# Render existing conversation
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])


if prompt := st.chat_input("Ask a question (you can speak in Hindi, English, etc.)..."):
    # Show user message
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Call backend
    payload = {
        "user_id": st.session_state.user_id,
        "session_id": st.session_state.session_id,
        "message": prompt,
    }

    try:
        with httpx.Client(timeout=30) as client:
            resp = client.post(f"{backend_url}/v1/chat", json=payload)
            resp.raise_for_status()
            data = resp.json()
            reply = data.get("reply", "")
            routed_agent = data.get("routed_agent")
    except Exception as e:
        reply = f"Error calling backend: {e}"
        routed_agent = None

    # Show assistant message
    assistant_content = reply
    if routed_agent:
        # routed_agent is the human-readable agent name from the backend
        assistant_content = f"**[{routed_agent}]**\n\n{reply}"

    st.session_state.messages.append({"role": "assistant", "content": assistant_content})
    with st.chat_message("assistant"):
        st.markdown(assistant_content)

