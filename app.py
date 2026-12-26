import os
from pathlib import Path
from uuid import uuid4

import streamlit as st
from dotenv import load_dotenv
from langgraph.types import Command

from agent import build, provider, turn

load_dotenv(Path(__file__).with_name(".env"))
st.set_page_config(page_title="DataBridge", page_icon="🌉")
st.title("DataBridge")
st.caption("Power BI  /  Snowflake     ·     Evidence-only troubleshooting")
session = st.session_state
if st.sidebar.button("New chat", use_container_width=True):
    session.clear()
    st.rerun()

model = os.getenv("OPENROUTER_MODEL")
if not model or not os.getenv("OPENROUTER_API_KEY"):
    st.warning("Set OPENROUTER_API_KEY and OPENROUTER_MODEL in a private .env file and restart Streamlit. No model connected.")
    st.stop()

if "graph" not in session:
    session.graph = build(provider(), model)
    session.config = {"configurable": {"thread_id": str(uuid4())}}

graph, config = session.graph, session.config
snapshot = graph.get_state(config)
state = snapshot.values
labels = {"investigating": "Investigating", "blocked": "Administrator access required",
          "proposed": "Waiting for your test", "resolved": "Confirmed by you",
          "unverified": "Unable to verify", "escalated": "Support draft prepared"}
if state:
    st.sidebar.write(labels[state["status"]])
    st.sidebar.caption(f"{state.get('total', 0):,} tokens · includes estimates")
for item in state.get("history", []):
    if item["role"] != "tool" and item.get("content"):
        with st.chat_message(item["role"]):
            st.text(item["content"])
if state.get("events"):
    with st.expander("Investigation details"):
        for event in state["events"]:
            st.text(event)
if state.get("report"):
    st.download_button("Download local support draft", state["report"], "support.txt")

action = None
if snapshot.interrupts:
    st.info("Prepare a local report with these details? Nothing will be sent to support.")
    for key, value in state["pending"]["args"].items():
        st.text(f"{key.capitalize()} — {value}")
    yes, no = st.columns(2)
    if yes.button("Approve draft"):
        action = Command(resume=True)
    if no.button("Decline"):
        action = Command(resume=False)
else:
    if state.get("status") == "proposed":
        yes, no = st.columns(2)
        if yes.button("I tested it and it worked"):
            history = state["history"] + [dict(role="user", content="I tested it and it worked.")]
            graph.update_state(config, dict(status="resolved", history=history), as_node="decide")
            st.rerun()
        if no.button("That didn’t work"):
            action = turn(state, "I tried that fix and it failed. Investigate another cause.")
    st.caption("Use synthetic examples only. Replace all organization names, accounts, hosts and data. Never paste secrets.")
    safe = st.checkbox("I confirm this chat contains only sanitized examples for OpenRouter.")
    if text := st.chat_input("What are you trying to do?", disabled=not safe, max_chars=4000):
        try:
            action = turn(state, text)
        except ValueError:
            st.error("Input blocked. Remove sensitive values and use short synthetic examples.")
if action is not None:
    try:
        with st.spinner("Investigating…"):
            graph.invoke(action, config)
    except Exception:
        st.error("Investigation interrupted. Start a new chat if the issue persists.")
    else:
        st.rerun()
