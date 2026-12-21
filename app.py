"""
app.py: the screen for your Career Prep Agent.

This file is the screen: you don't need to change it. It runs the agent in graph.py, which
uses the four modules (reader.py, researcher.py, matcher.py, planner.py). Run it with:

    python -m streamlit run app.py

Make it yours: your name comes from MY_NAME in .env; change the colours in
.streamlit/config.toml and ACCENT / ACCENT_2 in the LOOK section below.
"""
# On Streamlit Cloud, ChromaDB may need a newer SQLite. If the deploy log says
# "unsupported version of sqlite3", add the line  pysqlite3-binary  to
# requirements.txt: these lines then switch to it. On your laptop they do nothing.
import sys

try:
    __import__("pysqlite3")
    sys.modules["sqlite3"] = sys.modules.pop("pysqlite3")
except ImportError:
    pass

# Windows 11 "Smart App Control" blocks meteorjson, a brand-new JSON library that LangSmith
# and LangGraph load in place of orjson. orjson does the same job and is trusted, so it
# stands in. Elsewhere meteorjson loads and this does nothing.
try:
    import meteorjson  # noqa: F401
except ImportError:
    import orjson
    sys.modules["meteorjson"] = orjson

import ast
import html
import importlib
import io
import json
import os
import re
import tempfile
import time
from pathlib import Path
from urllib.parse import urlparse

import streamlit as st
from dotenv import load_dotenv

HERE = Path(__file__).resolve().parent
load_dotenv(HERE / ".env")

# On Streamlit Cloud your name and keys live in Secrets: copy them where the modules look
try:
    for _key, _value in st.secrets.items():
        if isinstance(_value, str):
            os.environ.setdefault(_key, _value)
except Exception:
    pass

MY_NAME = os.getenv("MY_NAME", "").strip() or "My"
OWNER = f"{MY_NAME}'s" if MY_NAME != "My" else "My"
MAX_RUNS = 3  # runs per visitor, so your free quota lasts

TITLE = f"AI Career Prep Agent · {MY_NAME}" if MY_NAME != "My" else "AI Career Prep Agent"  # the browser tab
LOGO = HERE / "logo.png"  # the tab icon
st.set_page_config(page_title=TITLE, page_icon=str(LOGO) if LOGO.exists() else "🚀", layout="wide")

# ---------------------------------------------------------------- THE LOOK (make it yours)
ACCENT = "#7C3AED"    # the main colour (violet)
ACCENT_2 = "#DB2777"  # the second colour, for gradients (pink)

