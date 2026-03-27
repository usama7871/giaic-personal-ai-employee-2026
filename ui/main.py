import streamlit as st
import pandas as pd
import plotly.express as px
import time
import httpx
import os
from pathlib import Path
from datetime import datetime

# --- SETTINGS ---
API_BASE_URL = "http://localhost:8001"

# --- PAGE CONFIG ---
st.set_page_config(
    page_title="Ralph | AI Employee Dashboard",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- CUSTOM CSS (Glassmorphism & Premium Feel) ---
def local_css(file_name):
    with open(file_name) as f:
        st.markdown(f'<style>{f.read()}</style>', unsafe_allow_html=True)

# Use the existing style.css we created
if os.path.exists("ui/assets/style.css"):
    local_css("ui/assets/style.css")

# --- DATA FETCHING ---
async def fetch_stats():
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{API_BASE_URL}/stats")
            return response.json()
    except Exception:
        return {
            "total_tickets": 0, "pending_approval": 0, "completed_today": 0,
            "active_watchers": ["N/A"], "avg_response_time": "N/A"
        }

async def fetch_tickets(status=None):
    try:
        async with httpx.AsyncClient() as client:
            params = {"status": status} if status else {}
            response = await client.get(f"{API_BASE_URL}/tickets", params=params)
            return response.json()
    except Exception:
        return []

async def fetch_briefing():
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{API_BASE_URL}/briefing")
            return response.json()
    except Exception:
        return {"title": "No Briefing Found", "content": "Ralph is still working on your morning briefing."}

async def approve_ticket(ticket_id):
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(f"{API_BASE_URL}/tickets/{ticket_id}/approve")
            return response.status_code == 200
    except Exception:
        return False

# --- SIDEBAR NAVIGATION ---
with st.sidebar:
    st.image("https://api.dicebear.com/7.x/bottts/svg?seed=Ralph", width=80)
    st.title("Ralph AI")
    st.markdown('<p class="status-online"><span class="status-pulsing"></span>Systems Active</p>', unsafe_allow_html=True)
    
    st.divider()
    
    nav = st.radio(
        "Navigation",
        ["Dashboard", "Inbox", "Task Board", "Briefings", "Settings"],
        index=0
    )
    
    st.divider()
    if st.button("🔄 Force Sync"):
        st.rerun()

# --- DASHBOARD VIEW ---
if nav == "Dashboard":
    st.markdown("# 🚀 Command Center")
    stats = st.session_state.get('stats', None)
    if not stats:
        import asyncio
        stats = asyncio.run(fetch_stats())
        st.session_state['stats'] = stats

    # Quick Stats Row
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.markdown(f'<div class="metric-card"><div class="metric-label">Total Inbox</div><div class="metric-value">{stats["total_tickets"]}</div></div>', unsafe_allow_html=True)
    with col2:
        st.markdown(f'<div class="metric-card"><div class="metric-label">Pending Approval</div><div class="metric-value" style="color: #FFC107;">{stats["pending_approval"]}</div></div>', unsafe_allow_html=True)
    with col3:
        st.markdown(f'<div class="metric-card"><div class="metric-label">Completed Today</div><div class="metric-value" style="color: #4CAF50;">{stats["completed_today"]}</div></div>', unsafe_allow_html=True)
    with col4:
        st.markdown(f'<div class="metric-card"><div class="metric-label">Avg. Response</div><div class="metric-value">{stats["avg_response_time"]}</div></div>', unsafe_allow_html=True)

    st.divider()
    
    mcol1, mcol2 = st.columns([2, 1])
    with mcol1:
        st.subheader("Ralph's Activity")
        df = pd.DataFrame({'Time': ['8am', '10am', '12pm', '2pm', '4pm', '6pm'], 'Tasks': [5, 12, 18, 25, 15, 8]})
        fig = px.line(df, x='Time', y='Tasks', color_discrete_sequence=['#007bff'])
        fig.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', font_color='#E0E0E0', height=300)
        st.plotly_chart(fig, use_container_width=True)
        
        st.subheader("Live Console Feed")
        st.code("[15:01] Ingested email from manager@company.com\n[15:02] Analyzing with Gemini 1.5 Pro...\n[15:03] Task created: TICKET_842\n[15:03] Action: Responding to request for quarterly report.", language="bash")

    with mcol2:
        st.subheader("Active Watchers")
        for w in stats['active_watchers']:
            st.markdown(f"- ✅ **{w}** Channel")
        
        st.divider()
        st.subheader("Quick Action")
        st.text_input("Ask Ralph to do something...", placeholder="e.g. 'Generate a report for Client A'")
        if st.button("Send to Ralph"):
            st.success("Sent! Ralph is thinking...")

elif nav == "Inbox":
    st.title("📬 Unified Inbox")
    import asyncio
    tickets = asyncio.run(fetch_tickets())
    
    if not tickets:
        st.info("Your inbox is clean! Ralph is on top of everything.")
    else:
        for t in tickets:
            with st.expander(f"**[{t['priority'].upper()}]** {t['subject']} - {t['created_at'][:10]}"):
                st.write(f"**Source:** {t['source']}")
                st.write(f"**Status:** {t['status']}")
                st.write("---")
                st.markdown("### AI Summary")
                st.markdown("Ralph has identified this as a **high-priority** request regarding a system outage. He suggests replying with the standard status update.")
                if t['status'] != 'approved':
                    if st.button(f"Approve & Execute Task #{t['id']}", key=f"btn_{t['id']}"):
                        if asyncio.run(approve_ticket(t['id'])):
                            st.success("Approved! Orchestrator notified.")
                            st.rerun()

elif nav == "Task Board":
    st.title("📋 Kanban Workflow")
    import asyncio
    pending = asyncio.run(fetch_tickets(status="pending"))
    in_progress = asyncio.run(fetch_tickets(status="in_progress"))
    done = asyncio.run(fetch_tickets(status="done"))
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown('<div class="kanban-col"><h3>Inbox / Pending</h3></div>', unsafe_allow_html=True)
        for t in pending:
            st.markdown(f"""
            <div class="metric-card" style="margin-bottom: 10px;">
                <p><strong>#{t['id']}</strong>: {t['subject']}</p>
                <span style="font-size: 0.8rem; color: #888;">{t['priority']}</span>
            </div>
            """, unsafe_allow_html=True)
            
    with col2:
        st.markdown('<div class="kanban-col"><h3>In Progress</h3></div>', unsafe_allow_html=True)
        for t in in_progress:
            st.markdown(f"""
            <div class="metric-card" style="margin-bottom: 10px; border-left: 3px solid #007bff;">
                <p><strong>#{t['id']}</strong>: {t['subject']}</p>
                <span style="font-size: 0.8rem; color: #888;">Processing...</span>
            </div>
            """, unsafe_allow_html=True)
            
    with col3:
        st.markdown('<div class="kanban-col"><h3>Done</h3></div>', unsafe_allow_html=True)
        for t in done:
            st.markdown(f"""
            <div class="metric-card" style="margin-bottom: 10px; border-left: 3px solid #4CAF50;">
                <p><strong>#{t['id']}</strong>: {t['subject']}</p>
                <span style="font-size: 0.8rem; color: #4CAF50;">Completed</span>
            </div>
            """, unsafe_allow_html=True)

elif nav == "Briefings":
    st.title("☕ Morning Briefing")
    import asyncio
    briefing = asyncio.run(fetch_briefing())
    
    st.markdown(f"""
    <div class="metric-card">
        <h2>{briefing['title']}</h2>
        <hr>
        {briefing['content']}
    </div>
    """, unsafe_allow_html=True)
    
    if st.button("Regenerate Briefing"):
        with st.spinner("Ralph is synthesizing data..."):
            time.sleep(3)
            st.success("New briefing ready!")

elif nav == "Settings":
    st.title("⚙️ System Settings")
    st.subheader("Watchers Configuration")
    st.toggle("Gmail Watcher", value=True)
    st.toggle("WhatsApp Watcher", value=True)
    st.toggle("Filesystem Watcher", value=False)
    
    st.divider()
    st.subheader("AI Brain")
    st.selectbox("Reasoning Engine", ["Gemini 1.5 Pro", "GPT-4o", "Claude 3.5 Sonnet"])
    st.text_input("System Prompt Override", placeholder="I am a helpful AI employee...")
    
    if st.button("Save Configuration"):
        st.success("Settings saved successfully!")

# --- FOOTER ---
st.markdown("---")
st.caption("Ralph v2.0-Alpha | giaic-hack0-personal-ai-employee")
