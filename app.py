import asyncio
import html
import os
import streamlit as st
from dotenv import load_dotenv
from openai import AsyncOpenAI
from agent.orchestrator import run_research_editor
from store.db import (
    init_db,
    create_conversation,
    list_conversations,
    get_conversation,
    save_conversation,
)
from ui.visuals import render_research_card

load_dotenv()
init_db()


def _render_html(raw: str) -> None:
    """Collapse HTML to a single line so Streamlit never parses it as a Markdown code block."""
    st.markdown(" ".join(raw.split()), unsafe_allow_html=True)


st.set_page_config(
    page_title="coinbase research // Equity Desk",
    page_icon="🔵",
    layout="wide",
    initial_sidebar_state="expanded",
)

COINBASE_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;600&display=swap');
html, body, [class*="css"] { font-family: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
.stApp { background-color: #0A0B0D; color: #FFFFFF; }
header[data-testid="stHeader"] { background-color: rgba(10, 11, 13, 0.88); backdrop-filter: blur(10px); border-bottom: 1px solid #1E2026; }
.block-container { padding-top: 2rem; padding-bottom: 4rem; padding-left: 2rem; padding-right: 2rem; max-width: 100% !important; }
section[data-testid="stSidebar"] { background-color: #0A0B0D; border-right: 1px solid #1E2026; }

/* Coinbase Pill Buttons */
.stButton button { border-radius: 999px !important; font-weight: 600 !important; font-size: 0.85rem !important; transition: all 0.16s ease !important; }
.stButton button[kind="primary"] { background-color: #0052FF !important; border: 1px solid #0052FF !important; color: #FFFFFF !important; }
.stButton button[kind="primary"]:hover { background-color: #1A66FF !important; border-color: #1A66FF !important; }
.stButton button[kind="secondary"] { background-color: #141519 !important; border: 1px solid #262930 !important; color: #FFFFFF !important; }
.stButton button[kind="secondary"]:hover { background-color: #1E2026 !important; border-color: #3A3F4B !important; }
section[data-testid="stSidebar"] .stButton button { justify-content: flex-start; text-align: left; padding: 0.5rem 0.9rem; }

/* Navigation Pills */
div[data-testid="stButtonGroup"] button { border-radius: 999px !important; font-weight: 600 !important; font-size: 0.82rem !important; }

/* Top Coinbase Navbar */
.cb-navbar { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px; background-color: #141519; border: 1px solid #262930; border-radius: 16px; padding: 14px 20px; margin-bottom: 16px; width: 100%; }
.cb-brand { display: flex; align-items: center; gap: 12px; }
.cb-wordmark { font-size: 1.25rem; font-weight: 700; letter-spacing: -0.03em; color: #FFFFFF; }
.cb-tag { background: rgba(0, 82, 255, 0.16); color: #578BFA; font-size: 0.72rem; font-weight: 600; padding: 4px 10px; border-radius: 999px; }
.cb-status-group { display: flex; align-items: center; gap: 8px; }
.cb-pill { background-color: #1E2026; border: 1px solid #2C303A; color: #D1D5DB; font-size: 0.75rem; font-weight: 600; padding: 5px 12px; border-radius: 999px; display: inline-flex; align-items: center; gap: 6px; }
.cb-pill.live { background: rgba(5, 177, 105, 0.14); border-color: rgba(5, 177, 105, 0.35); color: #05B169; }
.cb-dot { width: 7px; height: 7px; border-radius: 50%; background-color: #05B169; }

/* Thread Header Bar */
.cb-thread-bar { display: flex; justify-content: space-between; align-items: center; padding: 4px 4px 14px 4px; border-bottom: 1px solid #1E2026; margin-bottom: 18px; width: 100%; }
.cb-thread-title { font-size: 1.15rem; font-weight: 700; color: #FFFFFF; letter-spacing: -0.01em; }
.cb-thread-meta { font-family: 'JetBrains Mono', monospace; font-size: 0.74rem; color: #8A919E; }

/* Empty State Hero Card */
.cb-hero { background-color: #141519; border: 1px solid #262930; border-radius: 16px; padding: 22px 24px; margin-bottom: 14px; width: 100%; }
.cb-hero-title { font-size: 1.1rem; font-weight: 700; color: #FFFFFF; margin-bottom: 6px; }
.cb-hero-sub { font-size: 0.88rem; color: #8A919E; margin: 0; }

/* Full-Width Research Note Containers & Document Typography */
div[data-testid="stChatMessage"] { background-color: #141519; border: 1px solid #262930; border-radius: 16px; padding: 1.25rem 1.5rem; margin-bottom: 1rem; width: 100% !important; max-width: 100% !important; }
div[data-testid="stChatMessageContent"] { width: 100% !important; max-width: 100% !important; }
div[data-testid="stVerticalBlockBorderWrapper"] { background-color: #0A0B0D !important; border: 1px solid #262930 !important; border-radius: 12px !important; width: 100% !important; }

div[data-testid="stChatMessage"] h1 { font-size: 1.25rem !important; margin-top: 0.2rem !important; }
div[data-testid="stChatMessage"] h2 { font-size: 1.08rem !important; margin-top: 0.6rem !important; }
div[data-testid="stChatMessage"] h3 { font-size: 0.95rem !important; color: #578BFA !important; }
div[data-testid="stChatMessage"] p, div[data-testid="stChatMessage"] li { font-size: 0.9rem !important; line-height: 1.6 !important; }

/* Financial Markdown Tables */
div[data-testid="stChatMessage"] table { width: 100%; border-collapse: collapse; margin: 14px 0; font-size: 0.85rem; background-color: #0A0B0D; border: 1px solid #262930; border-radius: 12px; overflow: hidden; }
div[data-testid="stChatMessage"] th { background-color: #141519; color: #8A919E; font-size: 0.75rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.04em; text-align: left; padding: 10px 14px; border-bottom: 1px solid #262930; }
div[data-testid="stChatMessage"] td { padding: 10px 14px; border-bottom: 1px solid #1E2026; color: #FFFFFF; font-variant-numeric: tabular-nums; }
div[data-testid="stChatMessage"] tr:hover td { background-color: #141519; }
</style>
"""

_render_html(COINBASE_CSS)

if "active_convo_id" not in st.session_state:
    existing = list_conversations()
    st.session_state.active_convo_id = (
        existing[0]["id"] if existing else create_conversation()["id"]
    )

# Sidebar: Watchlist-Style Research Navigation
with st.sidebar:
    _render_html(
        """
        <div style="display:flex; align-items:center; gap:10px; padding:4px 0 14px 0;">
            <div style="width:26px; height:26px; border-radius:50%; background:#0052FF; display:flex; align-items:center; justify-content:center;">
                <div style="width:10px; height:10px; border-radius:50%; background:#0A0B0D;"></div>
            </div>
            <span style="font-size:1.15rem; font-weight:700; letter-spacing:-0.03em; color:#FFFFFF;">coinbase</span>
            <span style="font-size:0.75rem; color:#8A919E; font-weight:600;">research</span>
        </div>
        """
    )

    if st.button("+ New Research Note", width="stretch", type="primary"):
        st.session_state.active_convo_id = create_conversation()["id"]
        st.rerun()

    st.divider()
    st.caption("WATCHLIST & NOTES")

    for c in list_conversations():
        is_active = c["id"] == st.session_state.active_convo_id
        if st.button(
            c["title"],
            key=f"c_{c['id']}",
            width="stretch",
            type="primary" if is_active else "secondary",
        ):
            st.session_state.active_convo_id = c["id"]
            st.rerun()

    st.divider()
    _render_html(
        """
        <div style="font-size:0.76rem; color:#8A919E; line-height:1.8;">
            <div style="color:#FFFFFF; font-weight:600; margin-bottom:4px;">Active Analyst Pods</div>
            <div><span style="color:#DF5F67;">●</span> Technical &amp; Volatility</div>
            <div><span style="color:#05B169;">●</span> Fundamentals &amp; FCF</div>
            <div><span style="color:#F59E0B;">●</span> News &amp; Catalysts</div>
            <div><span style="color:#0052FF;">●</span> Street Consensus</div>
        </div>
        """
    )

convo = get_conversation(st.session_state.active_convo_id) or create_conversation()
model_label = html.escape(os.getenv("AI_MODEL", "gpt-4.1-mini"))
updated_stamp = html.escape(convo.get("updated_at", "")[:16].replace("T", " "))

# Top Coinbase Navigation Header
_render_html(
    f"""
    <div class="cb-navbar">
        <div class="cb-brand">
            <svg width="32" height="32" viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg">
                <circle cx="16" cy="16" r="16" fill="#0052FF"/>
                <path d="M16 9.5C12.4101 9.5 9.5 12.4101 9.5 16C9.5 19.5899 12.4101 22.5 16 22.5C18.65 22.5 20.93 20.91 21.94 18.63H18.88C18.14 19.64 17.14 20.25 16 20.25C13.6528 20.25 11.75 18.3472 11.75 16C11.75 13.6528 13.6528 11.75 16 11.75C17.14 11.75 18.14 12.36 18.88 13.37H21.94C20.93 11.09 18.65 9.5 16 9.5Z" fill="white"/>
            </svg>
            <span class="cb-wordmark">Equity Research Desk</span>
            <span class="cb-tag">Advanced</span>
        </div>
        <div class="cb-status-group">
            <span class="cb-pill live"><span class="cb-dot"></span>4 Pods Live</span>
            <span class="cb-pill">{model_label}</span>
        </div>
    </div>
    <div class="cb-thread-bar">
        <div class="cb-thread-title">{html.escape(convo["title"])}</div>
        <div class="cb-thread-meta">Updated {updated_stamp} UTC</div>
    </div>
    """
)

# Empty-State Quick Coverage Cards
if not convo["chat_history"]:
    _render_html(
        """
        <div class="cb-hero">
            <div class="cb-hero-title">Research any public equity in parallel</div>
            <p class="cb-hero-sub">
                Search a ticker or company name below to run Technical, Fundamental, News, and Consensus analysts simultaneously, or select a featured brief:
            </p>
        </div>
        """
    )
    cols = st.columns(3)
    starters = [
        ("NVDA • Full Research Note", "Generate a full Research Note on NVDA."),
        ("AAPL vs MSFT • Comparison", "Compare AAPL and MSFT across technicals, fundamentals, news, and Street consensus."),
        ("BRK-B • Valuation & Targets", "Analyze Berkshire Hathaway (BRK-B) valuation and Wall Street price targets."),
    ]
    for i, (label, prompt_text) in enumerate(starters):
        if cols[i].button(label, width="stretch"):
            st.session_state.pending_prompt = prompt_text
            st.rerun()

# Render Saved Thread History (Pill-Tabbed Cards)
for idx, msg in enumerate(convo["chat_history"]):
    with st.chat_message(msg["role"]):
        render_research_card(
            research_note=msg["content"],
            desk_reports=msg.get("desk_reports"),
            key_prefix=f"hist_{idx}",
        )

user_input = st.chat_input("Search ticker or ask a follow-up (e.g., NVDA, Compare AMD and INTC)...")
prompt = st.session_state.pop("pending_prompt", None) or user_input

if prompt:
    with st.chat_message("user"):
        st.markdown(prompt)

    if not convo["chat_history"]:
        convo["title"] = prompt[:45] + ("..." if len(prompt) > 45 else "")

    with st.chat_message("assistant"):
        with st.status("Running 4-Analyst Parallel Desk...", expanded=True) as status:
            client = AsyncOpenAI(
                api_key=os.getenv("AI_KEY"),
                base_url=os.getenv("AI_URL") or None,
            )
            result = asyncio.run(
                run_research_editor(
                    client=client,
                    user_prompt=prompt,
                    context_history=convo["context_history"],
                    status_callback=lambda step: st.write(step),
                )
            )
            status.update(label="Research Note complete", state="complete", expanded=False)

        render_research_card(
            research_note=result["research_note"],
            desk_reports=result["desk_reports"],
            key_prefix=f"live_{len(convo['chat_history'])}",
        )

    convo["chat_history"].extend(
        [
            {"role": "user", "content": prompt},
            {
                "role": "assistant",
                "content": result["research_note"],
                "desk_reports": result["desk_reports"],
            },
        ]
    )
    convo["context_history"] = result["context_history"]
    save_conversation(convo)
    st.rerun()