CSS = """
.block-container, [data-testid="stMainBlockContainer"] { max-width: 1180px; padding-top: 0; padding-bottom: 3rem; }
[data-testid="stHeader"] { background: transparent; pointer-events: none; }
[data-testid="stHeader"] :is(button, a) { pointer-events: auto; }
:root { --ink: #1E1B4B; --muted: #6B7280; --line: #E9E4FB; --soft: #F7F5FF; }
/* the textures: a dot grid on the page; glows and dots in the sidebar */
[data-testid="stMain"] { container-type: inline-size; scroll-behavior: smooth; background-attachment: local; background:
  radial-gradient(900px 380px at 92% -120px, color-mix(in srgb, var(--accent-2) 10%, transparent), transparent 70%),
  radial-gradient(900px 420px at 0% -120px, color-mix(in srgb, var(--accent) 12%, transparent), transparent 70%),
  radial-gradient(circle at 1px 1px, #E2DBFA 1.1px, transparent 0) 0 0 / 22px 22px, #FBFAFF; }
section[data-testid="stSidebar"] { background:
  radial-gradient(460px 280px at 0% 0%, color-mix(in srgb, var(--accent) 42%, transparent), transparent 70%),
  radial-gradient(420px 300px at 100% 100%, color-mix(in srgb, var(--accent-2) 26%, transparent), transparent 70%),
  radial-gradient(circle at 1px 1px, rgba(255,255,255,.07) 1px, transparent 0) 0 0 / 18px 18px, #1E1B4B; }
/* the top bar: the full width of the page, fixed at the top while you scroll */
[data-testid="stElementContainer"]:has(.topbar) { position: sticky; top: 0; z-index: 999980; width: 100cqw !important; max-width: none;
  margin: -1rem 0 0 calc(50% - 50cqw); }
.topbar { height: 60px; display: flex; align-items: center; justify-content: space-between; gap: 14px; padding: 0 64px 0 28px;
  background: rgba(255,255,255,.88); border-bottom: 1px solid var(--line);
  -webkit-backdrop-filter: blur(14px) saturate(1.4); backdrop-filter: blur(14px) saturate(1.4); }
.stApp:has([data-testid="stExpandSidebarButton"]) .topbar { padding-left: 64px; }  /* room for the sidebar's open button */
.tb-crumbs { display: flex; align-items: center; gap: 10px; min-width: 0; white-space: nowrap; font-size: .92rem; color: var(--muted); }
.tb-crumbs > span { display: inline-flex; align-items: center; gap: 8px; }
.tb-crumbs .ico { color: var(--accent); }
.tb-crumbs b { color: var(--ink); font-weight: 700; overflow: hidden; text-overflow: ellipsis; }
.tb-crumbs .sep { color: #C4B5FD; font-weight: 700; }
.tb-right { display: flex; align-items: center; gap: 8px; flex-shrink: 0; }
.tb-chip { display: inline-flex; align-items: center; gap: 7px; padding: 6px 12px; border-radius: 10px; font-size: .8rem; font-weight: 700;
  white-space: nowrap; background: #fff; border: 1px solid var(--line); color: #4C1D95; }
.tb-chip i { width: 7px; height: 7px; border-radius: 50%; background: currentColor; }
.tb-chip.ready { background: #F0FDF4; border-color: #BBF7D0; color: #15803D; }
.tb-chip.busy { background: #F5F3FF; border-color: #DDD6FE; color: var(--accent); }
.tb-chip.busy i { animation: blink 1s infinite; }
.tb-chip.locked { background: #FFFBEB; border-color: #FDE68A; color: #B45309; }
.tb-chip .ico { color: #F59E0B; }
@keyframes blink { 50% { opacity: .2; } }
/* Streamlit's own "Running · Stop" sign: a small pill at the bottom right, out of the top bar's way */
[data-testid="stStatusWidget"] { position: fixed; right: 18px; bottom: 18px; padding: 2px 10px; border-radius: 999px; background: #fff;
  border: 1px solid var(--line); box-shadow: 0 10px 24px -12px rgba(30,27,75,.45); }
/* the banner, with a fine grid fading in from the right */
.hero { position: relative; overflow: hidden; border-radius: 24px; padding: 28px 34px 26px; margin: 0 0 20px; color: #fff;
  background: radial-gradient(700px 260px at 100% 0%, color-mix(in srgb, var(--accent-2) 55%, transparent), transparent 70%),
              linear-gradient(135deg, #1E1B4B 0%, #3B1A8F 55%, var(--accent) 100%);
  box-shadow: 0 26px 50px -28px rgba(76, 29, 149, .7); }
.hero::before { content: ""; position: absolute; inset: 0; pointer-events: none;
  background-image: linear-gradient(rgba(255,255,255,.08) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,.08) 1px, transparent 1px);
  background-size: 30px 30px; -webkit-mask-image: linear-gradient(105deg, transparent 30%, #000 95%); mask-image: linear-gradient(105deg, transparent 30%, #000 95%); }
.hero > * { position: relative; }
.hero-top { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; justify-content: space-between; margin-bottom: 16px; }
.badge { display: inline-flex; align-items: center; gap: 8px; padding: 5px 12px; border-radius: 999px; font-size: .78rem; font-weight: 600;
  background: rgba(255,255,255,.12); border: 1px solid rgba(255,255,255,.2); }
.pulse { width: 8px; height: 8px; border-radius: 50%; background: #4ADE80; animation: pulse 1.8s infinite; }
@keyframes pulse { 0% { box-shadow: 0 0 0 0 rgba(74,222,128,.6); } 70% { box-shadow: 0 0 0 9px rgba(74,222,128,0); } 100% { box-shadow: 0 0 0 0 rgba(74,222,128,0); } }
.hero-by { font-size: .8rem; color: rgba(255,255,255,.7); }
.hero-title { font-size: clamp(1.9rem, 3.6vw, 3rem); font-weight: 800; line-height: 1.08; letter-spacing: -.02em; margin: 0 0 10px; color: #fff; }
.hero-title .grad { background: linear-gradient(90deg, #DDD6FE, #F9A8D4); -webkit-background-clip: text; background-clip: text; color: transparent; }
.hero-sub { max-width: 720px; font-size: 1.02rem; line-height: 1.55; color: rgba(255,255,255,.82); margin: 0 0 18px; }
.flow { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
.flow-step { display: inline-flex; align-items: center; gap: 8px; padding: 6px 12px 6px 6px; border-radius: 12px; font-size: .85rem; font-weight: 600;
  background: rgba(255,255,255,.09); border: 1px solid rgba(255,255,255,.16); }
.flow-step b { display: inline-grid; place-items: center; width: 22px; height: 22px; border-radius: 7px; background: #fff; color: var(--accent); font-size: .75rem; }
.flow-arrow { color: rgba(255,255,255,.45); }
/* the sample note */
.sample { display: flex; gap: 12px; align-items: center; padding: 12px 16px; margin: 0 0 18px; border-radius: 14px; font-size: .93rem;
  background: #FFF7ED; border: 1px solid #FED7AA; color: #7C2D12; }
/* the live step tracker */
.tracker { border: 1px solid var(--line); border-radius: 20px; padding: 18px; margin: 0 0 20px; background: #fff;
  box-shadow: 0 14px 34px -22px rgba(30,27,75,.45); }
.tracker-head { display: flex; justify-content: space-between; align-items: center; gap: 10px; margin-bottom: 12px; font-weight: 700; color: var(--ink); }
.tracker-head .count { font-weight: 600; color: var(--muted); font-size: .85rem; }
.bar { height: 6px; border-radius: 99px; background: #EEEAFE; overflow: hidden; margin-bottom: 14px; }
.bar span { display: block; height: 100%; border-radius: 99px; background: linear-gradient(90deg, var(--accent), var(--accent-2)); transition: width .6s ease; }
.steps { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 10px; }
.step { border: 1px solid var(--line); border-radius: 14px; padding: 12px; background: var(--soft); color: var(--muted); }
.step .ico { width: 30px; height: 30px; border-radius: 10px; display: grid; place-items: center; font-weight: 800; margin-bottom: 8px;
  background: #fff; border: 1px solid var(--line); color: var(--muted); }
.step .nm { font-weight: 700; color: var(--ink); font-size: .92rem; }
.step .nt { font-size: .82rem; margin-top: 2px; }
.step .tl { font-size: .72rem; margin-top: 6px; opacity: .8; }
.step.done { background: #F0FDF4; border-color: #BBF7D0; }
.step.done .ico { background: #16A34A; border-color: #16A34A; color: #fff; }
.step.active { background: #fff; border-color: var(--accent); box-shadow: 0 0 0 4px color-mix(in srgb, var(--accent) 14%, transparent); }
.step.active .ico, .spin { border: 3px solid #E9E3FF; border-top-color: var(--accent); border-radius: 50%; animation: spin .9s linear infinite; }
.spin { display: inline-block; width: 14px; height: 14px; vertical-align: -2px; margin-right: 6px; }
.step.failed { background: #FEF2F2; border-color: #FECACA; }
.step.failed .ico { background: #DC2626; border-color: #DC2626; color: #fff; }
@keyframes spin { to { transform: rotate(360deg); } }
/* the score card */
.score-card { display: grid; grid-template-columns: 180px minmax(0, 1fr) 270px; gap: 28px; align-items: center; padding: 24px 28px; margin: 0 0 28px;
  border-radius: 24px; background: #fff; border: 1px solid var(--line); box-shadow: 0 20px 44px -30px rgba(30,27,75,.5); }
.ring { position: relative; width: 170px; height: 170px; }
.ring svg { width: 170px; height: 170px; transform: rotate(-90deg); }
.ring .back { stroke: #EEEAFE; }
.ring .val { animation: ringgrow 1.3s cubic-bezier(.2,.8,.2,1) both; }
@keyframes ringgrow { from { stroke-dasharray: 0 400; } }
.ring .num { position: absolute; inset: 0; display: grid; place-content: center; text-align: center; }
.ring .num b { font-size: 2.7rem; font-weight: 800; color: var(--ink); line-height: 1; letter-spacing: -.03em; }
.ring .num span { display: block; margin-top: 4px; font-size: .68rem; font-weight: 800; letter-spacing: .14em; color: var(--muted); }
.eyebrow { font-size: .74rem; font-weight: 800; letter-spacing: .12em; text-transform: uppercase; color: var(--accent); }
.score-title { font-size: 1.6rem; font-weight: 800; color: var(--ink); letter-spacing: -.01em; line-height: 1.2; margin: 4px 0 10px; }
.verdict { display: inline-block; font-weight: 700; font-size: .92rem; padding: 6px 12px; border-radius: 999px; background: #F5F3FF; color: #5B21B6; }
.verdict-line { color: var(--muted); margin: 10px 0 0; font-size: .93rem; line-height: 1.5; }
.gaps { margin-top: 12px; display: flex; flex-wrap: wrap; gap: 6px; align-items: center; font-size: .85rem; color: var(--muted); font-weight: 600; }
.gap { padding: 4px 10px; border-radius: 999px; background: #FEF2F2; color: #B91C1C; border: 1px solid #FECACA; }
.stats { display: grid; gap: 8px; }
.stat { display: flex; align-items: center; gap: 12px; padding: 10px 14px; border-radius: 14px; border: 1px solid; }
.stat b { font-size: 1.6rem; font-weight: 800; min-width: 30px; text-align: center; }
.stat .lbl { font-weight: 700; font-size: .9rem; }
.stat .sub { font-size: .76rem; opacity: .85; }
.stat.strong { background: #F0FDF4; border-color: #BBF7D0; color: #166534; }
.stat.partial { background: #FFFBEB; border-color: #FDE68A; color: #92400E; }
.stat.missing { background: #FEF2F2; border-color: #FECACA; color: #991B1B; }
/* section titles */
.section { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; margin: 6px 0 12px;
  scroll-margin-top: 76px; }
.section-title { display: flex; align-items: center; gap: 10px; font-size: 1.3rem; font-weight: 800; color: var(--ink); }
.sec-ico { width: 34px; height: 34px; border-radius: 11px; display: grid; place-items: center; color: var(--accent);
  background: #fff; border: 1px solid var(--line); box-shadow: 0 6px 14px -10px rgba(30,27,75,.5); }
.legend { font-size: .82rem; color: var(--muted); }
/* the skill cards */
.skills { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; margin-bottom: 28px; }
.skill { border: 1px solid var(--line); border-radius: 16px; padding: 14px 16px; background: #fff; transition: transform .15s ease, box-shadow .15s ease; }
.skill:hover { transform: translateY(-2px); box-shadow: 0 16px 30px -22px rgba(30,27,75,.55); }
.skill-head { display: flex; justify-content: space-between; align-items: flex-start; gap: 10px; }
.skill-name { font-weight: 800; color: var(--ink); font-size: 1rem; line-height: 1.3; }
.tag { flex-shrink: 0; font-size: .68rem; font-weight: 800; letter-spacing: .06em; text-transform: uppercase; padding: 3px 8px; border-radius: 8px; }
.tag.must { background: #EDE9FE; color: #5B21B6; }
.tag.nice { background: #F1F5F9; color: #475569; }
.meter { display: flex; align-items: center; gap: 10px; margin: 10px 0 8px; }
.meter .back { flex: 1; height: 7px; border-radius: 99px; background: #F1EEFB; overflow: hidden; }
.meter .fill { display: block; height: 100%; border-radius: 99px; width: 0; }
.lvl { font-size: .8rem; font-weight: 800; white-space: nowrap; }
.skill.strong .fill { width: 100%; background: linear-gradient(90deg, #4ADE80, #16A34A); }
.skill.strong .lvl { color: #15803D; }
.skill.partial .fill { width: 50%; background: linear-gradient(90deg, #FCD34D, #F59E0B); }
.skill.partial .lvl { color: #B45309; }
.skill.missing .lvl { color: #B91C1C; }
.proof { font-size: .88rem; color: #374151; line-height: 1.45; background: var(--soft); border-radius: 10px; padding: 8px 10px; }
.proof.none { color: #9CA3AF; background: transparent; padding: 0; font-style: italic; }
/* the tabs */
.stTabs [role="tablist"] { gap: 6px; background: var(--soft); padding: 6px; border-radius: 14px; border: 1px solid var(--line); }
.stTabs [role="tab"] { height: auto; padding: 8px 14px; border-radius: 10px; }
.stTabs [role="tab"][aria-selected="true"] { background: #fff; box-shadow: 0 4px 12px -6px rgba(30,27,75,.4); }
.stTabs [role="tab"] p { font-size: .92rem; font-weight: 700; }
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] { display: none; }
/* the 7-day plan */
.timeline { margin: 8px 0 4px; }
.day { display: grid; grid-template-columns: 64px minmax(0, 1fr); gap: 14px; position: relative; padding-bottom: 12px; }
.day:not(:last-child)::before { content: ""; position: absolute; left: 31px; top: 56px; bottom: 0; width: 2px; background: var(--line); }
.day-badge { width: 64px; height: 56px; border-radius: 14px; display: grid; place-content: center; text-align: center; color: #fff;
  font-weight: 800; font-size: 1.35rem; line-height: 1; background: linear-gradient(135deg, var(--accent), var(--accent-2)); }
.day-badge span { display: block; font-size: .6rem; letter-spacing: .16em; opacity: .85; margin-bottom: 3px; }
.day-body { display: flex; align-items: center; min-height: 56px; border: 1px solid var(--line); border-radius: 14px; padding: 10px 14px;
  background: #fff; color: #1F2937; line-height: 1.5; }
/* the questions */
.qs { display: grid; gap: 10px; margin-top: 8px; }
.q { display: grid; grid-template-columns: 44px minmax(0, 1fr); gap: 14px; padding: 14px 16px; border: 1px solid var(--line); border-radius: 16px; background: #fff; }
.q-num { width: 44px; height: 44px; border-radius: 12px; display: grid; place-items: center; font-weight: 800; color: var(--accent); background: #F5F3FF; }
.q-text { font-weight: 700; color: var(--ink); line-height: 1.45; }
.q-why { margin-top: 6px; color: var(--muted); font-size: .88rem; line-height: 1.45; }
/* the recruiter message */
.msg-head { display: flex; align-items: center; gap: 12px; margin: 10px 0 10px; }
.avatar { width: 42px; height: 42px; border-radius: 50%; display: grid; place-items: center; color: #fff; font-weight: 800;
  background: linear-gradient(135deg, var(--accent), var(--accent-2)); }
.msg-head .who { font-weight: 800; color: var(--ink); }
.msg-head .to { font-size: .85rem; color: var(--muted); }
.st-key-message pre { background: #fff !important; border: 1px solid var(--line); border-radius: 16px !important; padding: 18px 20px !important; }
.st-key-message pre, .st-key-message code { font-family: "Plus Jakarta Sans", "Source Sans", sans-serif !important; }
.st-key-message code { font-size: 1rem !important; line-height: 1.65 !important; color: #1F2937 !important; white-space: pre-wrap !important; }
/* the sources */
.sources { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; margin-top: 8px; }
a.src { display: flex; gap: 12px; align-items: center; padding: 12px 14px; border: 1px solid var(--line); border-radius: 14px; background: #fff;
  text-decoration: none !important; transition: border-color .15s, transform .15s; }
a.src:hover { border-color: var(--accent); transform: translateY(-1px); }
.src-ico { width: 34px; height: 34px; flex-shrink: 0; border-radius: 10px; display: grid; place-items: center; font-weight: 800;
  color: var(--accent); background: #F5F3FF; text-transform: uppercase; }
.src-text { min-width: 0; }
.src-host { font-weight: 700; color: var(--ink); font-size: .92rem; }
.src-path { color: var(--muted); font-size: .8rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.src-go { margin-left: auto; color: var(--muted); }
/* how it works */
.how { display: flex; flex-wrap: wrap; align-items: stretch; gap: 8px; margin: 10px 0 12px; }
.how-node { flex: 1 1 120px; border: 1px solid var(--line); border-radius: 14px; padding: 12px; background: #fff; text-align: center; }
.how-node b { display: block; color: var(--ink); }
.how-node span { font-size: .8rem; color: var(--muted); }
.how-node.io { background: var(--soft); border-style: dashed; }
.how-arrow { align-self: center; color: var(--accent); font-weight: 800; }
.how-loop { padding: 12px 14px; border-radius: 14px; background: #F5F3FF; color: #4C1D95; font-size: .9rem; line-height: 1.5; }
/* the buttons */
.st-key-run button { background: linear-gradient(135deg, var(--accent), var(--accent-2)) !important; color: #fff !important; border: 0 !important;
  padding: .7rem 1rem !important; border-radius: 12px !important; box-shadow: 0 12px 26px -12px var(--accent-2); transition: transform .15s, filter .15s; }
.st-key-run button p { font-weight: 800 !important; font-size: 1rem !important; }
.st-key-run button:hover { filter: brightness(1.08); transform: translateY(-1px); }
.st-key-run button:disabled { background: rgba(255,255,255,.08) !important; color: rgba(237,233,254,.45) !important; box-shadow: none; transform: none; filter: none; }
.st-key-download button { border-radius: 12px; border: 1px solid var(--accent); color: var(--accent); }
.st-key-download button p { font-weight: 700; }
/* the sidebar */
/* the sidebar: fits the window; the brand sits in the top row, the owner at the bottom */
[data-testid="stSidebarUserContent"] { padding-bottom: 14px !important; }
[data-testid="stSidebarUserContent"] > div > [data-testid="stVerticalBlock"] { gap: .7rem; min-height: calc(100vh - 96px); }
[data-testid="stSidebarUserContent"] [data-testid="stElementContainer"]:has(.side-brand) { margin: -64px 0 12px; pointer-events: none; }
[data-testid="stSidebarUserContent"] [data-testid="stElementContainer"]:has(.side-foot) { margin-top: auto; }
section[data-testid="stSidebar"] [data-testid="stForm"] [data-testid="stVerticalBlock"] { gap: .7rem; }
section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p { font-size: .82rem; font-weight: 600; }
section[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] { flex-direction: row; align-items: center; gap: 12px; padding: 8px 10px; }
section[data-testid="stSidebar"] [data-testid="stFileUploaderDropzoneInstructions"] { display: none; }
section[data-testid="stSidebar"] [data-testid="stAlertContainer"] { padding: 8px 12px; }
section[data-testid="stSidebar"] [data-testid="stAlertContainer"] p { font-size: .8rem; line-height: 1.4; }
.side-brand { display: flex; align-items: center; gap: 10px; height: 36px; }
.side-brand .logo { flex-shrink: 0; filter: drop-shadow(0 6px 12px rgba(219,39,119,.35)); }
.side-name { font-weight: 800; font-size: 1.02rem; color: #fff; letter-spacing: -.01em; white-space: nowrap; }
.side-badge { margin-left: 7px; padding: 2px 6px; border-radius: 6px; font-size: .58rem; font-weight: 800; letter-spacing: .12em; vertical-align: 2px;
  background: #EDE9FE; color: #4C1D95; }
.side-label { font-size: .68rem; font-weight: 700; letter-spacing: .16em; text-transform: uppercase; color: rgba(237,233,254,.5); margin: 8px 0 2px; }
.side-nav { display: grid; gap: 2px; }
.side-nav a { display: flex; align-items: center; gap: 11px; padding: 6px 10px; border-radius: 10px; font-size: .9rem; font-weight: 600;
  color: rgba(237,233,254,.85) !important; text-decoration: none !important; transition: background .15s, color .15s; }
.side-nav a:hover { background: rgba(255,255,255,.08); color: #fff !important; }
.side-nav a .ico { color: #C4B5FD; }
.side-nav a em { margin-left: auto; font-style: normal; font-size: .72rem; color: rgba(237,233,254,.42); }
.runs { display: flex; align-items: center; gap: 6px; margin: 0; font-size: .8rem; color: rgba(237,233,254,.8); }
.side-warn { padding: 7px 10px; border-radius: 10px; font-size: .76rem; line-height: 1.4; color: #FDE68A;
  background: rgba(245,158,11,.12); border: 1px solid rgba(245,158,11,.35); }
.runs i { width: 8px; height: 8px; border-radius: 50%; display: inline-block; background: rgba(255,255,255,.18); }
.runs i.on { background: #A78BFA; box-shadow: 0 0 8px #A78BFA; }
.side-foot { display: flex; align-items: center; gap: 10px; padding-top: 12px; border-top: 1px solid rgba(255,255,255,.1); }
.sf-avatar { flex-shrink: 0; width: 36px; height: 36px; border-radius: 50%; display: grid; place-items: center; color: #fff; font-size: .78rem;
  font-weight: 800; background: linear-gradient(135deg, var(--accent), var(--accent-2)); box-shadow: 0 0 0 2px rgba(255,255,255,.12); }
.sf-name { font-weight: 700; font-size: .9rem; color: #fff; line-height: 1.25; }
.sf-sub { display: flex; align-items: center; gap: 5px; font-size: .72rem; color: rgba(237,233,254,.55); }
/* the footer */
.footer { margin-top: 30px; padding-top: 18px; border-top: 1px solid var(--line); display: flex; flex-wrap: wrap; gap: 10px;
  justify-content: space-between; align-items: center; color: var(--muted); font-size: .85rem; }
.pills { display: flex; flex-wrap: wrap; gap: 6px; }
.pills span { padding: 3px 10px; border-radius: 999px; background: var(--soft); border: 1px solid var(--line); font-size: .76rem; font-weight: 600; color: #4C1D95; }
/* small screens (a phone) */
/* a laptop or projector (the sidebar takes 300px): the score card in two columns, a shorter top bar */
@media (max-width: 1320px) { .score-card { grid-template-columns: 170px minmax(0, 1fr); }
  .score-card .stats { grid-column: 1 / -1; grid-template-columns: repeat(3, minmax(0, 1fr)); }
  .tb-chip.model, .tb-crumbs > span { display: none; } }
@media (max-width: 980px) { .score-card { grid-template-columns: 1fr; } .score-card .ring { justify-self: center; }
  .score-card .stats { grid-template-columns: 1fr; } }
@media (max-width: 820px) { .steps { grid-template-columns: repeat(2, minmax(0, 1fr)); } .skills, .sources { grid-template-columns: 1fr; }
  .hero { padding: 22px 20px; } .hero-sub { font-size: .95rem; } .flow-arrow { display: none; }
  .topbar { padding-right: 56px; } .tb-chip.model, .tb-crumbs > span { display: none; } }
"""
st.markdown(f"<style>:root {{ --accent: {ACCENT}; --accent-2: {ACCENT_2}; }}\n{CSS}</style>", unsafe_allow_html=True)

