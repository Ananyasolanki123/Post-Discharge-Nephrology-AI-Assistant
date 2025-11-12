import streamlit as st
import requests
import json
from typing import Dict, Any, List, Optional

# --- Config ---
API_URL = "http://localhost:8000/chat"

st.set_page_config(page_title="Nephrology AI Assistant", page_icon="🩺", layout="wide")
st.title("🩺 Post-Discharge Nephrology AI Assistant")

# --- Session State ---
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []  # [['user', 'Hi'], ['assistant', 'Hello!']]

if "patient_name" not in st.session_state:
    st.session_state.patient_name = ""

if "backend_state" not in st.session_state:
    st.session_state.backend_state = {}

st.sidebar.header("Patient Info")
patient_input: str = st.sidebar.text_input(
    "Enter patient's full name",
    value=st.session_state.patient_name
)

if patient_input:
    st.session_state.patient_name = patient_input.strip()
    if st.session_state.backend_state:
        st.session_state.backend_state["patient_name"] = st.session_state.patient_name

# --- Chat Display ---
for speaker, msg in st.session_state.chat_history:
    with st.chat_message(speaker):
        st.write(msg)

# --- Chat Input ---
user_message: Optional[str] = st.chat_input("Ask about your discharge plan, medication, or symptoms...")

if user_message:
    st.session_state.chat_history.append(("user", user_message))
    with st.chat_message("user"):
        st.write(user_message)

    # --- Build backend state payload (merged) ---
    backend_state = st.session_state.backend_state.copy()
    backend_state.update({
        "user_message": user_message,
        "patient_name": st.session_state.patient_name,
        "chat_history": [list(x) for x in st.session_state.chat_history],
    })

    payload = backend_state


   

    assistant_placeholder = st.empty()
    assistant_placeholder.markdown("*(Agent team is thinking...)*")

    try:
        response = requests.post(API_URL, json=payload, timeout=30)
        response.raise_for_status()
        data = response.json()

        final_state: Dict[str, Any] = data.get("state", {})
        agent_reply: str = final_state.get("agent_response", "No response from agent.")

        st.session_state.backend_state.update(final_state)

        st.session_state.chat_history.append(("assistant", agent_reply))
        assistant_placeholder.empty()
        with st.chat_message("assistant"):
            st.write(agent_reply)

        with st.expander("🧠 Backend state after call"):
            st.json(final_state)

    except requests.exceptions.RequestException as e:
        error_message = f"Error contacting backend: {e}"
        assistant_placeholder.markdown(f"**Assistant:** {error_message}")
        st.session_state.chat_history.append(("assistant", error_message))

    st.rerun()
