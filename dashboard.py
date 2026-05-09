"""
dashboard.py — Email Automation & Reminder System
Industry-grade Streamlit Dashboard — Full-page layout, no sidebar navigation
Run: streamlit run dashboard.py
"""

import sys
import os
from pathlib import Path
import datetime as dt
import time
import json
import uuid

sys.path.insert(0, str(Path(__file__).parent))

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from sqlalchemy.orm import joinedload

from src.models import (
    Contact, Template, Campaign, Reminder, Message,
    init_db, get_session,
)
from src.mailer import Mailer
from src.renderer import render_email, preview_text
from src.scheduler import run_tick, plan_next_fires, dispatch_due
from src.utils import seed_from_csv, generate_report, get_stats, setup_logging

# ─── Page Config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Email Automation & Reminder System",
    page_icon="✉️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ─── Global CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
  @import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@700;800&family=Outfit:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

  :root {
    --brand:        #6366f1;
    --brand-light:  #a5b4fc;
    --brand-dark:   #4338ca;
    --accent:       #f472b6;
    --accent2:      #34d399;
    --success:      #10b981;
    --danger:       #f87171;
    --warn:         #fbbf24;
    --bg:           #080b14;
    --surface:      #0f1422;
    --surface2:     #151c2e;
    --surface3:     #1b2440;
    --border:       #232d45;
    --border2:      #2e3a58;
    --text:         #e2e8f0;
    --muted:        #7b8db0;
    --muted2:       #4a5a7a;
  }

  /* ── Reset & Base ── */
  html, body, [class*="css"] {
    font-family: 'Outfit', sans-serif !important;
    background-color: var(--bg) !important;
    color: var(--text) !important;
  }

  /* Hide sidebar completely */
  [data-testid="stSidebar"] { display: none !important; }
  [data-testid="collapsedControl"] { display: none !important; }
  #MainMenu, footer, header { visibility: hidden !important; }

  /* ── Main container width ── */
  .main .block-container {
    max-width: 1400px !important;
    padding: 0 2rem 3rem 2rem !important;
  }

  /* ── Top Header Bar ── */
  .top-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 22px 0 18px 0;
    border-bottom: 1px solid var(--border);
    margin-bottom: 28px;
  }
  .brand-block { display: flex; align-items: center; gap: 14px; }
  .brand-icon {
    width: 44px; height: 44px;
    background: linear-gradient(135deg, var(--brand), var(--accent));
    border-radius: 12px;
    display: flex; align-items: center; justify-content: center;
    font-size: 1.3rem;
  }
  .brand-name {
    font-family: 'Playfair Display', serif;
    font-size: 1.35rem;
    font-weight: 800;
    background: linear-gradient(90deg, #a5b4fc, #f472b6);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    line-height: 1.1;
  }
  .brand-sub {
    font-size: 0.65rem;
    color: var(--muted);
    text-transform: uppercase;
    letter-spacing: 0.14em;
    margin-top: 2px;
  }
  .header-meta {
    display: flex; align-items: center; gap: 18px;
  }
  .header-time {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.78rem;
    color: var(--muted);
    background: var(--surface2);
    border: 1px solid var(--border);
    padding: 6px 12px;
    border-radius: 8px;
  }
  .mode-badge {
    font-size: 0.72rem;
    font-weight: 600;
    padding: 5px 12px;
    border-radius: 20px;
    text-transform: uppercase;
    letter-spacing: 0.07em;
  }
  .mode-dry { background: #1e1b4b; color: #a5b4fc; border: 1px solid #3730a3; }
  .mode-live { background: #450a0a; color: #fca5a5; border: 1px solid #991b1b; }

  /* ── Section Tabs (nav) ── */
  .nav-bar {
    display: flex;
    gap: 4px;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 6px;
    margin-bottom: 28px;
    flex-wrap: wrap;
  }
  .nav-btn {
    font-family: 'Outfit', sans-serif;
    font-size: 0.82rem;
    font-weight: 600;
    padding: 8px 16px;
    border-radius: 8px;
    cursor: pointer;
    border: none;
    background: transparent;
    color: var(--muted);
    transition: all 0.18s;
    text-transform: uppercase;
    letter-spacing: 0.06em;
  }
  .nav-btn:hover { color: var(--text); background: var(--surface2); }
  .nav-btn.active { background: linear-gradient(135deg, var(--brand-dark), var(--brand)); color: white; }

  /* ── Section Header ── */
  .section-header {
    font-family: 'Playfair Display', serif;
    font-size: 1.6rem;
    font-weight: 800;
    color: var(--text);
    margin: 0 0 6px 0;
  }
  .section-sub {
    font-size: 0.85rem;
    color: var(--muted);
    margin-bottom: 24px;
  }
  .divider-line {
    height: 1px;
    background: linear-gradient(90deg, var(--brand), transparent);
    margin-bottom: 24px;
    opacity: 0.5;
  }

  /* ── Settings Row (inline, top of page) ── */
  .settings-row {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 18px 24px;
    margin-bottom: 28px;
  }
  .settings-title {
    font-size: 0.72rem;
    color: var(--muted);
    text-transform: uppercase;
    letter-spacing: 0.1em;
    font-weight: 600;
    margin-bottom: 12px;
  }

  /* ── KPI Card ── */
  .kpi-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 22px 24px;
    position: relative;
    overflow: hidden;
    transition: transform 0.2s, box-shadow 0.2s;
  }
  .kpi-card:hover {
    transform: translateY(-3px);
    box-shadow: 0 12px 40px rgba(99, 102, 241, 0.15);
  }
  .kpi-card::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 3px;
    background: linear-gradient(90deg, var(--brand), var(--brand-light));
  }
  .kpi-card.success::before { background: linear-gradient(90deg, #10b981, #6ee7b7); }
  .kpi-card.danger::before  { background: linear-gradient(90deg, #f87171, #fca5a5); }
  .kpi-card.warn::before    { background: linear-gradient(90deg, #fbbf24, #fde68a); }
  .kpi-card.accent::before  { background: linear-gradient(90deg, #f472b6, #fbcfe8); }

  .kpi-value {
    font-family: 'Playfair Display', serif;
    font-size: 2.4rem;
    font-weight: 800;
    color: var(--brand-light);
    line-height: 1;
    margin-bottom: 6px;
  }
  .kpi-label {
    font-size: 0.72rem;
    color: var(--muted);
    text-transform: uppercase;
    letter-spacing: 0.09em;
    font-weight: 600;
  }
  .kpi-delta {
    font-size: 0.78rem;
    color: var(--muted2);
    margin-top: 4px;
  }

  /* ── Panel / Card ── */
  .panel {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 24px;
    margin-bottom: 20px;
  }
  .panel-title {
    font-family: 'Outfit', sans-serif;
    font-size: 0.75rem;
    font-weight: 700;
    color: var(--muted);
    text-transform: uppercase;
    letter-spacing: 0.1em;
    margin-bottom: 16px;
    display: flex;
    align-items: center;
    gap: 8px;
  }
  .panel-title::after {
    content: '';
    flex: 1;
    height: 1px;
    background: var(--border);
  }

  /* ── Badge ── */
  .badge {
    display: inline-block;
    padding: 3px 10px;
    border-radius: 20px;
    font-size: 0.68rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.07em;
  }
  .badge-sent      { background: #022c22; color: #34d399; }
  .badge-failed    { background: #450a0a; color: #fca5a5; }
  .badge-scheduled { background: #1e1b4b; color: #a5b4fc; }
  .badge-opened    { background: #064e3b; color: #6ee7b7; }

  /* ── Timeline ── */
  .timeline-item {
    display: flex;
    gap: 12px;
    padding: 10px 0;
    border-bottom: 1px solid var(--border);
    align-items: flex-start;
  }
  .timeline-dot {
    width: 9px; height: 9px;
    border-radius: 50%;
    margin-top: 5px;
    flex-shrink: 0;
  }
  .dot-sent      { background: var(--success); box-shadow: 0 0 6px #10b981; }
  .dot-failed    { background: var(--danger);  box-shadow: 0 0 6px #f87171; }
  .dot-scheduled { background: var(--brand-light); }

  /* ── Alerts ── */
  .alert-success { background: #022c22; border: 1px solid #065f46; border-radius: 10px; padding: 12px 16px; color: #34d399; font-size: 0.86rem; }
  .alert-error   { background: #450a0a; border: 1px solid #991b1b; border-radius: 10px; padding: 12px 16px; color: #fca5a5; font-size: 0.86rem; }
  .alert-info    { background: #0c0a3e; border: 1px solid #3730a3; border-radius: 10px; padding: 12px 16px; color: #a5b4fc;  font-size: 0.86rem; }
  .alert-warn    { background: #292100; border: 1px solid #78350f; border-radius: 10px; padding: 12px 16px; color: #fde68a; font-size: 0.86rem; }

  /* ── Buttons ── */
  .stButton > button {
    background: linear-gradient(135deg, var(--brand-dark), var(--brand)) !important;
    color: white !important;
    border: none !important;
    border-radius: 8px !important;
    font-family: 'Outfit', sans-serif !important;
    font-weight: 600 !important;
    letter-spacing: 0.04em !important;
    padding: 0.5rem 1.4rem !important;
    transition: all 0.2s !important;
  }
  .stButton > button:hover {
    transform: translateY(-1px) !important;
    box-shadow: 0 6px 20px rgba(99,102,241,0.45) !important;
  }

  /* ── Inputs ── */
  .stTextInput input,
  .stTextArea textarea,
  .stSelectbox > div > div {
    background: var(--surface2) !important;
    border: 1px solid var(--border2) !important;
    color: var(--text) !important;
    border-radius: 8px !important;
    font-family: 'Outfit', sans-serif !important;
  }
  .stTextInput input:focus,
  .stTextArea textarea:focus {
    border-color: var(--brand) !important;
    box-shadow: 0 0 0 2px rgba(99,102,241,0.2) !important;
  }

  /* ── Tabs ── */
  .stTabs [data-baseweb="tab-list"] {
    background: var(--surface2) !important;
    border-radius: 10px !important;
    padding: 4px !important;
    gap: 4px !important;
    border: 1px solid var(--border) !important;
  }
  .stTabs [data-baseweb="tab"] {
    font-family: 'Outfit', sans-serif !important;
    font-weight: 600 !important;
    font-size: 0.82rem !important;
    text-transform: uppercase !important;
    letter-spacing: 0.06em !important;
    color: var(--muted) !important;
    border-radius: 7px !important;
    padding: 8px 18px !important;
    transition: all 0.18s !important;
  }
  .stTabs [aria-selected="true"] {
    background: linear-gradient(135deg, var(--brand-dark), var(--brand)) !important;
    color: white !important;
  }

  /* ── Dataframe ── */
  [data-testid="stDataFrame"] {
    border: 1px solid var(--border) !important;
    border-radius: 10px !important;
    overflow: hidden !important;
  }

  /* ── Template Preview Section ── */
  .template-card {
    background: var(--surface2);
    border: 1px solid var(--border);
    border-radius: 14px;
    overflow: hidden;
  }
  .template-card-header {
    background: var(--surface3);
    border-bottom: 1px solid var(--border);
    padding: 14px 20px;
    display: flex;
    align-items: center;
    gap: 10px;
  }
  .template-card-body { padding: 20px; }

  .template-meta-row {
    display: flex;
    gap: 8px;
    align-items: center;
    margin-bottom: 14px;
    flex-wrap: wrap;
  }
  .template-subject-label {
    font-size: 0.68rem;
    font-weight: 700;
    color: var(--muted);
    text-transform: uppercase;
    letter-spacing: 0.1em;
  }
  .template-subject-value {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.82rem;
    color: var(--accent);
    background: rgba(244,114,182,0.08);
    border: 1px solid rgba(244,114,182,0.2);
    padding: 3px 10px;
    border-radius: 6px;
  }
  .var-chip {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.7rem;
    color: #a5b4fc;
    background: rgba(165,180,252,0.1);
    border: 1px solid rgba(165,180,252,0.2);
    padding: 2px 8px;
    border-radius: 4px;
  }
  .template-body-box {
    background: #05080f;
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 18px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.8rem;
    color: #94a3b8;
    line-height: 1.7;
    white-space: pre-wrap;
    max-height: 300px;
    overflow-y: auto;
  }

  .preview-frame {
    border: 1px solid var(--border);
    border-radius: 10px;
    overflow: hidden;
    background: white;
  }
  .preview-frame-header {
    background: var(--surface3);
    border-bottom: 1px solid var(--border);
    padding: 10px 16px;
    display: flex;
    align-items: center;
    gap: 8px;
  }
  .preview-dot {
    width: 10px; height: 10px;
    border-radius: 50%;
  }

  /* ── Dryrun banner ── */
  .dryrun-banner {
    background: linear-gradient(135deg, #1e1b4b, #0c0a3e);
    border: 1px solid #4338ca;
    border-radius: 10px;
    padding: 12px 18px;
    color: #a5b4fc;
    font-size: 0.84rem;
    display: flex;
    align-items: center;
    gap: 10px;
    margin-bottom: 18px;
  }

  /* ── Tick results box ── */
  .tick-results {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 22px;
    margin-top: 14px;
  }
  .tick-results-title {
    font-family: 'Playfair Display', serif;
    font-size: 1rem;
    color: var(--brand-light);
    margin-bottom: 14px;
  }
  .tick-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 14px;
  }
  .tick-stat { }
  .tick-stat-label {
    font-size: 0.68rem;
    color: var(--muted);
    text-transform: uppercase;
    letter-spacing: 0.08em;
  }
  .tick-stat-value {
    font-family: 'Playfair Display', serif;
    font-size: 1.8rem;
    font-weight: 700;
  }

  /* ── Form container ── */
  .form-container {
    background: var(--surface2);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 28px;
  }
</style>
""", unsafe_allow_html=True)


# ─── Init ─────────────────────────────────────────────────────────────────────

@st.cache_resource
def get_engine():
    return init_db()

def get_db():
    return get_session(get_engine())

def ensure_seeded():
    session = get_db()
    stats = get_stats(session)
    if stats["total_contacts"] == 0:
        seed_from_csv(session)
    session.close()

ensure_seeded()

# ─── Session State (page nav) ─────────────────────────────────────────────────
if "page" not in st.session_state:
    st.session_state.page = "Overview"

# ─── Top Header ───────────────────────────────────────────────────────────────
if "dry_run" not in st.session_state:
    st.session_state.dry_run = True

dry_run = st.session_state.dry_run
mode_badge = '<span class="mode-badge mode-dry">🧪 Dry-Run</span>' if dry_run else '<span class="mode-badge mode-live">⚡ Live Mode</span>'

st.markdown(f"""
<div class="top-header">
  <div class="brand-block">
    <div class="brand-icon">✉️</div>
    <div>
      <div class="brand-name">Email Automation & Reminder System</div>
      <div class="brand-sub">Automation Dashboard · v2.0</div>
    </div>
  </div>
  <div class="header-meta">
    {mode_badge}
    <div class="header-time">🕐 UTC {dt.datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')}</div>
  </div>
</div>
""", unsafe_allow_html=True)

# ─── Settings Row (inline) ────────────────────────────────────────────────────
# Initialize defaults first so variables are always defined
smtp_host = os.getenv("SMTP_HOST", "smtp.gmail.com")
smtp_user = os.getenv("SMTP_USER", "")
smtp_pass = ""

with st.expander("⚙️ Settings — SMTP & Mode Configuration", expanded=False):
    s_col1, s_col2, s_col3, s_col4 = st.columns([1, 2, 2, 2])
    with s_col1:
        new_dry = st.toggle("Dry-Run Mode", value=st.session_state.dry_run,
                            help="When ON, no real emails are sent.")
        st.session_state.dry_run = new_dry
        dry_run = new_dry
    with s_col2:
        smtp_host = st.text_input("SMTP Host", value=smtp_host, label_visibility="visible")
    with s_col3:
        smtp_user = st.text_input("SMTP User", value=smtp_user, label_visibility="visible")
    with s_col4:
        smtp_pass = st.text_input("SMTP Password", value="", type="password",
                                  help="Session only, never saved.", label_visibility="visible")

    if dry_run:
        st.markdown('<div class="alert-info">🧪 <b>Dry-Run ON</b> — emails are simulated, not sent to real recipients.</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="alert-error">⚡ <b>Live Mode ON</b> — real emails will be dispatched!</div>', unsafe_allow_html=True)

# ─── Nav Bar ──────────────────────────────────────────────────────────────────
pages = ["Overview", "Contacts", "Templates", "Campaigns", "Reminders", "Messages", "Send Engine", "Reports"]
page_icons = {"Overview":"📊","Contacts":"📋","Templates":"📝","Campaigns":"📣",
              "Reminders":"⏰","Messages":"📬","Send Engine":"🚀","Reports":"📁"}

nav_cols = st.columns(len(pages))
for i, p in enumerate(pages):
    with nav_cols[i]:
        active = "active" if st.session_state.page == p else ""
        if st.button(f"{page_icons[p]} {p}", key=f"nav_{p}", use_container_width=True):
            st.session_state.page = p
            st.rerun()

page = st.session_state.page

# ─── Mailer ───────────────────────────────────────────────────────────────────
def get_mailer():
    return Mailer(
        host=smtp_host,
        port=int(os.getenv("SMTP_PORT", "465")),
        username=smtp_user,
        password=smtp_pass,
        use_tls=True,
        dry_run=dry_run,
    )

def status_badge(status: str) -> str:
    cls = {"sent": "badge-sent", "failed": "badge-failed",
           "scheduled": "badge-scheduled", "opened": "badge-opened"}.get(status, "badge-scheduled")
    return f'<span class="badge {cls}">{status}</span>'

def kpi_card(value, label, cls="", delta=None):
    delta_html = f'<div class="kpi-delta">{delta}</div>' if delta else ""
    return f"""
    <div class="kpi-card {cls}">
      <div class="kpi-value">{value}</div>
      <div class="kpi-label">{label}</div>
      {delta_html}
    </div>"""

# ══════════════════════════════════════════════════════════════════════════════
# PAGE: OVERVIEW
# ══════════════════════════════════════════════════════════════════════════════
if page == "Overview":
    st.markdown('<div class="section-header">📊 Overview</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-sub">Real-time stats across contacts, reminders, and email delivery.</div>', unsafe_allow_html=True)
    st.markdown('<div class="divider-line"></div>', unsafe_allow_html=True)

    session = get_db()
    stats = get_stats(session)

    col1, col2, col3, col4, col5 = st.columns(5)
    with col1:
        st.markdown(kpi_card(stats["total_contacts"], "Total Contacts"), unsafe_allow_html=True)
    with col2:
        st.markdown(kpi_card(stats["active_reminders"], "Active Reminders", "warn"), unsafe_allow_html=True)
    with col3:
        st.markdown(kpi_card(stats["sent"], "Emails Sent", "success",
                             delta=f"of {stats['total_messages']} total"), unsafe_allow_html=True)
    with col4:
        st.markdown(kpi_card(stats["failed"], "Failed Sends", "danger"), unsafe_allow_html=True)
    with col5:
        rate_cls = "success" if stats["delivery_rate"] >= 90 else "warn"
        st.markdown(kpi_card(f"{stats['delivery_rate']}%", "Delivery Rate", rate_cls), unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    col_left, col_right = st.columns([3, 2])

    with col_left:
        st.markdown('<div class="panel"><div class="panel-title">📈 Delivery Status Distribution</div>', unsafe_allow_html=True)
        labels = ["Sent", "Failed", "Scheduled"]
        values = [stats["sent"], stats["failed"], stats["scheduled"]]
        colors = ["#10b981", "#f87171", "#a5b4fc"]
        fig = go.Figure(go.Pie(
            labels=labels, values=values, hole=0.65,
            marker=dict(colors=colors, line=dict(color="#080b14", width=3)),
            textfont=dict(family="Outfit", size=13, color="white"),
            hovertemplate="<b>%{label}</b><br>Count: %{value}<br>%{percent}<extra></extra>",
        ))
        fig.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#e2e8f0", family="Outfit"),
            legend=dict(font=dict(color="#e2e8f0"), bgcolor="rgba(0,0,0,0)"),
            margin=dict(t=10, b=10, l=10, r=10), height=280,
            annotations=[dict(
                text=f"<b>{stats['total_messages']}</b><br>Total",
                x=0.5, y=0.5,
                font=dict(size=16, color="#e2e8f0", family="Playfair Display"),
                showarrow=False
            )],
        )
        st.plotly_chart(fig, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    with col_right:
        st.markdown('<div class="panel"><div class="panel-title">🕐 Recent Activity</div>', unsafe_allow_html=True)
        messages = session.query(Message).order_by(Message.scheduled_at_utc.desc()).limit(8).all()
        if messages:
            for msg in messages:
                contact = session.get(Contact, msg.contact_id)
                dot_cls = {"sent": "dot-sent", "failed": "dot-failed"}.get(msg.status, "dot-scheduled")
                name = contact.name if contact else "Unknown"
                ts = msg.sent_at_utc or msg.scheduled_at_utc
                ts_str = ts.strftime("%b %d, %H:%M") if ts else "—"
                st.markdown(f"""
                <div class="timeline-item">
                  <div class="timeline-dot {dot_cls}"></div>
                  <div>
                    <div style="font-size:0.84rem;font-weight:500;color:#e2e8f0">{name}</div>
                    <div style="font-size:0.73rem;color:#7b8db0">{msg.status.upper()} · {ts_str}</div>
                  </div>
                </div>""", unsafe_allow_html=True)
        else:
            st.info("No messages yet. Run the Send Engine to generate activity.")
        st.markdown('</div>', unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown('<div class="panel"><div class="panel-title">📅 Messages Activity (All Time)</div>', unsafe_allow_html=True)
    all_msgs = session.query(Message).all()
    if all_msgs:
        df_msgs = pd.DataFrame([{
            "date": (m.sent_at_utc or m.scheduled_at_utc).strftime("%Y-%m-%d")
                    if (m.sent_at_utc or m.scheduled_at_utc) else "Unknown",
            "status": m.status
        } for m in all_msgs])
        df_pivot = df_msgs.groupby(["date", "status"]).size().reset_index(name="count")
        fig2 = px.bar(df_pivot, x="date", y="count", color="status",
                      color_discrete_map={"sent": "#10b981", "failed": "#f87171", "scheduled": "#a5b4fc"},
                      template="plotly_dark", labels={"count": "Emails", "date": "Date"})
        fig2.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(21,28,46,0.6)",
            font=dict(color="#e2e8f0", family="Outfit"),
            legend=dict(bgcolor="rgba(0,0,0,0)"),
            margin=dict(t=10, b=10, l=10, r=10), height=220, bargap=0.3,
        )
        st.plotly_chart(fig2, use_container_width=True)
    else:
        st.info("No message data yet.")
    st.markdown('</div>', unsafe_allow_html=True)
    session.close()


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: CONTACTS
# ══════════════════════════════════════════════════════════════════════════════
elif page == "Contacts":
    st.markdown('<div class="section-header">📋 Contacts</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-sub">Manage your mailing list and subscription statuses.</div>', unsafe_allow_html=True)
    st.markdown('<div class="divider-line"></div>', unsafe_allow_html=True)

    tab1, tab2 = st.tabs(["👥  All Contacts", "➕  Add Contact"])

    with tab1:
        session = get_db()
        contacts = session.query(Contact).all()
        if contacts:
            df = pd.DataFrame([{
                "ID": c.id,
                "Name": c.name,
                "Email": c.email,
                "Timezone": c.timezone,
                "Unsubscribed": "🚫 Yes" if c.unsubscribed else "✅ No",
                "Created": c.created_at.strftime("%Y-%m-%d") if c.created_at else "—",
            } for c in contacts])
            search = st.text_input("🔍 Search by name or email...", placeholder="e.g. Arjun or arjun@example.com")
            if search:
                mask = df["Name"].str.contains(search, case=False) | df["Email"].str.contains(search, case=False)
                df = df[mask]
            st.dataframe(df, use_container_width=True, hide_index=True)
            st.caption(f"Showing {len(df)} of {len(contacts)} contacts")
            st.markdown("---")
            st.markdown('<div class="panel-title">Toggle Unsubscribe Status</div>', unsafe_allow_html=True)
            contact_emails = [c.email for c in contacts]
            sel_email = st.selectbox("Select contact email", contact_emails)
            if st.button("Toggle Unsubscribe"):
                c = session.query(Contact).filter_by(email=sel_email).first()
                if c:
                    c.unsubscribed = not c.unsubscribed
                    session.commit()
                    st.success(f"{'Unsubscribed' if c.unsubscribed else 'Re-subscribed'}: {sel_email}")
                    st.rerun()
        else:
            st.info("No contacts found.")
        session.close()

    with tab2:
        st.markdown('<div class="form-container">', unsafe_allow_html=True)
        st.markdown('<div class="panel-title">Add New Contact</div>', unsafe_allow_html=True)
        with st.form("add_contact_form"):
            c_name  = st.text_input("Full Name *", placeholder="e.g. Arjun Sharma")
            c_email = st.text_input("Email Address *", placeholder="arjun@example.com")
            c_tz    = st.selectbox("Timezone", ["Asia/Kolkata", "Asia/Mumbai", "UTC", "US/Eastern", "Europe/London"])
            submitted = st.form_submit_button("➕ Add Contact")
        st.markdown('</div>', unsafe_allow_html=True)

        if submitted:
            if not c_name or not c_email:
                st.error("Name and Email are required.")
            else:
                session = get_db()
                if session.query(Contact).filter_by(email=c_email).first():
                    st.warning(f"Contact with email {c_email} already exists.")
                else:
                    session.add(Contact(id=str(uuid.uuid4()), name=c_name, email=c_email, timezone=c_tz))
                    session.commit()
                    st.success(f"✅ Contact '{c_name}' added successfully!")
                session.close()


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: TEMPLATES
# ══════════════════════════════════════════════════════════════════════════════
elif page == "Templates":
    st.markdown('<div class="section-header">📝 Email Templates</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-sub">Create and preview reusable email templates with dynamic variables.</div>', unsafe_allow_html=True)
    st.markdown('<div class="divider-line"></div>', unsafe_allow_html=True)

    tab1, tab2 = st.tabs(["📚  All Templates", "✏️  Create Template"])

    with tab1:
        session = get_db()
        templates = session.query(Template).all()

        if templates:
            # Template selector with pill-style chips
            tmpl_names = [t.name for t in templates]
            sel_tmpl_name = st.selectbox("Select a template to inspect", tmpl_names)
            tmpl = next(t for t in templates if t.name == sel_tmpl_name)

            st.markdown("<br>", unsafe_allow_html=True)

            # ── Template Card ──
            vars_detected = []
            import re
            vars_detected = list(set(re.findall(r'\{\{(\w+)\}\}', (tmpl.subject or "") + (tmpl.body_md or ""))))
            var_chips = " ".join([f'<span class="var-chip">{{{{{v}}}}}</span>' for v in vars_detected])

            st.markdown(f"""
            <div class="template-card">
              <div class="template-card-header">
                <span style="font-size:1rem">📄</span>
                <span style="font-family:'Outfit',sans-serif;font-weight:700;font-size:0.95rem;color:#e2e8f0">{tmpl.name}</span>
                <span style="flex:1"></span>
                <span style="font-size:0.68rem;color:var(--muted)">{tmpl.created_at.strftime('%Y-%m-%d') if tmpl.created_at else '—'}</span>
              </div>
              <div class="template-card-body">
                <div class="template-meta-row">
                  <span class="template-subject-label">Subject:</span>
                  <span class="template-subject-value">{tmpl.subject}</span>
                </div>
                <div class="template-meta-row" style="margin-bottom:18px">
                  <span class="template-subject-label">Variables:</span>
                  {var_chips if var_chips else '<span style="color:var(--muted2);font-size:0.75rem">None detected</span>'}
                </div>
              </div>
            </div>
            """, unsafe_allow_html=True)

            st.markdown("<br>", unsafe_allow_html=True)
            col_l, col_r = st.columns(2)

            with col_l:
                st.markdown('<div class="panel-title">📝 Body Source (Markdown)</div>', unsafe_allow_html=True)
                st.markdown(f'<div class="template-body-box">{tmpl.body_md}</div>', unsafe_allow_html=True)

            with col_r:
                st.markdown('<div class="panel-title">👁️ Rendered Preview</div>', unsafe_allow_html=True)
                st.markdown("""
                <div class="preview-frame-header">
                  <div class="preview-dot" style="background:#f87171"></div>
                  <div class="preview-dot" style="background:#fbbf24"></div>
                  <div class="preview-dot" style="background:#34d399"></div>
                  <span style="margin-left:8px;font-size:0.72rem;color:var(--muted)">Email Preview</span>
                </div>
                """, unsafe_allow_html=True)
                try:
                    _, html = render_email(tmpl.subject, tmpl.body_md, {
                        "name": "Sample User",
                        "email": "user@example.com",
                        "reminder_title": "Your Reminder Title",
                    })
                    st.components.v1.html(html, height=380, scrolling=True)
                except Exception as e:
                    st.error(f"Preview error: {e}")

            # ── Template Stats ──
            st.markdown("<br>", unsafe_allow_html=True)
            msg_count = session.query(Message).filter(
                Message.campaign_id.in_(
                    [c.id for c in session.query(Campaign).filter_by(template_id=tmpl.id).all()]
                )
            ).count()
            camp_count = session.query(Campaign).filter_by(template_id=tmpl.id).count()

            mc1, mc2, mc3 = st.columns(3)
            with mc1:
                st.markdown(kpi_card(camp_count, "Campaigns Using This"), unsafe_allow_html=True)
            with mc2:
                st.markdown(kpi_card(msg_count, "Messages Sent"), unsafe_allow_html=True)
            with mc3:
                st.markdown(kpi_card(len(vars_detected), "Template Variables"), unsafe_allow_html=True)

        else:
            st.markdown('<div class="alert-info">📭 No templates found. Switch to the <b>Create Template</b> tab to add one.</div>', unsafe_allow_html=True)
        session.close()

    with tab2:
        st.markdown('<div class="form-container">', unsafe_allow_html=True)
        st.markdown('<div class="panel-title">Create New Template</div>', unsafe_allow_html=True)
        st.markdown("""
        <div class="alert-info" style="margin-bottom:18px">
          💡 Use <code>{{name}}</code>, <code>{{email}}</code>, <code>{{reminder_title}}</code> as dynamic variables in subject and body.
        </div>
        """, unsafe_allow_html=True)
        with st.form("create_template_form"):
            t_name    = st.text_input("Template Name *", placeholder="e.g. Weekly Standup Reminder")
            t_subject = st.text_input("Subject Line *",  placeholder="Hi {{name}}, your session starts at 7 PM!")
            t_body    = st.text_area(
                "Body (Markdown) *", height=260,
                placeholder="Hi {{name}},\n\nThis is a reminder about your **{{reminder_title}}**.\n\nPlease be available on time.\n\n— Team",
            )
            submitted = st.form_submit_button("💾 Save Template")
        st.markdown('</div>', unsafe_allow_html=True)

        if submitted:
            if not all([t_name, t_subject, t_body]):
                st.error("All fields are required.")
            else:
                session = get_db()
                if session.query(Template).filter_by(name=t_name).first():
                    st.warning("A template with this name already exists.")
                else:
                    session.add(Template(
                        id=str(uuid.uuid4()), name=t_name,
                        subject=t_subject, body_md=t_body,
                        created_at=dt.datetime.utcnow(),
                    ))
                    session.commit()
                    st.success(f"✅ Template '{t_name}' saved successfully!")
                session.close()


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: CAMPAIGNS
# ══════════════════════════════════════════════════════════════════════════════
elif page == "Campaigns":
    st.markdown('<div class="section-header">📣 Campaigns</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-sub">Group your reminders under named campaigns with sender identity.</div>', unsafe_allow_html=True)
    st.markdown('<div class="divider-line"></div>', unsafe_allow_html=True)

    tab1, tab2 = st.tabs(["📋  All Campaigns", "➕  Create Campaign"])

    with tab1:
        session = get_db()
        campaigns = session.query(Campaign).all()
        if campaigns:
            df = pd.DataFrame([{
                "Name": c.name,
                "Template": session.get(Template, c.template_id).name if session.get(Template, c.template_id) else "—",
                "Sender": f"{c.sender_name} <{c.sender_email}>",
                "Created": c.created_at.strftime("%Y-%m-%d") if c.created_at else "—",
                "Messages": session.query(Message).filter_by(campaign_id=c.id).count(),
            } for c in campaigns])
            st.dataframe(df, use_container_width=True, hide_index=True)
        else:
            st.info("No campaigns yet.")
        session.close()

    with tab2:
        session = get_db()
        templates = session.query(Template).all()
        session.close()

        if not templates:
            st.markdown('<div class="alert-warn">⚠️ Create at least one template before creating a campaign.</div>', unsafe_allow_html=True)
        else:
            st.markdown('<div class="form-container">', unsafe_allow_html=True)
            st.markdown('<div class="panel-title">Create New Campaign</div>', unsafe_allow_html=True)
            with st.form("create_campaign_form"):
                camp_name    = st.text_input("Campaign Name *", placeholder="e.g. Q3 Onboarding Drip")
                tmpl_opts    = {t.name: t.id for t in templates}
                sel_tmpl     = st.selectbox("Template *", list(tmpl_opts.keys()))
                sender_name  = st.text_input("Sender Name *",  placeholder="e.g. HR Team")
                sender_email = st.text_input("Sender Email *", placeholder="hr@company.com")
                submitted    = st.form_submit_button("📣 Create Campaign")
            st.markdown('</div>', unsafe_allow_html=True)

            if submitted:
                if not all([camp_name, sender_name, sender_email]):
                    st.error("All fields required.")
                else:
                    session = get_db()
                    session.add(Campaign(
                        id=str(uuid.uuid4()), name=camp_name,
                        template_id=tmpl_opts[sel_tmpl],
                        sender_name=sender_name, sender_email=sender_email,
                        created_at=dt.datetime.utcnow(),
                    ))
                    session.commit()
                    session.close()
                    st.success(f"✅ Campaign '{camp_name}' created!")


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: REMINDERS
# ══════════════════════════════════════════════════════════════════════════════
elif page == "Reminders":
    st.markdown('<div class="section-header">⏰ Reminders</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-sub">Schedule one-off or recurring email reminders per contact.</div>', unsafe_allow_html=True)
    st.markdown('<div class="divider-line"></div>', unsafe_allow_html=True)

    tab1, tab2 = st.tabs(["📋  All Reminders", "➕  Schedule Reminder"])

    with tab1:
        session = get_db()
        reminders = session.query(Reminder).all()
        if reminders:
            df = pd.DataFrame([{
                "Title": r.title,
                "Contact": session.get(Contact, r.contact_id).name if session.get(Contact, r.contact_id) else "—",
                "Campaign": session.get(Campaign, r.campaign_id).name if session.get(Campaign, r.campaign_id) else "—",
                "Start (UTC)": r.start_at_utc.strftime("%Y-%m-%d %H:%M") if r.start_at_utc else "—",
                "RRULE": r.rrule or "One-off",
                "Active": "✅" if r.active else "⏸️",
                "Last Fired": r.last_fired_at_utc.strftime("%Y-%m-%d %H:%M") if r.last_fired_at_utc else "Not yet",
            } for r in reminders])
            st.dataframe(df, use_container_width=True, hide_index=True)

            st.markdown("---")
            st.markdown('<div class="panel-title">Toggle Reminder Active Status</div>', unsafe_allow_html=True)
            reminder_titles = [r.title for r in reminders]
            sel_r = st.selectbox("Select reminder", reminder_titles, key="toggle_reminder")
            if st.button("Toggle Active"):
                r = session.query(Reminder).filter_by(title=sel_r).first()
                if r:
                    r.active = not r.active
                    session.commit()
                    st.success(f"Reminder '{sel_r}' is now {'active' if r.active else 'paused'}.")
                    st.rerun()
        else:
            st.info("No reminders yet.")
        session.close()

    with tab2:
        session = get_db()
        contacts = session.query(Contact).filter(Contact.unsubscribed == False).all()
        campaigns = session.query(Campaign).all()
        session.close()

        if not contacts or not campaigns:
            st.markdown('<div class="alert-warn">⚠️ You need at least one active contact and one campaign to schedule a reminder.</div>', unsafe_allow_html=True)
        else:
            st.markdown('<div class="form-container">', unsafe_allow_html=True)
            st.markdown('<div class="panel-title">Schedule New Reminder</div>', unsafe_allow_html=True)
            with st.form("create_reminder_form"):
                r_title = st.text_input("Reminder Title *", placeholder="e.g. Weekly Sync Meeting")
                contact_opts  = {c.name: c.id for c in contacts}
                campaign_opts = {c.name: c.id for c in campaigns}
                sel_contact  = st.selectbox("Contact *",  list(contact_opts.keys()))
                sel_campaign = st.selectbox("Campaign *", list(campaign_opts.keys()))

                col_d, col_t = st.columns(2)
                with col_d:
                    r_date = st.date_input("Start Date (UTC) *", value=dt.date.today())
                with col_t:
                    r_time = st.time_input("Start Time (UTC) *", value=dt.time(9, 0))

                r_rrule = st.text_input(
                    "RRULE (optional — leave blank for one-off)",
                    placeholder="e.g. FREQ=WEEKLY;BYDAY=MO,WE",
                    help="RFC 5545 RRULE. E.g. FREQ=DAILY;BYHOUR=9 or FREQ=WEEKLY;BYDAY=MO",
                )
                rrule_presets = {
                    "One-off (no recurrence)":   "",
                    "Daily at 9 AM":             "FREQ=DAILY;BYHOUR=9;BYMINUTE=0;BYSECOND=0",
                    "Every Monday":              "FREQ=WEEKLY;BYDAY=MO",
                    "Mon, Wed, Fri":             "FREQ=WEEKLY;BYDAY=MO,WE,FR",
                    "1st of every month":        "FREQ=MONTHLY;BYMONTHDAY=1",
                }
                preset = st.selectbox("Quick RRULE Presets", list(rrule_presets.keys()))
                submitted = st.form_submit_button("⏰ Schedule Reminder")
            st.markdown('</div>', unsafe_allow_html=True)

            if submitted:
                final_rrule = r_rrule.strip() or rrule_presets[preset] or None
                start_dt = dt.datetime.combine(r_date, r_time)
                session = get_db()
                session.add(Reminder(
                    id=str(uuid.uuid4()), title=r_title,
                    contact_id=contact_opts[sel_contact],
                    campaign_id=campaign_opts[sel_campaign],
                    start_at_utc=start_dt, rrule=final_rrule, active=True,
                ))
                session.commit()
                session.close()
                st.success(
                    f"✅ Reminder '{r_title}' scheduled for {start_dt.strftime('%Y-%m-%d %H:%M')} UTC"
                    + (f" — RRULE: {final_rrule}" if final_rrule else " (one-off).")
                )


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: MESSAGES
# ══════════════════════════════════════════════════════════════════════════════
elif page == "Messages":
    st.markdown('<div class="section-header">📬 Message Log</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-sub">Full delivery history with filtering and search.</div>', unsafe_allow_html=True)
    st.markdown('<div class="divider-line"></div>', unsafe_allow_html=True)

    session = get_db()
    col_f1, col_f2 = st.columns(2)
    with col_f1:
        status_filter = st.multiselect(
            "Filter by Status", ["sent", "failed", "scheduled", "opened"],
            default=["sent", "failed", "scheduled"],
        )
    with col_f2:
        search_msg = st.text_input("🔍 Search by subject or contact name")

    messages = session.query(Message).order_by(Message.scheduled_at_utc.desc()).all()
    rows = []
    for msg in messages:
        if msg.status not in status_filter:
            continue
        contact  = session.get(Contact, msg.contact_id)
        campaign = session.get(Campaign, msg.campaign_id)
        rows.append({
            "Status":          msg.status,
            "Contact":         contact.name if contact else "—",
            "Email":           contact.email if contact else "—",
            "Campaign":        campaign.name if campaign else "—",
            "Subject":         msg.subject or "—",
            "Scheduled (UTC)": msg.scheduled_at_utc.strftime("%Y-%m-%d %H:%M") if msg.scheduled_at_utc else "—",
            "Sent (UTC)":      msg.sent_at_utc.strftime("%Y-%m-%d %H:%M") if msg.sent_at_utc else "—",
            "Dry Run":         "🧪" if msg.dry_run else "📨",
            "Error":           msg.error or "",
        })

    df = pd.DataFrame(rows)
    if search_msg and not df.empty:
        mask = (df["Subject"].str.contains(search_msg, case=False, na=False) |
                df["Contact"].str.contains(search_msg, case=False, na=False))
        df = df[mask]

    if not df.empty:
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.caption(f"{len(df)} messages shown")
    else:
        st.info("No messages match the current filter.")
    session.close()


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: SEND ENGINE
# ══════════════════════════════════════════════════════════════════════════════
elif page == "Send Engine":
    st.markdown('<div class="section-header">🚀 Send Engine</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-sub">Trigger the scheduler manually, run test sends, or execute bulk operations.</div>', unsafe_allow_html=True)
    st.markdown('<div class="divider-line"></div>', unsafe_allow_html=True)

    if dry_run:
        st.markdown('<div class="dryrun-banner">🧪 <b>DRY-RUN MODE ACTIVE</b> — All sends are simulated. No real emails will be dispatched.</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="alert-error" style="margin-bottom:18px">⚡ <b>LIVE MODE</b> — Emails will be sent to real recipients!</div>', unsafe_allow_html=True)

    col1, col2 = st.columns(2)

    with col1:
        st.markdown('<div class="panel"><div class="panel-title">▶️ Manual Tick</div>', unsafe_allow_html=True)
        st.markdown("Run a single scheduler tick — plan fires for due reminders and dispatch pending messages.")

        use_custom_time = st.checkbox("Use custom time (for testing past reminders)")
        if use_custom_time:
            test_date = st.date_input("Test Date", value=dt.date(2025, 8, 1))
            test_time_val = st.time_input("Test Time (UTC)", value=dt.time(14, 0))
            test_now = dt.datetime.combine(test_date, test_time_val)
        else:
            test_now = None

        if st.button("▶️ Run Single Tick", use_container_width=True):
            mailer = get_mailer()
            now = test_now or dt.datetime.utcnow()
            with st.spinner(f"Running tick at {now.strftime('%Y-%m-%d %H:%M:%S')} UTC..."):
                results = run_tick(mailer, now)

            st.markdown(f"""
            <div class="tick-results">
              <div class="tick-results-title">Tick Results</div>
              <div class="tick-grid">
                <div class="tick-stat">
                  <div class="tick-stat-label">Planned</div>
                  <div class="tick-stat-value" style="color:#a5b4fc">{results.get('planned',0)}</div>
                </div>
                <div class="tick-stat">
                  <div class="tick-stat-label">Sent</div>
                  <div class="tick-stat-value" style="color:#10b981">{results.get('sent',0)}</div>
                </div>
                <div class="tick-stat">
                  <div class="tick-stat-label">Failed</div>
                  <div class="tick-stat-value" style="color:#f87171">{results.get('failed',0)}</div>
                </div>
                <div class="tick-stat">
                  <div class="tick-stat-label">Skipped</div>
                  <div class="tick-stat-value" style="color:#fbbf24">{results.get('skipped_unsubscribed',0)}</div>
                </div>
              </div>
            </div>
            """, unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

    with col2:
        st.markdown('<div class="panel"><div class="panel-title">📧 Quick Test Send</div>', unsafe_allow_html=True)
        st.markdown("Send a test email to a specific contact using a selected template.")

        session = get_db()
        contacts  = session.query(Contact).filter(Contact.unsubscribed == False).all()
        templates = session.query(Template).all()
        campaigns = session.query(Campaign).all()
        session.close()

        if contacts and templates and campaigns:
            contact_opts = {c.name: c for c in contacts}
            tmpl_opts    = {t.name: t for t in templates}
            camp_opts    = {c.name: c for c in campaigns}

            sel_contact = st.selectbox("Recipient",               list(contact_opts.keys()), key="test_contact")
            sel_tmpl    = st.selectbox("Template",                list(tmpl_opts.keys()),    key="test_tmpl")
            sel_camp    = st.selectbox("Campaign (sender info)",  list(camp_opts.keys()),    key="test_camp")
            test_title  = st.text_input("Reminder Title", value="Test Reminder")

            if st.button("📧 Send Test Email", use_container_width=True):
                c    = contact_opts[sel_contact]
                t    = tmpl_opts[sel_tmpl]
                camp = camp_opts[sel_camp]
                mailer = get_mailer()
                try:
                    subject, html = render_email(t.subject, t.body_md, {
                        "name": c.name, "email": c.email, "reminder_title": test_title
                    })
                    result = mailer.send_html(camp.sender_name, camp.sender_email, c.email, subject, html)
                    if result["ok"]:
                        st.success(f"✅ {'[DRY-RUN] Simulated' if dry_run else 'Sent'} to {c.email}")
                        st.markdown(f"**Subject:** {subject}")
                        with st.expander("📄 View Rendered Email"):
                            st.components.v1.html(html, height=400, scrolling=True)
                        session = get_db()
                        session.add(Message(
                            id=str(uuid.uuid4()), campaign_id=camp.id, contact_id=c.id,
                            scheduled_at_utc=dt.datetime.utcnow(), sent_at_utc=dt.datetime.utcnow(),
                            status="sent", subject=subject, body_rendered_html=html,
                            provider_msg_id=result.get("provider_msg_id"), dry_run=dry_run,
                        ))
                        session.commit()
                        session.close()
                    else:
                        st.error(f"❌ Send failed: {result.get('error')}")
                except Exception as e:
                    st.error(f"❌ Error: {e}")
        else:
            st.markdown('<div class="alert-warn">⚠️ Need at least one contact, template, and campaign.</div>', unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown('<div class="panel-title">⚙️ Bulk Operations</div>', unsafe_allow_html=True)
    col_b1, col_b2, col_b3 = st.columns(3)
    with col_b1:
        if st.button("🌱 Re-Seed Database", use_container_width=True):
            session = get_db()
            counts = seed_from_csv(session)
            session.close()
            st.success(f"Seeded: {counts}")
    with col_b2:
        if st.button("📊 Generate Report", use_container_width=True):
            session = get_db()
            path = generate_report(session)
            session.close()
            st.success(f"Report saved: {path}")
            with open(path, "rb") as f:
                st.download_button("⬇️ Download CSV", f, file_name=os.path.basename(path), mime="text/csv")
    with col_b3:
        if st.button("🔄 Refresh Dashboard", use_container_width=True):
            st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: REPORTS
# ══════════════════════════════════════════════════════════════════════════════
elif page == "Reports":
    st.markdown('<div class="section-header">📁 Reports & Analytics</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-sub">Campaign performance, delivery summaries, and CSV exports.</div>', unsafe_allow_html=True)
    st.markdown('<div class="divider-line"></div>', unsafe_allow_html=True)

    session = get_db()
    stats = get_stats(session)

    st.markdown('<div class="panel-title">Delivery Summary</div>', unsafe_allow_html=True)
    col1, col2, col3, col4 = st.columns(4)
    with col1: st.metric("Total Sent",      stats["sent"])
    with col2: st.metric("Failed",          stats["failed"])
    with col3: st.metric("Scheduled",       stats["scheduled"])
    with col4: st.metric("Delivery Rate",   f"{stats['delivery_rate']}%")

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown('<div class="panel-title">Campaign Performance</div>', unsafe_allow_html=True)

    campaigns = session.query(Campaign).all()
    camp_data = []
    for c in campaigns:
        msgs  = session.query(Message).filter_by(campaign_id=c.id).all()
        total = len(msgs)
        sent  = sum(1 for m in msgs if m.status == "sent")
        failed= sum(1 for m in msgs if m.status == "failed")
        camp_data.append({
            "Campaign": c.name, "Total": total, "Sent": sent,
            "Failed": failed, "Rate": f"{round(sent/total*100)}%" if total else "0%",
        })

    if camp_data:
        df_camps = pd.DataFrame(camp_data)
        st.dataframe(df_camps, use_container_width=True, hide_index=True)
        fig = px.bar(
            df_camps, x="Campaign", y=["Sent", "Failed"], barmode="group",
            color_discrete_map={"Sent": "#10b981", "Failed": "#f87171"},
            template="plotly_dark",
        )
        fig.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(21,28,46,0.6)",
            font=dict(color="#e2e8f0", family="Outfit"),
            legend=dict(bgcolor="rgba(0,0,0,0)"),
            height=250, margin=dict(t=10, b=10),
        )
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown('<div class="panel-title">Export Report</div>', unsafe_allow_html=True)
    if st.button("📊 Generate Full CSV Report"):
        path = generate_report(session)
        with open(path, "rb") as f:
            st.download_button("⬇️ Download Report", f, file_name=os.path.basename(path), mime="text/csv")
        st.success(f"Report ready: {path}")

    outputs_dir = Path(__file__).parent / "outputs"
    if outputs_dir.exists():
        files = list(outputs_dir.glob("*.csv"))
        if files:
            st.markdown("<br>", unsafe_allow_html=True)
            st.markdown('<div class="panel-title">Previous Reports</div>', unsafe_allow_html=True)
            for f in sorted(files, reverse=True)[:5]:
                col_a, col_b = st.columns([4, 1])
                with col_a:
                    st.markdown(f"📄 `{f.name}`")
                with col_b:
                    with open(f, "rb") as fp:
                        st.download_button("⬇️", fp, file_name=f.name, mime="text/csv", key=str(f))

    session.close()