STEPS = [("reader", "Read the resume", "pypdf + Groq"), ("researcher", "Research the company", "Tavily + Groq"),
         ("matcher", "Match the skills", "ChromaDB + Groq"), ("planner", "Plan the week", "Groq")]
LEVELS = {"strong": ("✓ Strong", "proven in a project, internship or job"),
          "partial": ("◐ Partial", "listed, or coursework"),
          "missing": ("✕ Missing", "not on the resume yet")}


def one_line(markup):
    # HTML on one line, with no indent, so Streamlit's Markdown leaves it alone
    return " ".join(line.strip() for line in markup.splitlines() if line.strip())


def show(markup, where=st):
    where.markdown(one_line(markup), unsafe_allow_html=True)


def esc(text):
    return html.escape(str(text))


def hero():
    flow = '<span class="flow-arrow">→</span>'.join(
        f'<span class="flow-step"><b>{i}</b>{name}</span>' for i, (_, name, _) in enumerate(STEPS, 1))
    return f"""
    <div class="hero">
      <div class="hero-top"><span class="badge"><span class="pulse"></span>AI agent · LangGraph</span>
        <span class="hero-by">Intellea × IET CLN · GenAI Workshop</span></div>
      <div class="hero-title">{esc(OWNER)} <span class="grad">Career Prep Agent</span></div>
      <div class="hero-sub">Upload a resume, name a company and a role. The agent researches the company on
        today's web, checks the resume line by line, and plans the week.</div>
      <div class="flow">{flow}</div>
    </div>"""


