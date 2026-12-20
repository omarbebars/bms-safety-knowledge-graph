"""Streamlit chat: answer on the left, trace (tools, Cypher, node ids) on the right.

Run with `make app`. Uses the provider from LLM_PROVIDER (fake by default).
"""

from __future__ import annotations

import streamlit as st

from bdt.llm.agent import Agent
from bdt.llm.provider import get_llm

st.set_page_config(page_title="BMS digital thread", layout="wide")


@st.cache_resource
def load_agent() -> Agent:
    """Build the agent once per session."""
    return Agent(get_llm())


agent = load_agent()
st.title("BMS safety and maintenance digital thread")
st.caption(f"LLM provider: {agent.llm.name}. Data is synthetic. Anomalies are partly injected.")
if "history" not in st.session_state:
    st.session_state.history = []

question = st.chat_input("Ask about requirements, FMEA, tests or anomalies")
if question:
    st.session_state.history.append((question, agent.ask(question)))

for q, res in st.session_state.history:
    left, right = st.columns([3, 2])
    with left:
        st.chat_message("user").write(q)
        st.chat_message("assistant").write(res.text)
    with right:
        with st.expander(f"Trace ({res.latency_s:.1f} s)", expanded=True):
            st.write("Tools:", [t["tool"] for t in res.trace.tools])
            for c in res.trace.cypher:
                st.code(c, language="cypher")
            st.write("Node ids:", ", ".join(res.trace.node_ids[:40]))
