# app.py — Minimal MCP + Streamlit chat (CORRECT & STABLE)

import os
import json
import asyncio
import streamlit as st
from dotenv import load_dotenv

from langchain_openai import ChatOpenAI
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_core.messages import (
    HumanMessage,
    AIMessage,
    ToolMessage,
    SystemMessage,
)

# ─────────────────────────────
# MCP Servers (ALL FIXED)
# ─────────────────────────────
SERVERS = {
    "expense": {
        "transport": "http",  # ✅ VALID
        "url": "https://vitreous-white-deer.fastmcp.app/mcp",
    },
    "manim-server": {
        "transport": "stdio",  # ✅ REQUIRED
        "command": "/opt/anaconda3/bin/python3",
        "args": [
            "/Users/abhisuryawanshi/Desktop/manim-mcp-server/src/manim_server.py"
        ],
        "env": {
            "MANIM_EXECUTABLE": "/opt/anaconda3/bin/manim"
        },
    },
}

SYSTEM_PROMPT = (
    "You have access to tools. "
    "When you choose to call a tool, do not narrate status updates. "
    "After tools run, return only a concise final answer."
)

# ─────────────────────────────
# Streamlit Setup
# ─────────────────────────────
st.set_page_config(
    page_title="MCP Chat",
    page_icon="🧰",
    layout="centered",
)
st.title("🧰 MCP Chat")

load_dotenv()

# ─────────────────────────────
# One-time initialization
# ─────────────────────────────
if "initialized" not in st.session_state:
    # LLM
    st.session_state.llm = ChatOpenAI(model="gpt-5")

    # MCP Client
    st.session_state.client = MultiServerMCPClient(SERVERS)

    # Load tools (SAFE for Streamlit)
    tools = asyncio.run(st.session_state.client.get_tools())
    st.session_state.tools = tools
    st.session_state.tool_by_name = {t.name: t for t in tools}

    # Bind tools
    st.session_state.llm_with_tools = st.session_state.llm.bind_tools(tools)

    # Chat history
    st.session_state.history = [
        SystemMessage(content=SYSTEM_PROMPT)
    ]

    st.session_state.initialized = True

# ─────────────────────────────
# Render Chat History
# ─────────────────────────────
for msg in st.session_state.history:
    if isinstance(msg, HumanMessage):
        with st.chat_message("user"):
            st.markdown(msg.content)

    elif isinstance(msg, AIMessage):
        # Hide intermediate tool-call messages
        if getattr(msg, "tool_calls", None):
            continue
        with st.chat_message("assistant"):
            st.markdown(msg.content)

    # ToolMessage & SystemMessage intentionally hidden

# ─────────────────────────────
# Chat Input
# ─────────────────────────────
user_text = st.chat_input("Type a message…")

if user_text:
    # User message
    with st.chat_message("user"):
        st.markdown(user_text)

    st.session_state.history.append(
        HumanMessage(content=user_text)
    )

    # First model pass (decide tool usage)
    first = asyncio.run(
        st.session_state.llm_with_tools.ainvoke(
            st.session_state.history
        )
    )

    tool_calls = getattr(first, "tool_calls", None)

    if not tool_calls:
        # No tools needed
        with st.chat_message("assistant"):
            st.markdown(first.content or "")

        st.session_state.history.append(first)

    else:
        # 1️⃣ Store assistant message WITH tool calls (not rendered)
        st.session_state.history.append(first)

        # 2️⃣ Execute tools
        tool_messages = []

        for tc in tool_calls:
            tool_name = tc["name"]
            args = tc.get("args") or {}

            if isinstance(args, str):
                try:
                    args = json.loads(args)
                except Exception:
                    pass

            tool = st.session_state.tool_by_name[tool_name]
            result = asyncio.run(tool.ainvoke(args))

            tool_messages.append(
                ToolMessage(
                    tool_call_id=tc["id"],
                    content=json.dumps(result),
                )
            )

        st.session_state.history.extend(tool_messages)

        # 3️⃣ Final assistant response
        final = asyncio.run(
            st.session_state.llm.ainvoke(
                st.session_state.history
            )
        )

        with st.chat_message("assistant"):
            st.markdown(final.content or "")

        st.session_state.history.append(
            AIMessage(content=final.content or "")
        )