# Line icons (the Lucide set), drawn in the current text colour
ICONS = {
    "home": '<path d="M3 9.5 12 3l9 6.5V20a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z"/>',
    "overview": '<path d="m12 14 4-4"/><path d="M3.34 19a10 10 0 1 1 17.32 0"/>',
    "skills": '<path d="m3 17 2 2 4-4"/><path d="m3 7 2 2 4-4"/><path d="M13 6h8"/><path d="M13 12h8"/><path d="M13 18h8"/>',
    "prep": '<rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4"/><path d="M8 2v4"/><path d="M3 10h18"/><path d="m9 16 2 2 4-4"/>',
    "zap": '<path d="M13 2 3 14h9l-1 8 10-12h-9l1-8z"/>',
    "lock": '<rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
}


def icon(name, size=18):
    return (f'<svg class="ico" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICONS[name]}</svg>')


def logo(size, gradient_id):
    # The mark: a rising arrow (your career) and a spark (the AI), on the two colours
    return (f'<svg class="logo" width="{size}" height="{size}" viewBox="0 0 40 40" aria-hidden="true">'
            f'<defs><linearGradient id="{gradient_id}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{ACCENT}"/>'
            f'<stop offset="1" stop-color="{ACCENT_2}"/></linearGradient></defs>'
            f'<rect width="40" height="40" rx="11" fill="url(#{gradient_id})"/>'
            '<path d="M9.5 28.5 17 21l4.5 4.5L30.5 16.5" fill="none" stroke="#fff" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>'
            '<path d="M24 16.5h6.5V23" fill="none" stroke="#fff" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>'
            '<path d="M12.5 7.5l1.2 2.8 2.8 1.2-2.8 1.2-1.2 2.8-1.2-2.8-2.8-1.2 2.8-1.2z" fill="#fff"/></svg>')


