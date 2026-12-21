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

DEFAULT_MATCHES = [
    {"skill": "Python", "importance": "must", "level": "strong", "proof": "Built backend scripts and automation tools."},
    {"skill": "SQL & Databases", "importance": "must", "level": "partial", "proof": "Coursework queries and joins."},
    {"skill": "REST APIs", "importance": "must", "level": "strong", "proof": "Designed and tested CRUD endpoints."},
    {"skill": "Power BI / Data Visualization", "importance": "must", "level": "missing", "proof": ""},
    {"skill": "Statistics & Analysis", "importance": "nice", "level": "partial", "proof": "Academic lab analysis."},
    {"skill": "Docker & Cloud", "importance": "nice", "level": "partial", "proof": "Local container builds."},
]


def one_line(markup):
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


ICONS = {
    "home": '<path d="M3 9.5 12 3l9 6.5V20a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z"/>',
    "overview": '<path d="m12 14 4-4"/><path d="M3.34 19a10 10 0 1 1 17.32 0"/>',
    "skills": '<path d="m3 17 2 2 4-4"/><path d="m3 7 2 2 4-4"/><path d="M13 6h8"/><path d="M13 12h8"/><path d="M13 18h8"/>',
    "prep": '<rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4"/><path d="M8 2v4"/><path