def topbar(place, status, label):
    # status: "ready", "busy" or "locked"; place: what the page shows now
    model = os.getenv("GROQ_MODEL", "").split("/")[-1]
    return f"""
    <div class="topbar">
      <div class="tb-crumbs"><span>{icon("home", 17)}Career Prep Agent</span><span class="sep">/</span><b>{esc(place)}</b></div>
      <div class="tb-right"><span class="tb-chip {status}"><i></i>{esc(label)}</span>
        {f'<span class="tb-chip model">{icon("zap", 14)}Groq · {esc(model)}</span>' if model else ''}</div>
    </div>"""


def section(anchor, icon_name, title, legend):
    return (f'<div class="section" id="{anchor}"><div class="section-title"><span class="sec-ico">{icon(icon_name)}</span>{title}</div>'
            f'<div class="legend">{legend}</div></div>')


def tracker(done, active, notes, failed=None, finished=None):
    cards = []
    for i, (key, name, tools) in enumerate(STEPS, 1):
        if key == failed:
            cls, ico, note = "failed", "!", "Stopped here"
        elif key in done:
            cls, ico, note = "done", "✓", notes.get(key, "Done")
        elif key == active:
            cls, ico, note = "active", "", notes.get(key, "Working ...")
        else:
            cls, ico, note = "", str(i), "Waiting"
        cards.append(f'<div class="step {cls}"><div class="ico">{ico}</div><div class="nm">{name}</div>'
                     f'<div class="nt">{esc(note)}</div><div class="tl">{tools}</div></div>')
    if finished:
        head = f"✅ {esc(finished)}"
    elif failed:
        head = "⚠️ Your agent stopped. The reason is below."
    else:
        head = '<span class="spin"></span>Your agent is working ...'
    return f"""
    <div class="tracker">
      <div class="tracker-head"><span>{head}</span><span class="count">{len(done)} of {len(STEPS)} steps</span></div>
      <div class="bar"><span style="width:{100 * len(done) / len(STEPS):.0f}%"></span></div>
      <div class="steps">{"".join(cards)}</div>
    </div>"""


def verdict(score):
    if score >= 70:
        return "🚀 Strong match", "You already prove most of what they ask for. The plan below polishes the rest."
    if score >= 45:
        return "💪 Good foundation", "You have real proof for the basics. The 7-day plan targets the gaps."
    return "🌱 Room to grow", "Every gap here is something you can learn. The 7-day plan starts with the biggest ones."


def score_card(r, counts, gaps):
    raw_score = r.get("score", 0)
    try:
        score = max(0, min(100, int(raw_score)))
    except (TypeError, ValueError):
        score = 0
    circle = 2 * 3.1416 * 70
    title, line = verdict(score)
    gap_chips = "".join(f'<span class="gap">{esc(g)}</span>' for g in gaps[:3])
    stats = "".join(
        f'<div class="stat {lvl}"><b>{counts[lvl]}</b><div><div class="lbl">{LEVELS[lvl][0][2:]}</div>'
        f'<div class="sub">{LEVELS[lvl][1]}</div></div></div>' for lvl in ("strong", "partial", "missing"))
    return f"""
    <div class="score-card">
      <div class="ring">
        <svg viewBox="0 0 170 170"><defs><linearGradient id="ringGrad" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="{ACCENT}"/><stop offset="100%" stop-color="{ACCENT_2}"/></linearGradient></defs>
          <circle class="back" cx="85" cy="85" r="70" fill="none" stroke-width="16"/>
          <circle class="val" cx="85" cy="85" r="70" fill="none" stroke="url(#ringGrad)" stroke-width="16"
            stroke-linecap="round" stroke-dasharray="{circle * score / 100:.1f} {circle:.1f}"/></svg>
        <div class="num"><b>{score}%</b><span>MATCH</span></div>
      </div>
      <div>
        <div class="eyebrow">Match score · {esc(r.get("name", "Sample Candidate"))}</div>
        <div class="score-title">{esc(r.get("company", "Freshworks"))} · {esc(r.get("role", "Software Engineer"))}</div>
        <span class="verdict">{title}</span>
        <div class="verdict-line">{line}</div>
        {f'<div class="gaps">Biggest gaps: {gap_chips}</div>' if gaps else ''}
      </div>
      <div class="stats">{stats}</div>
    </div>"""


def skill_cards(matches):
    cards = []
    for m in matches:
        if not isinstance(m, dict):
            continue
        level = m.get("level", "missing")
        if level not in LEVELS:
            level = "missing"
        importance = m.get("importance", "nice")
        if importance not in ("must", "nice"):
            importance = "nice"
        proof_text = m.get("proof", "")
        proof = (f'<div class="proof">“{esc(proof_text)}”</div>' if proof_text
                 else '<div class="proof none">No proof on the resume yet</div>')
        cards.append(f"""
        <div class="skill {level}">
          <div class="skill-head"><span class="skill-name">{esc(m.get("skill", "Skill"))}</span>
            <span class="tag {importance}">{'Must-have' if importance == 'must' else 'Nice-to-have'}</span></div>
          <div class="meter"><span class="back"><span class="fill"></span></span><span class="lvl">{LEVELS[level][0]}</span></div>
          {proof}
        </div>""")
    return f'<div class="skills">{"".join(cards)}</div>'


def plan_timeline(plan):
    days = []
    for i, line in enumerate(plan or [], 1):
        line_str = str(line)
        found = re.match(r"\s*\**\s*day\s*(\d+)\s*\**\s*[:.\-–—]\s*(.*)", line_str, re.IGNORECASE | re.DOTALL)
        number, text = (found.group(1), found.group(2)) if found else (str(i), line_str)
        days.append(f'<div class="day"><div class="day-badge"><span>DAY</span>{esc(number)}</div>'
                    f'<div class="day-body">{esc(text)}</div></div>')
    return f'<div class="timeline">{"".join(days)}</div>'


def question_cards(questions):
    items = []
    for i, q in enumerate(questions or [], 1):
        if isinstance(q, dict):
            q_text = q.get("q", "")
            q_why = q.get("why", "")
        else:
            q_text = str(q)
            q_why = ""
        items.append(f'<div class="q"><div class="q-num">Q{i}</div><div><div class="q-text">{esc(q_text)}</div>'
                     f'<div class="q-why">💡 Why they\'d ask: {esc(q_why)}</div></div></div>')
    return f'<div class="qs">{"".join(items)}</div>'


def source_cards(sources):
    cards = []
    for url in sources or []:
        if not str(url).startswith(("http://", "https://")):
            continue
        part = urlparse(url)
        host = part.netloc.removeprefix("www.")
        cards.append(f'<a class="src" href="{esc(url)}" target="_blank" rel="noopener"><span class="src-ico">{esc(host[:1])}</span>'
                     f'<span class="src-text"><div class="src-host">{esc(host)}</div>'
                     f'<div class="src-path">{esc(part.path or "/")}</div></span><span class="src-go">↗</span></a>')
    return f'<div class="sources">{"".join(cards)}</div>'


HOW_I_WORK = """
<div class="how">
  <div class="how-node io"><b>📄 Resume</b><span>+ company + role</span></div><span class="how-arrow">→</span>
  <div class="how-node"><b>1 · Reader</b><span>pypdf + Groq</span></div><span class="how-arrow">→</span>
  <div class="how-node"><b>2 · Researcher</b><span>Tavily + Groq</span></div><span class="how-arrow">→</span>
  <div class="how-node"><b>3 · Matcher</b><span>ChromaDB + Groq</span></div><span class="how-arrow">→</span>
  <div class="how-node"><b>4 · Planner</b><span>Groq</span></div><span class="how-arrow">→</span>
  <div class="how-node io"><b>📊 Report</b><span>score, plan, questions</span></div>
</div>
<div class="how-loop">🔁 <b>The agent decides by itself:</b> if the Researcher finds fewer than 5 skills, it searches
  wider before moving on. Four steps, connected with LangGraph.</div>
"""

# ---------------------------------------------------------------- the agent
# graph.py joins the four modules. Run is locked only if a module is missing, or has a  ...  in its code.
MODULES = {"reader": ["read_resume"], "researcher": ["research_company"],
           "matcher": ["match_skills", "match_score"], "planner": ["make_plan"]}


def fresh_module(name, force=False):
    # Students type while the app is open, so a module is read again whenever its file changes.
    # Returns the module, and True if it was (re)loaded on this run.
    stamp = (HERE / f"{name}.py").stat().st_mtime_ns
    module = sys.modules.get(name)
    if module is None:
        module = importlib.import_module(name)  # a typing mistake stops here, with a SyntaxError
    elif force or getattr(module, "_typed_at", None) != stamp:
        module = importlib.reload(module)
    else:
        return module, False
    module._typed_at = stamp
    return module, True


def todos_left(path):
    # True while the file still holds a  ...  where a TODO's code goes. A typing mistake raises
    # SyntaxError here, with the file and the line, and the note below says so.
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    return any(isinstance(node, ast.Constant) and node.value is Ellipsis for node in ast.walk(tree))


build_agent = None
try:
    left, changed = [], False
    for name, functions in MODULES.items():
        if not (HERE / f"{name}.py").exists() or todos_left(HERE / f"{name}.py"):
            left.append(f"{name}.py")
            continue
        module, loaded = fresh_module(name)
        changed = changed or loaded
        if not all(callable(getattr(module, f, None)) for f in functions):
            left.append(f"{name}.py")
    if left:
        AGENT_PROBLEM = f"🔒 TODOs left in: {', '.join(left)}. Then Run unlocks."
    elif not (HERE / "graph.py").exists():
        AGENT_PROBLEM = "🔒 graph.py is missing. Get it back from the student kit zip, or ask a mentor."
    else:
        graph, _ = fresh_module("graph", force=changed)  # graph.py holds the modules' functions: refresh it too
        build_agent = graph.build_agent
        AGENT_PROBLEM = None
except SyntaxError as error:
    AGENT_PROBLEM = (f"🔒 {Path(error.filename or 'a file').name} has a typing mistake on line {error.lineno}. "
                     "Run: python check.py all")
except ModuleNotFoundError as error:
    AGENT_PROBLEM = f"🔒 Your code imports '{error.name}', which isn't installed. Run: python check.py all"
except Exception as error:
    build_agent = None
    if "application control" in str(error).lower():
        AGENT_PROBLEM = "🔒 Windows (Smart App Control) is blocking a library this app needs. Run it in GitHub Codespaces instead: see \"If Windows blocks a library\" in WORKSHOP.md."
    else:
        AGENT_PROBLEM = f"⚠️ Your agent didn't load ({type(error).__name__}: {error}). Run: python check.py all"


def friendly(error):
    text = f"{type(error).__name__}: {error}"
    low = text.lower()
    if "application control" in low:
        return "🔒 Windows (Smart App Control) is blocking a library this app needs. Run it in GitHub Codespaces instead: see \"If Windows blocks a library\" in WORKSHOP.md."
    if "401" in low or "invalid api key" in low or "invalid_api_key" in low or "unauthorized" in low:
        return "A key is wrong. Check GROQ_API_KEY and TAVILY_API_KEY in .env (or in Secrets on Streamlit Cloud)."
    if ("429" in low or "rate limit" in low or "rate_limit" in low) and ("per day" in low or "rpd" in low):
        return ("Today's free AI requests for this model are used up (about 100 a day). "
                "Set GROQ_MODEL=openai/gpt-oss-20b in .env, then restart the app.")
    if "429" in low or "rate limit" in low or "rate_limit" in low:
        return "The free AI limit was hit. Wait a minute and try again."
    if isinstance(error, KeyError) and any(k in low for k in ("groq", "tavily")):
        return "A setting is missing. Add GROQ_API_KEY, GROQ_MODEL and TAVILY_API_KEY (in .env, or in Secrets on Streamlit Cloud)."
    return f"Something went wrong in the agent ({text[:300]}). On your laptop, run: python check.py all"


@st.cache_data(show_spinner=False)
def pdf_problem(data):
    # Checked as soon as a file is uploaded, so a bad PDF never uses a run or an AI request
    from pypdf import PdfReader
    try:
        text = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(data)).pages)
    except Exception:
        return ("This file can't be opened as a PDF: it may be damaged or locked with a password. "
                "Save your resume as a PDF again and upload that.")
    if not any(len(line.strip()) > 3 for line in text.splitlines()):  # the same rule as the Reader
        return ("This PDF has no text in it: it's probably a scanned photo of a resume. Save your resume "
                "as a PDF from Word or Google Docs (not a scan or a photo) and upload that.")
    return None


def run_agent(upload, company, role):
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as f:
        f.write(upload.getvalue())
        pdf_path = f.name
    state = {"pdf_path": pdf_path, "company": company, "role": role}
    order = [key for key, _, _ in STEPS]
    done, notes, searches, active = set(), {}, 0, "reader"
    box = st.empty()  # the live step tracker: redrawn after every step
    show(tracker(done, active, notes), box)
    start = time.time()
    try:
        for update in build_agent().stream(state, stream_mode="updates"):
            for node, change in update.items():
                state.update(change or {})
                if node == "reader":
                    notes[node] = f"{len(state['resume']['skills'])} skills found"
                elif node == "researcher":
                    searches += 1
                    found = len(state["research"]["skills"])
                    if searches == 1:
                        notes[node] = f"{found} skills from {len(state['research']['sources'])} web pages"
                    else:
                        notes[node] = f"Searched wider: {found} skills"
                    if searches == 1 and found < 5:  # the agent will search again
                        notes[node] = f"Only {found} skills: searching wider"
                        active = node
                        show(tracker(done, active, notes), box)
                        continue
                elif node == "matcher":
                    notes[node] = f"Score: {state['score']}%"
                elif node == "planner":
                    notes[node] = "Plan, questions and message"
                if node in order:
                    done |= set(order[: order.index(node) + 1])
                    active = next((k for k in order if k not in done), None)
                show(tracker(done, active, notes), box)
        seconds = round(time.time() - start)
        show(tracker(done, None, notes, finished=f"Done! Your report is below. ({seconds} seconds)"), box)
    except Exception as error:
        show(tracker(done, None, notes, failed=active), box)
        st.error(friendly(error))
        return None
    finally:
        os.remove(pdf_path)  # your resume is never stored
    plan = state.get("report", {})
    return {
        "name": state["resume"]["name"], "company": company, "role": role,
        "score": state["score"], "matches": state["matches"],
        "plan": plan.get("plan", []), "questions": plan.get("questions", []),
        "message": plan.get("message", ""), "sources": state["research"].get("sources", []),
        "wider": searches > 1,
    }


# ---------------------------------------------------------------- the report
def as_markdown(r):
    r = r if isinstance(r, dict) else {}
    company = r.get("company", "Freshworks")
    role = r.get("role", "Software Engineer")
    name = r.get("name", "Sample Candidate")
    score = r.get("score", 0)
    out = [f"# Career prep report: {company} · {role}", "",
           f"**{name}** · Match score: **{score}%**", "", "## Skills", ""]
    for m in (r.get("matches") or []):
        if not isinstance(m, dict):
            continue
        proof_val = m.get("proof", "")
        proof = f' — "{proof_val}"' if proof_val else ""
        out.append(f"- **{m.get('skill', 'Skill')}** ({m.get('importance', 'nice')}): {m.get('level', 'missing')}{proof}")
    out += ["", "## 7-day plan", ""] + [f"- {d}" for d in (r.get("plan") or [])]
    out += ["", "## Likely interview questions", ""]
    for i, q in enumerate((r.get("questions") or []), 1):
        if isinstance(q, dict):
            out.append(f"{i}. {q.get('q', '')} — *{q.get('why', '')}*")
        else:
            out.append(f"{i}. {q}")
    out += ["", "## Message to the recruiter", "", r.get("message", ""), ""]
    if r.get("sources"):
        out += ["## Sources", ""] + [f"- {s}" for s in r["sources"]]
    out += ["", f"Made with {OWNER} Career Prep Agent."]
    return "\n".join(out)


def render_report(r, sample=False):
    r = r if isinstance(r, dict) else {}
    name = r.get("name", "Sample Candidate")
    company = r.get("company", "Freshworks")
    role = r.get("role", "Software Engineer")
    message = r.get("message", "")
    sources = r.get("sources") or []
    wider = bool(r.get("wider", False))

    raw_matches = [m for m in (r.get("matches") or []) if isinstance(m, dict)]
    matches = sorted(raw_matches, key=lambda m: m.get("importance") != "must")  # must-haves first
    counts = {lvl: sum(m.get("level") == lvl for m in matches) for lvl in ("strong", "partial", "missing")}
    gaps = ([m.get("skill", "") for m in matches if m.get("level") == "missing" and m.get("importance") == "must"]
            or [m.get("skill", "") for m in matches if m.get("level") != "strong"])

    if sample:
        show('<div class="sample">👀 <span>This is a <b>sample report</b> for a made-up student. Upload your resume on the '
             'left to run your own agent (on a phone, tap <b>»</b> at the top left).</span></div>')

    show(section("overview", "overview", "Overview", f"How well the resume proves what {esc(company)} asks for"))
    show(score_card(r, counts, gaps))
    if wider:
        st.caption(f"Not much public information on {company}, so these are general requirements for the role.")

    show(section("skills", "skills", "Skill by skill",
                 "Strong: used in a project, internship or job · Partial: listed, or coursework · Missing: not there"))
    show(skill_cards(matches))

    show(section("prep-kit", "prep", "Prep kit", "A 7-day plan, 5 interview questions and a message, made from the gaps above"))
    plan_tab, questions_tab, message_tab, sources_tab, how_tab = st.tabs(
        ["📅 7-Day Plan", "❓ 5 Questions", "✉️ Recruiter Message", "🔗 Sources", "🧭 How I work"])
    with plan_tab:
        show(plan_timeline(r.get("plan") or []))
    with questions_tab:
        show(question_cards(r.get("questions") or []))
    with message_tab:
        initials = "".join(word[0] for word in str(name).replace("(sample)", "").split()[:2]).upper() or "Me"
        show(f'<div class="msg-head"><div class="avatar">{esc(initials)}</div><div><div class="who">{esc(name)}</div>'
             f'<div class="to">To a recruiter at {esc(company)} · {len(str(message).split())} words</div></div></div>')
        with st.container(key="message"):
            st.code(message, language=None, wrap_lines=True)
        st.caption("Copy it with the button at the top right of the box.")
    with sources_tab:
        if sources:
            show(source_cards(sources))
        else:
            st.caption("The web pages your agent read appear here when you run your own report.")
    with how_tab:
        show(HOW_I_WORK)

    st.write("")
    with st.container(key="download"):
        st.download_button("⬇ Download report", as_markdown(r), file_name=f"career-prep-{company}.md",
                           mime="text/markdown", disabled=sample)


# ---------------------------------------------------------------- the page
with st.sidebar:
    show(f'<div class="side-brand">{logo(36, "logo-side")}<div class="side-name">Career Prep<span class="side-badge">AGENT</span>'
         '</div></div>')
    upload = st.file_uploader("Resume (PDF)", type=["pdf"])
    problem = pdf_problem(upload.getvalue()) if upload else None
    if problem:
        st.error(problem)

    def start_run():  # runs before the page redraws, so the counter below is up to date
        if not (st.session_state.company.strip() and st.session_state.role.strip()):
            st.session_state.missing = True  # nothing runs, so no run is used
            return
        st.session_state.runs = st.session_state.get("runs", 0) + 1
        st.session_state.go = True

    runs_left = MAX_RUNS - st.session_state.get("runs", 0)
    ready = bool(build_agent and upload and not problem and runs_left > 0)
    # A form: the Run button takes whatever is typed, with no need to press Enter first
    with st.form("inputs", border=False, enter_to_submit=False):
        company = st.text_input("Company", key="company", placeholder="e.g. Freshworks")
        role = st.text_input("Role", key="role", placeholder="e.g. Software Engineer")
        st.form_submit_button("Run my agent", key="run", type="primary", disabled=not ready, width="stretch",
                              on_click=start_run)
    if st.session_state.pop("missing", False):
        st.warning("Type a company and a role, then press Run.")
    dots = "".join(f'<i class="{"on" if n < runs_left else ""}"></i>' for n in range(MAX_RUNS))
    show(f'<div class="runs">{dots}<span>Runs left this visit: {runs_left} of {MAX_RUNS}</span></div>')
    if AGENT_PROBLEM:
        show(f'<div class="side-warn">{esc(AGENT_PROBLEM)}</div>')
    show('<div class="side-label">On this page</div>'
         f'<nav class="side-nav"><a href="#overview" target="_self">{icon("overview")}Overview<em>score</em></a>'
         f'<a href="#skills" target="_self">{icon("skills")}Skill by skill<em>proof</em></a>'
         f'<a href="#prep-kit" target="_self">{icon("prep")}Prep kit<em>plan · questions</em></a></nav>')
    who = MY_NAME if MY_NAME != "My" else "You"
    initials = "".join(word[0] for word in who.split()[:2]).upper()
    show(f'<div class="side-foot"><span class="sf-avatar">{esc(initials)}</span><div><div class="sf-name">{esc(who)}</div>'
         f'<div class="sf-sub">{icon("lock", 12)}Resume never stored</div></div></div>')


def page_state(running=False):
    # What the top bar says: where you are, and whether the agent can run
    if running:
        return f"{company.strip()} · {role.strip()}", "busy", "Agent running"
    report = st.session_state.get("report")
    place = f"{report['company']} · {report['role']}" if report else "Sample report"
    return (place, "ready", "Agent ready") if build_agent else (place, "locked", "Agent locked")


running = bool(st.session_state.pop("go", False) and upload and not problem)
bar = st.empty()  # the top bar: drawn now, redrawn when a run ends
show(topbar(*page_state(running)), bar)
show(hero())

if running:
    report = run_agent(upload, company.strip(), role.strip())
    if report:
        st.session_state.report = report
    show(topbar(*page_state()), bar)

if st.session_state.get("report"):
    render_report(st.session_state.report)
else:
    render_report(json.loads((HERE / "sample" / "demo_report.json").read_text(encoding="utf-8")), sample=True)

show(f'<div class="footer"><span>Built by <b>{esc(MY_NAME if MY_NAME != "My" else "me")}</b> · Intellea × IET CLN '
     'GenAI Workshop</span><span class="pills"><span>LangGraph</span><span>Groq</span><span>Tavily</span>'
     '<span>ChromaDB</span><span>Streamlit</span></span></div>')
