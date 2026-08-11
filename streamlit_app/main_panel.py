import sys, pathlib
_APP_DIR = str(pathlib.Path(__file__).parent.resolve())
if _APP_DIR not in sys.path:
    sys.path.insert(0, _APP_DIR)
import streamlit as st
import pandas as pd
import os, datetime, math, re
from types import SimpleNamespace as _NS
from dis_shared_components import (
    render_dashboard, render_pending, render_sap_dispatched,
    render_completed, render_returned, render_cancelled, render_reports,
)
import sap
try:
    import pytz as _pytz
    _IST = _pytz.timezone("Asia/Kolkata")
    def _now_ist():   return datetime.datetime.now(_IST)
    def _today_ist(): return _now_ist().date()
except ImportError:
    def _now_ist():   return datetime.datetime.now()
    def _today_ist(): return datetime.date.today()
st.set_page_config(page_title="Emami DIS", page_icon="📦", layout="wide",
                   initial_sidebar_state="collapsed")

def _load_logo():
    import base64 as _b64, pathlib as _pl
    _d = _pl.Path(__file__).parent / "images"
    if not _d.exists():
        return None, None
    for _name in ("logo", "emami_logo", "emami", "brand_logo"):
        for _ext in ("png", "jpg", "jpeg", "svg", "webp"):
            _p = _d / f"{_name}.{_ext}"
            if _p.exists():
                _mime = "image/svg+xml" if _ext == "svg" else f"image/{'jpeg' if _ext == 'jpg' else _ext}"
                return _b64.b64encode(_p.read_bytes()).decode(), _mime
    return None, None

_LOGO_B64, _LOGO_MIME = _load_logo()
EMAMI_LOGO_B64 = _LOGO_B64 or ""

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

:root {
  --navy:#1E3A7B; --navy-dk:#16306A; --navy-lt:#EEF3FF; --navy-bd:#C7D7FD;
  --green:#16A34A; --green-lt:#F0FDF4; --green-bd:#BBF7D0;
  --red:#DC2626; --red-lt:#FEF2F2;
  --amber:#D97706; --amber-lt:#FFFBEB;
  --teal:#1a7a7a; --purple:#7C3AED; --purple-lt:#F5F3FF;
  --g50:#F8FAFC; --g100:#F1F5F9; --g200:#E2E8F0; --g300:#CBD5E1;
  --g400:#94A3B8; --g500:#64748B; --g700:#374151; --g900:#0F172A;
  --bg:#EEF1F6; --surface:#FFFFFF;
  --r-sm:6px; --r-md:8px; --r-lg:12px;
  --sh-sm:0 1px 3px rgba(0,0,0,.06),0 1px 2px rgba(0,0,0,.04);
  --sh-lg:0 10px 30px rgba(0,0,0,.15);
}

/* ═══ FORCE LIGHT COLOR SCHEME EVERYWHERE ══════════════════════════════
   Override any browser/OS dark mode and Streamlit's own dark theme.
   This must come before all other rules.
   ════════════════════════════════════════════════════════════════════════ */
:root { color-scheme: light only !important; }
html  { color-scheme: light only !important; background: var(--bg) !important; }
body  { color-scheme: light only !important; background: var(--bg) !important; }

/* Catch-all for ANY dark background injected by Streamlit theme tokens     */
/* (Streamlit injects --background-color via its theme config at runtime)   */
[style*="background-color: rgb(14"],
[style*="background-color:rgb(14"],
[style*="background-color: rgb(0"],
[style*="background-color:rgb(0"],
[style*="background: rgb(14"],
[style*="background:rgb(14"] {
  background: transparent !important;
  color: #111827 !important;
}

/* ═══ GHOST BOX NUCLEAR FIX ═══════════════════════════════════════════════
   Root cause: Streamlit injects empty wrapper divs with white bg around
   every widget. We target ALL of them aggressively.
   ════════════════════════════════════════════════════════════════════════ */

/* 1. Force ALL Streamlit wrapper containers fully transparent */
.stApp, section.main, .block-container,
[data-testid="stVerticalBlock"],
[data-testid="stVerticalBlockBorderWrapper"],
[data-testid="element-container"],
[data-testid="stHorizontalBlock"],
[data-testid="column"] {
  background: transparent !important;
  border: none !important;
  box-shadow: none !important;
}

/* 2. Make ALL divs inside stSelectbox/stTextInput/stDateInput transparent
   EXCEPT the actual baseweb control pill */
[data-testid="stSelectbox"] { background: transparent !important; }
[data-testid="stSelectbox"] > div,
[data-testid="stSelectbox"] > div > div {
  background: transparent !important;
  border: none !important;
  box-shadow: none !important;
  padding: 0 !important;
}
[data-testid="stTextInput"] { background: transparent !important; }
[data-testid="stTextInput"] > div,
[data-testid="stTextInput"] > div > div {
  background: transparent !important;
  border: none !important;
  box-shadow: none !important;
}
[data-testid="stDateInput"] { background: transparent !important; }
[data-testid="stDateInput"] > div,
[data-testid="stDateInput"] > div > div {
  background: transparent !important;
  border: none !important;
  box-shadow: none !important;
}
[data-testid="stNumberInput"] { background: transparent !important; }
[data-testid="stNumberInput"] > div,
[data-testid="stNumberInput"] > div > div {
  background: transparent !important;
  border: none !important;
  box-shadow: none !important;
}

/* 3. Hide widget label when empty or collapsed (kills the ghost text) */
[data-testid="stWidgetLabel"] {
  min-height: 0 !important;
  margin: 0 !important;
  padding: 0 !important;
}
[data-testid="stWidgetLabel"]:empty,
[data-testid="stWidgetLabel"] > div:empty,
[data-testid="stWidgetLabel"]:has(label:empty),
[data-testid="stWidgetLabel"] > p:empty {
  display: none !important;
  height: 0 !important;
}
/* Kill collapsed labels — Streamlit uses visibility:hidden but they still
   take space and show as ghost text boxes */
[data-testid="stWidgetLabel"][style*="visibility: hidden"],
[data-testid="stWidgetLabel"][style*="visibility:hidden"] {
  display: none !important;
  height: 0 !important;
  overflow: hidden !important;
}

/* 4. Kill ALL anonymous empty sibling divs after widget containers */
[data-testid="stSelectbox"] ~ div:empty,
[data-testid="stTextInput"] ~ div:empty,
[data-testid="stDateInput"] ~ div:empty,
[data-testid="stNumberInput"] ~ div:empty {
  display: none !important;
  height: 0 !important;
}

/* 5. base-input wrapper must be transparent */
[data-baseweb="form-control-container"],
[data-baseweb="base-input"],
[data-baseweb="input-container"] {
  background: transparent !important;
  border: none !important;
  box-shadow: none !important;
}

/* ═══ BASE APP STYLES ══════════════════════════════════════════════════════ */
*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
html, body, .stApp {
  background: var(--bg) !important;
  color: var(--g900) !important;
  font-family: 'Inter', -apple-system, sans-serif !important;
  -webkit-font-smoothing: antialiased !important;
  color-scheme: light !important;
}

/* HIDE CHROME */
#MainMenu,footer,header,.stDeployButton,.stDecoration,
[data-testid="stToolbar"],[data-testid="stStatusWidget"],
iframe[title="st_connection_status.streamlit_app"],
div[data-testid="InputInstructions"],div[role="status"],
[aria-live="polite"]:not([data-testid]):not([class*="st"]) { display:none!important }
section[data-testid="stSidebar"] { display:none!important }

/* LAYOUT */
.block-container { padding:0 1.5rem 2rem!important; max-width:100%!important }
[data-testid="stVerticalBlock"]>div { gap:2px!important }
[data-testid="column"] { padding:0 4px!important }
[data-testid="stForm"] { border:none!important; padding:0!important; background:transparent!important }
hr { border:none!important; border-top:1px solid var(--g200)!important; margin:10px 0!important }

/* ═══ SELECT CONTROL — enterprise filter chip style ═══════════════════ */
[data-baseweb="select"] > div {
  background: #ffffff !important;
  border: 1.5px solid var(--g200) !important;
  border-radius: var(--r-sm) !important;
  min-height: 34px !important;
  box-shadow: none !important;
  transition: border-color .15s ease, box-shadow .15s ease !important;
}
[data-baseweb="select"] > div:hover {
  border-color: var(--navy) !important;
  box-shadow: 0 0 0 3px rgba(30,58,123,.06) !important;
}
[data-baseweb="select"] > div:focus-within {
  border-color: var(--navy) !important;
  box-shadow: 0 0 0 3px rgba(30,58,123,.10) !important;
}
[data-baseweb="select"] > div > div,
[data-baseweb="select"] > div > div > div,
[data-baseweb="select"] > div > div > div > div {
  background: transparent !important;
  border: none !important;
}
[data-baseweb="select"] span {
  color: #111827 !important; font-size:12px!important;
  font-weight:500!important; letter-spacing:.01em!important;
}
[data-baseweb="select"] svg { color: #94A3B8 !important }


/* ═══ DROPDOWN POPOVER — FORCE LIGHT (kills dark portal bg) ════════════
   Streamlit renders dropdowns into a body-level portal div. We must target
   every wrapper layer: body > div[data-baseweb], the popover itself, and
   the menu items. color-scheme:light forces browser-native controls light.
   ════════════════════════════════════════════════════════════════════════ */

/* Portal wrapper that baseweb injects at body level */
body > div:not(#root):not([data-testid]):not([id]) {
  background: transparent !important;
  color-scheme: light !important;
}

/* The popover container */
[data-baseweb="popover"],
[data-baseweb="popover"] > div,
[data-baseweb="popover"] > div > div {
  background: #ffffff !important;
  color: #111827 !important;
  color-scheme: light !important;
  border: 1.5px solid #E2E8F0 !important;
  border-radius: 8px !important;
  box-shadow: 0 8px 30px rgba(0,0,0,.15), 0 2px 8px rgba(0,0,0,.06) !important;
  overflow: visible !important;
}

/* Menu list container */
[data-baseweb="menu"],
[data-baseweb="menu"] > ul,
[role="listbox"],
[role="listbox"] > ul {
  background: #ffffff !important;
  color: #111827 !important;
  padding: 4px !important;
  margin: 0 !important;
  color-scheme: light !important;
}

/* Every menu item */
[data-baseweb="menu"] li,
[data-baseweb="menu"] [role="option"],
[role="listbox"] li,
[role="option"] {
  background: #ffffff !important;
  color: #111827 !important;
  font-family: 'Inter', sans-serif !important;
  font-size: 12px !important;
  font-weight: 500 !important;
  padding: 8px 12px !important;
  border-radius: 5px !important;
  cursor: pointer !important;
}
[data-baseweb="menu"] li:hover,
[data-baseweb="menu"] [role="option"]:hover,
[role="option"]:hover {
  background: #EEF3FF !important;
  color: #1E3A7B !important;
}
[data-baseweb="menu"] li[aria-selected="true"],
[role="option"][aria-selected="true"] {
  background: #EEF3FF !important;
  color: #1E3A7B !important;
  font-weight: 600 !important;
}

/* Kill dark arrows / chevrons on each list item */
[data-baseweb="menu"] li svg,
[data-baseweb="menu"] [role="option"] svg,
[role="option"] svg,
[role="listbox"] li svg {
  display: none !important;
}
/* Kill any dark right-border / tick mark divs inside options */
[data-baseweb="menu"] li > div:last-child:empty,
[role="option"] > div:last-child:empty {
  display: none !important;
}

/* Kill any residual dark backgrounds on spans/divs inside the popover */
[data-baseweb="popover"] *,
[data-baseweb="menu"] * {
  color-scheme: light !important;
}
[data-baseweb="popover"] div:not([data-baseweb="menu"]):not(li),
[data-baseweb="popover"] span {
  background: transparent !important;
  color: #111827 !important;
}
/* Force ALL direct children of list items to be transparent */
[data-baseweb="menu"] li > div,
[data-baseweb="menu"] li > span,
[role="option"] > div,
[role="option"] > span {
  background: transparent !important;
  color: inherit !important;
}
[data-baseweb="menu"] li div,
[data-baseweb="menu"] li span,
[role="option"] div,
[role="option"] span {
  background: transparent !important;
  color: inherit !important;
}

/* CALENDAR */
[data-baseweb="calendar"] { background:#ffffff!important; border:1.5px solid var(--g200)!important; border-radius:var(--r-lg)!important; box-shadow:var(--sh-lg)!important }
[data-baseweb="calendar"] * { color:#111827!important; background-color:transparent!important }
[data-baseweb="calendar"] [aria-selected="true"] { background:var(--navy)!important; border-radius:4px!important }
[data-baseweb="calendar"] [aria-selected="true"] * { color:#ffffff!important }

/* TEXT INPUT */
.stTextInput > div > div > input {
  background:#ffffff!important; border:1.5px solid var(--g200)!important;
  border-radius:var(--r-sm)!important; color:#111827!important;
  -webkit-text-fill-color:#111827!important; font-size:12px!important;
  font-family:'Inter',sans-serif!important; padding:7px 11px!important; height:34px!important;
}
.stTextInput > div > div > input:focus { border-color:var(--navy)!important; box-shadow:0 0 0 3px rgba(30,58,123,.08)!important }
.stTextInput > div > div > input::placeholder { color:var(--g400)!important; -webkit-text-fill-color:var(--g400)!important }
.stTextInput label { color:var(--g500)!important; font-size:10px!important; font-weight:700!important; text-transform:uppercase!important; letter-spacing:.07em!important }
.stTextInput { margin-bottom:0!important }

/* DATE INPUT */
.stDateInput > div > div > input {
  background:#ffffff!important; border:1.5px solid var(--g200)!important;
  border-radius:var(--r-sm)!important; color:#111827!important; font-size:12px!important;
  padding:7px 11px!important; height:34px!important;
}
.stDateInput > div { background:#ffffff!important }
.stSelectbox label, .stDateInput label {
  color:var(--g500)!important; font-size:10px!important; font-weight:700!important;
  text-transform:uppercase!important; letter-spacing:.07em!important; margin-bottom:3px!important;
}

/* NUMBER INPUT */
.stNumberInput > div > div > input {
  background:#ffffff!important; border:1.5px solid var(--g200)!important;
  border-radius:var(--r-sm)!important; color:#111827!important;
  -webkit-text-fill-color:#111827!important; font-size:12px!important;
  padding:7px 11px!important; height:34px!important;
}
.stNumberInput label { color:var(--g500)!important; font-size:10px!important; font-weight:700!important; text-transform:uppercase!important; letter-spacing:.07em!important }

/* TEXTAREA */
.stTextArea > div > div > textarea {
  background:#ffffff!important; border:1.5px solid var(--g200)!important;
  border-radius:var(--r-md)!important; color:#111827!important;
  -webkit-text-fill-color:#111827!important; font-size:12px!important;
  font-family:'Inter',sans-serif!important; padding:10px 12px!important; line-height:1.6!important;
}
.stTextArea > div > div > textarea:focus { border-color:var(--navy)!important }
.stTextArea > div > div { background:#ffffff!important; border:none!important; box-shadow:none!important }
.stTextArea label { color:var(--g700)!important; font-size:10px!important; font-weight:700!important; text-transform:uppercase!important; letter-spacing:.07em!important }

/* CHECKBOX */
.stCheckbox label { color:var(--g700)!important; font-size:12px!important }

/* BUTTONS */
.stButton > button {
  background:#ffffff!important; border:1.5px solid var(--g200)!important;
  border-radius:var(--r-sm)!important; color:var(--g700)!important;
  font-family:'Inter',sans-serif!important; font-size:11px!important; font-weight:600!important;
  padding:0 14px!important; height:30px!important; line-height:1!important;
  transition:all .15s ease!important; box-shadow:var(--sh-sm)!important; white-space:nowrap!important;
}
.stButton > button:hover { background:var(--g50)!important; border-color:var(--g300)!important }
.stButton > button[kind="primary"] { background:var(--navy)!important; border-color:var(--navy)!important; color:#fff!important }
[data-testid="stForm"] .stButton > button { width:100%!important }

/* DOWNLOAD BUTTON */
.stDownloadButton > button {
  background:var(--navy)!important; border:none!important; color:#fff!important;
  border-radius:var(--r-sm)!important; font-weight:600!important; font-size:11px!important;
  padding:0 16px!important; height:30px!important;
}

/* TABS */
.stTabs [data-baseweb="tab-list"] {
  background:#ffffff!important; border-radius:8px 8px 0 0!important;
  border-bottom:1px solid var(--g200)!important; gap:0!important; padding:0 6px!important;
}
.stTabs [data-baseweb="tab"] {
  background:transparent!important; border-bottom:2px solid transparent!important; margin-bottom:-1px!important;
  color:var(--g400)!important; font-size:10px!important; font-weight:700!important;
  padding:11px 18px!important; text-transform:uppercase!important; letter-spacing:.1em!important;
}
.stTabs [aria-selected="true"] { color:var(--navy)!important; border-bottom-color:var(--navy)!important }

/* ALERTS — target both old class names and new data-testid patterns */
.stSuccess,[data-testid="stAlert"][data-baseweb="notification"]:has([data-testid="stAlertContentSuccess"]),
div[class*="stSuccess"] {
  background:var(--green-lt)!important; border:1px solid var(--green-bd)!important;
  border-left:4px solid var(--green)!important; color:#15803D!important;
  border-radius:var(--r-sm)!important; padding:10px 14px!important; font-size:12px!important;
  font-weight:600!important;
}
.stError,[data-testid="stAlert"]:has([data-testid="stAlertContentError"]),
div[class*="stError"] {
  background:var(--red-lt)!important; border-left:4px solid var(--red)!important;
  color:#B91C1C!important; border-radius:var(--r-sm)!important;
  padding:10px 14px!important; font-size:12px!important; font-weight:600!important;
}
.stInfo,[data-testid="stAlert"]:has([data-testid="stAlertContentInfo"]),
div[class*="stInfo"] {
  background:#EFF6FF!important; border-left:4px solid #2563EB!important;
  color:#1D4ED8!important; border-radius:var(--r-sm)!important;
  padding:10px 14px!important; font-size:12px!important;
}
.stWarning,[data-testid="stAlert"]:has([data-testid="stAlertContentWarning"]),
div[class*="stWarning"] {
  background:var(--amber-lt)!important; border-left:4px solid var(--amber)!important;
  color:#92400E!important; border-radius:var(--r-sm)!important;
  padding:10px 14px!important; font-size:12px!important; font-weight:600!important;
}
/* Make alert text always visible */
[data-testid="stAlert"] p, [data-testid="stAlert"] div,
[data-testid="stAlert"] span {
  color:inherit!important; font-size:12px!important;
}
[data-testid="stAlert"] svg { display:none!important }

/* EXPANDER */
[data-testid="stExpander"] { background:#ffffff!important; border:1px solid var(--g200)!important; border-radius:var(--r-md)!important; box-shadow:var(--sh-sm)!important; margin-bottom:4px!important }
[data-testid="stExpander"] summary { color:var(--g900)!important; font-size:12px!important; font-weight:600!important; padding:9px 14px!important }

/* FILE UPLOADER */
[data-testid="stFileUploader"] section { background:#ffffff!important; border:2px dashed var(--navy-bd)!important; border-radius:var(--r-md)!important }
[data-testid="stFileUploaderDropzone"] { background:var(--navy-lt)!important; border:2px dashed var(--navy-bd)!important; border-radius:var(--r-md)!important }
[data-testid="stFileUploaderDropzone"] button { background:var(--navy)!important; color:#fff!important; border:none!important; border-radius:var(--r-sm)!important; font-weight:600!important }
[data-testid="stFileUploaderFile"] { background:var(--green-lt)!important; border:1px solid var(--green-bd)!important; border-radius:var(--r-sm)!important; padding:6px 10px!important }

/* DATAFRAME */
[data-testid="stDataFrame"] { border:1px solid var(--g200)!important; border-radius:var(--r-md)!important; overflow:hidden!important }
[data-testid="stDataFrame"] * { background:#ffffff!important; color:var(--g900)!important }
[data-testid="stDataFrame"] th { background:var(--navy-lt)!important; color:var(--navy)!important; font-weight:700!important; font-size:10px!important; text-transform:uppercase!important }

/* METRIC CARDS */
[data-testid="metric-container"] { background:#ffffff!important; border:1px solid var(--g200)!important; border-radius:var(--r-md)!important; padding:14px 16px!important }

/* SCROLLBAR */
::-webkit-scrollbar { width:5px; height:5px }
::-webkit-scrollbar-track { background:var(--g100); border-radius:10px }
::-webkit-scrollbar-thumb { background:var(--g300); border-radius:10px }
/* Additional Cost button — white outlined */
.ac-btn-wrap > div > button { background:#fff!important;color:#1E3A7B!important;
  border:1px solid #C7D7FD!important;font-weight:600!important;
  font-size:11px!important;border-radius:6px!important; }
.ac-btn-wrap > div > button:hover { background:#EEF3FF!important; }

/* MODAL KEYFRAME */
@keyframes mIn { from{opacity:0;transform:scale(.96) translateY(8px)} to{opacity:1;transform:scale(1) translateY(0)} }

/* KPI CARD */
.kpi-card { background:#ffffff; border:1px solid var(--g200); border-radius:var(--r-md); padding:14px 16px 12px; box-shadow:var(--sh-sm); position:relative; overflow:hidden; min-height:90px }
.kpi-card::before { content:''; position:absolute; top:0; left:0; right:0; height:3px; border-radius:var(--r-md) var(--r-md) 0 0 }
.kpi-card.navy::before { background:var(--navy) }
.kpi-card.green::before { background:var(--green) }
.kpi-card.amber::before { background:var(--amber) }
.kpi-card.red::before { background:var(--red) }
.kpi-card.teal::before { background:var(--teal) }
.kpi-card.slate::before { background:#64748B }
.kpi-card.purple::before { background:var(--purple) }
.kpi-card-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:8px }
.kpi-label { font-size:9px; font-weight:700; color:var(--g500); text-transform:uppercase; letter-spacing:.09em }
.kpi-icon { width:26px; height:26px; border-radius:6px; display:flex; align-items:center; justify-content:center; font-size:13px; flex-shrink:0 }
.kpi-icon.navy { background:var(--navy-lt) }
.kpi-icon.green { background:var(--green-lt) }
.kpi-icon.amber { background:var(--amber-lt) }
.kpi-icon.red { background:var(--red-lt) }
.kpi-icon.teal { background:#E0F2F1 }
.kpi-icon.slate { background:#F1F5F9 }
.kpi-icon.purple { background:var(--purple-lt) }
.kpi-value { font-size:22px; font-weight:800; color:var(--g900); letter-spacing:-.5px; line-height:1 }
.kpi-sub { font-size:10px; color:var(--g400); margin-top:4px; font-weight:500 }

/* ENTERPRISE TABLE */
.ent-table { width:100%; border-collapse:collapse; background:#ffffff; font-size:12px }
.ent-th { background:var(--navy-lt); color:var(--navy); font-size:9px; font-weight:700; text-transform:uppercase; letter-spacing:.08em; padding:9px 12px; border-bottom:1.5px solid var(--navy-bd); text-align:left; white-space:nowrap }
.ent-td { padding:7px 12px; color:var(--g700); border-bottom:1px solid var(--g100); vertical-align:middle }
.ent-td-bold { padding:7px 12px; font-weight:700; color:var(--g900); border-bottom:1px solid var(--g100); vertical-align:middle }
.ent-table-wrap { border:1px solid var(--g200); border-radius:var(--r-md); overflow:hidden; box-shadow:var(--sh-sm) }

/* ACTION BUTTONS */
/* ═══ DISPATCHED TAB — DELIVER / RETURN / CANCEL BUTTONS ═══════════════
   Marker divs are direct children of each column → :has(>.dp-xxx-btn) works. */
div[data-testid="column"]:has(.dp-del-btn) .stButton>button {
  background:#F0FDF4!important; border:1.5px solid #BBF7D0!important;
  color:#15803D!important; font-size:11px!important; font-weight:700!important;
  border-radius:6px!important; height:32px!important; padding:0 6px!important;
  white-space:nowrap!important; width:100%!important;
}
div[data-testid="column"]:has(.dp-del-btn) .stButton>button:hover {
  background:#16A34A!important; color:#fff!important; border-color:#16A34A!important;
}
div[data-testid="column"]:has(.dp-ret-btn) .stButton>button {
  background:#FFFBEB!important; border:1.5px solid #FDE68A!important;
  color:#92400E!important; font-size:11px!important; font-weight:700!important;
  border-radius:6px!important; height:32px!important; padding:0 6px!important;
  white-space:nowrap!important; width:100%!important;
}
div[data-testid="column"]:has(.dp-ret-btn) .stButton>button:hover {
  background:#D97706!important; color:#fff!important; border-color:#D97706!important;
}
div[data-testid="column"]:has(.dp-can-btn) .stButton>button {
  background:#FEF2F2!important; border:1.5px solid #FECACA!important;
  color:#B91C1C!important; font-size:11px!important; font-weight:700!important;
  border-radius:6px!important; height:32px!important; padding:0 6px!important;
  white-space:nowrap!important; width:100%!important;
}
div[data-testid="column"]:has(.dp-can-btn) .stButton>button:hover {
  background:#DC2626!important; color:#fff!important; border-color:#DC2626!important;
}
div[data-testid="column"]:has(.ci-btn-pend) .stButton>button { background:var(--red-lt)!important; border:1.5px solid #FECACA!important; color:#B91C1C!important; font-weight:700!important; font-size:12px!important; padding:10px 0!important; border-radius:var(--r-sm)!important; width:100%!important }
div[data-testid="column"]:has(.di-btn-pend) .stButton>button { background:var(--green)!important; border:1.5px solid var(--green)!important; color:#fff!important; font-weight:700!important; font-size:12px!important; padding:10px 0!important; border-radius:var(--r-sm)!important; width:100%!important }
div[data-testid="column"]:has(.so-dp-btn) .stButton>button { background:var(--red-lt)!important; border:1.5px solid #FECACA!important; color:#B91C1C!important; font-weight:600!important; font-size:11px!important; height:30px!important; border-radius:var(--r-sm)!important }
div[data-testid="column"]:has(.ref-dp-btn) .stButton>button { background:var(--navy-lt)!important; border:1.5px solid var(--navy-bd)!important; color:var(--navy)!important; font-weight:600!important; font-size:11px!important; height:30px!important; border-radius:var(--r-sm)!important }

/* ═══ MARKER DIVS — must be invisible (used only as CSS :has() anchors) ══ */
/* These empty divs are injected before each button to style it via :has().  */
/* Without this, Streamlit renders them as dark/black boxes.                 */
.dp-del-btn, .dp-ret-btn, .dp-can-btn,
.pod-upload-btn, .pod-view-btn, .pod-reup-btn, .pod-verified-btn,
.pod-dl-btn, .ci-btn-pend, .di-btn-pend,
[class$="-btn"]:empty {
  display: none !important;
  width: 0 !important;
  height: 0 !important;
  overflow: hidden !important;
  margin: 0 !important;
  padding: 0 !important;
}

/* ═══ POD IN-ROW ACTION BUTTONS ═════════════════════════════════════════
   Marker divs are 3-4 levels inside the column (element-container >
   stMarkdownContainer > div > .marker). Use descendant :has() (no >).   */
/* Upload POD — navy (class-based selector) */
div[class*="pod-up-"] .stButton>button {
    background:#1E3A7B!important;border:1.5px solid #1E3A7B!important;
    color:#ffffff!important;font-size:10px!important;font-weight:700!important;
    border-radius:5px!important;height:28px!important;padding:0 6px!important;
    white-space:nowrap!important;
}
/* Upload POD — navy */
div[data-testid="column"]:has(.pod-upload-btn) .stButton>button {
  background:#EEF3FF!important; border:1.5px solid #C7D7FD!important;
  color:#1E3A7B!important; font-size:11px!important; font-weight:700!important;
  border-radius:6px!important; width:100%!important; padding:0 10px!important;
  height:32px!important; white-space:nowrap!important;
}
div[data-testid="column"]:has(.pod-upload-btn) .stButton>button:hover {
  background:#1E3A7B!important; color:#fff!important; border-color:#1E3A7B!important;
}
/* View POD — green */
div[data-testid="column"]:has(.pod-view-btn) .stButton>button {
  background:#F0FDF4!important; border:1.5px solid #BBF7D0!important;
  color:#15803D!important; font-size:11px!important; font-weight:700!important;
  border-radius:6px!important; width:100%!important; padding:0 10px!important;
  height:32px!important; white-space:nowrap!important;
}
div[data-testid="column"]:has(.pod-view-btn) .stButton>button:hover {
  background:#16A34A!important; color:#fff!important; border-color:#16A34A!important;
}
/* Re-upload — amber */
div[data-testid="column"]:has(.pod-reup-btn) .stButton>button {
  background:#FFFBEB!important; border:1.5px solid #FDE68A!important;
  color:#92400E!important; font-size:11px!important; font-weight:700!important;
  border-radius:6px!important; width:100%!important; padding:0 10px!important;
  height:32px!important; white-space:nowrap!important;
}
div[data-testid="column"]:has(.pod-reup-btn) .stButton>button:hover {
  background:#D97706!important; color:#fff!important; border-color:#D97706!important;
}
/* Verified — green chip */
div[data-testid="column"]:has(.pod-verified-btn) .stButton>button {
  background:#F0FDF4!important; border:1.5px solid #BBF7D0!important;
  color:#15803D!important; font-size:11px!important; font-weight:700!important;
  border-radius:6px!important; width:100%!important; padding:0 10px!important;
  height:32px!important; white-space:nowrap!important;
}
div[data-testid="column"]:has(.pod-verified-btn) .stButton>button:hover {
  background:#16A34A!important; color:#fff!important; border-color:#16A34A!important;
}

/* ═══ POD STATUS BADGES ═════════════════════════════════════════════════ */
.pod-badge {
  display:inline-flex; align-items:center; gap:4px;
  font-size:10px; font-weight:700; padding:3px 8px;
  border-radius:20px; white-space:nowrap; border:1px solid;
}
.pod-verified  { background:#F0FDF4; color:#15803D; border-color:#BBF7D0 }
.pod-manual    { background:#FFFBEB; color:#92400E; border-color:#FDE68A }
.pod-rejected  { background:#FEF2F2; color:#B91C1C; border-color:#FECACA }
.pod-pending   { background:#F1F5F9; color:#64748B; border-color:#CBD5E1 }
.pod-uploaded  { background:#EEF3FF; color:#1E3A7B; border-color:#C7D7FD }

/* POD upload progress animation */
@keyframes pod-progress {
  0%   { width: 20%; opacity:.8 }
  100% { width: 85%; opacity:1  }
}

/* POD thumbnail icon in status cell */
.pod-thumb {
  width:28px; height:28px; border-radius:4px; object-fit:cover;
  border:1px solid #E2E8F0; vertical-align:middle; margin-right:6px;
}
.pod-thumb-icon {
  display:inline-flex; align-items:center; justify-content:center;
  width:28px; height:28px; border-radius:4px;
  background:#EEF3FF; border:1px solid #C7D7FD;
  font-size:14px; vertical-align:middle; margin-right:6px;
}

/* ═══ POD SCORE BAR ══════════════════════════════════════════════════════ */
.pod-score-wrap {
  background:#E2E8F0; border-radius:10px; height:4px; width:60px;
  overflow:hidden; display:inline-block; vertical-align:middle; margin-top:3px;
}
.pod-score-fill { height:100%; border-radius:10px; transition:width .3s ease }

/* ═══ FILTER BAR ════════════════════════════════════════════════════════ */
.filter-bar {
  background:#ffffff; border:1px solid var(--g200); border-radius:var(--r-md);
  padding:8px 14px; display:flex; align-items:center; gap:8px;
  margin-bottom:10px; box-shadow:var(--sh-sm);
}
.filter-label {
  font-size:9px; font-weight:700; color:var(--g400);
  text-transform:uppercase; letter-spacing:.08em; white-space:nowrap;
}
.filter-divider {
  width:1px; height:20px; background:var(--g200); flex-shrink:0; margin:0 2px;
}

/* ═══ POD UPLOAD MODAL ENHANCEMENTS ════════════════════════════════════ */
.pod-dropzone {
  border:2px dashed #C7D7FD; border-radius:10px;
  background:#F8FAFF; padding:24px 16px; text-align:center;
  transition:all .2s ease; cursor:pointer; margin-bottom:12px;
}
.pod-dropzone:hover { border-color:#1E3A7B; background:#EEF3FF }
.pod-dropzone-icon { font-size:32px; margin-bottom:8px; display:block }
.pod-dropzone-title { font-size:13px; font-weight:700; color:#1E3A7B; margin-bottom:4px }
.pod-dropzone-sub { font-size:11px; color:#64748B }
.pod-camera-strip {
  background:#F0FDF4; border:1px solid #BBF7D0; border-radius:8px;
  padding:8px 12px; display:flex; align-items:center; gap:10px;
  margin-bottom:12px; font-size:11px; color:#15803D;
}
.pod-file-preview {
  background:#F8FAFF; border:1px solid #E2E8F0; border-radius:8px;
  padding:8px 12px; display:flex; align-items:center; gap:8px;
  margin-bottom:10px;
}
.pod-progress-bar {
  background:#E2E8F0; border-radius:10px; height:6px; overflow:hidden; margin:8px 0;
}
.pod-progress-fill {
  height:100%; background:linear-gradient(90deg,#1E3A7B,#1a7a7a);
  border-radius:10px; animation:progress-stripe 1s linear infinite;
  width:100%;
}
@keyframes progress-stripe {
  0%   { background-position: 0 0 }
  100% { background-position: 30px 0 }
}

/* ═══ POD ACTION BUTTONS — compact right-aligned rows below table ═══════
   Each row: wide empty spacer (col 1) + narrow button area (col 2).
   Spacer col contents are empty, button col holds Upload/View/Download.  */
/* Tighten vertical spacing between action rows */
.ent-table-wrap ~ [data-testid="stVerticalBlock"] > [data-testid="element-container"],
.ent-table-wrap ~ [data-testid="stVerticalBlock"] > div > [data-testid="element-container"] {
  padding-top: 0 !important;
  padding-bottom: 0 !important;
  margin-top: 0 !important;
  margin-bottom: 1px !important;
}
.ent-table-wrap ~ [data-testid="stVerticalBlock"] [data-testid="stHorizontalBlock"] {
  gap: 4px !important;
  margin-bottom: 0 !important;
}
/* Spacer col (first child) — truly empty, collapse it */
.ent-table-wrap ~ [data-testid="stVerticalBlock"] [data-testid="stHorizontalBlock"] > div:first-child:not(:only-child) > [data-testid="element-container"] {
  display: none !important;
}

/* SECTION HEADER */
.sec-hdr { display:flex; align-items:center; gap:7px; margin:14px 0 10px }
.sec-hdr-bar { width:3px; height:14px; background:var(--navy); border-radius:2px; flex-shrink:0 }
.sec-hdr-text { font-size:10px; font-weight:700; color:var(--navy); text-transform:uppercase; letter-spacing:.1em }
.sec-hdr-sub { font-size:10px; color:var(--g400); margin-left:4px }

/* NO DATA */
.no-data-box { background:var(--navy-lt); border:1.5px dashed var(--navy-bd); border-radius:var(--r-md); padding:20px 24px; display:flex; align-items:center; gap:14px; margin:6px 0 }

/* STATUS BADGES */
.badge { display:inline-block; font-size:10px; font-weight:700; padding:2px 10px; border-radius:20px; white-space:nowrap; border:1px solid }
.badge-pending { background:var(--amber-lt); color:#92400E; border-color:#FDE68A }
.badge-dispatched { background:#EFF6FF; color:#1D4ED8; border-color:#BFDBFE }
.badge-delivered { background:var(--green-lt); color:#15803D; border-color:var(--green-bd) }
.badge-returned { background:#F5F3FF; color:#6D28D9; border-color:#DDD6FE }
.badge-cancelled { background:var(--red-lt); color:#B91C1C; border-color:#FECACA }

/* MODAL */
@keyframes mfIn { from{opacity:0;transform:translate(-50%,-54%) scale(.96)} to{opacity:1;transform:translate(-50%,-52%) scale(1)} }


</style>
""", unsafe_allow_html=True)

for k, v in {
    "page": "login", "depot_number": None, "depot_name": None, "zone": None,
    "email": None, "name": None, "role": "depot", "read_only": False,
    "sap_kpi": None,
    "inv_cache": None, "cache_ts": None,
    "pend_cache": None,
    "disp_cache": None, "comp_cache": None, "ret_cache": None, "canc_cache": None,
    "msg": None, "msg_type": "success",
    "active_tab": 0,
    "d_sel": 0,
    "rpt_active": "pending",
    "pod_store": {},
    "_pod_store_loaded": False,
    "shipment_store": {},
    "ac_store": {},
    "_ac_loaded": False,
    "pod_active_upload": None,
    "pod_active_view":   None,
}.items():
    if k not in st.session_state:
        st.session_state[k] = v


def GET(path, params=None):
    try:
        if path == "/invoices":
            depot = (params or {}).get("depot", st.session_state.get("depot_number", ""))
            limit = int((params or {}).get("limit", 2000))
            return [inv.to_dict() for inv in sap.get_invoices(depot, limit)]
        if path == "/sap/status":
            return {"available": True}
    except Exception:
        pass
    return None

def POST(path, body):
    try:
        if path == "/invoices/bulk":
            return sap.bulk_create_invoices(body)
        elif path == "/sap/sync":
            return {"success": True, "imported": 0, "skipped": 0, "errors": 0,
                    "message": "SAP sync via OData — invoices loaded at login."}
    except Exception:
        pass
    return {"success": True}

def PATCH(path, body):
    import re as _re
    try:
        m = _re.match(r"^/invoices/(.+)$", path)
        if m:
            inv_no   = m.group(1)
            werks    = st.session_state.get("depot_number", "")
            row_data = {}
            for _ck in ("inv_cache", "disp_cache", "comp_cache"):
                _c = st.session_state.get(_ck)
                if _c is not None and not _c.empty and "invoice_no" in _c.columns:
                    _r = _c[_c["invoice_no"] == inv_no]
                    if not _r.empty:
                        row_data = _r.iloc[0].to_dict()
                        break
            if body.get("status") == "Cancelled":
                sap.post_cancel(
                    invoice_no    = inv_no,
                    werks         = werks,
                    row_data      = row_data,
                    cancel_date   = body.get("cancel_date", ""),
                    cancel_reason = body.get("cancel_reason", ""),
                )
            elif body.get("status") == "Returned":
                sap.post_returned(
                    invoice_no     = inv_no,
                    werks          = werks,
                    row_data       = row_data,
                    receiving_date = body.get("cancel_date", ""),
                    cancel_reason  = body.get("cancel_reason", ""),
                )
            elif body.get("status") == "Completed":
                sap.post_completed(
                    invoice_no           = inv_no,
                   werks                = werks,
                     row_data             = row_data,
                     actual_delivery_date = body.get("actual_delivery_date", ""),
                 )
            else:
                sap.post_dispatch(
                    invoice_no    = inv_no,
                    werks         = werks,
                    row_data      = row_data,
                    dispatch_date = body.get("dispatch_date", ""),
                    lr_no         = body.get("lr_no", ""),
                    vehicle_no    = body.get("vehicle_no", ""),
                    vehicle_type  = body.get("vehicle_type", ""),
                    transporter   = body.get("transporter", ""),
                    cases         = body.get("no_of_cases", 0),
                )
            return {"success": True}
    except sap.SAPODataError as e:
        return {"success": False, "error": str(e)}
    except Exception as e:
        return {"success": False, "error": str(e)}
    return {"success": True}

def to_date(v):
    if v is None: return None
    try:
        if pd.isnull(v): return None
    except Exception: pass
    if isinstance(v, datetime.datetime): return v.date()
    if isinstance(v, datetime.date): return v
    s = str(v).strip().lower()
    if s in ("","none","nat","nan"): return None
    try: return datetime.date.fromisoformat(str(v)[:10])
    except: return None


def ensure_types(df):
    for c in ["total_delay","delay_delivery","delay_dispatch","invoice_value","no_of_cases","agreed_tat","distance_km"]:
        if c in df.columns: df[c] = pd.to_numeric(df[c], errors="coerce")
    for c in ["invoice_date","dispatch_date","edd","actual_delivery_date","order_receiving_date","payment_receiving_date"]:
        if c in df.columns: df[c] = pd.to_datetime(df[c], errors="coerce")
    if "route_code" not in df.columns:
        df["route_code"] = ""
    df["route_code"] = df["route_code"].fillna("")
    if "gross_weight_kg" not in df.columns:
        df["gross_weight_kg"] = None
    df["gross_weight_kg"] = pd.to_numeric(df["gross_weight_kg"], errors="coerce")
    return df

def _fill_depot(df: pd.DataFrame) -> pd.DataFrame:
    _dn = st.session_state.get("depot_number", "")
    if _dn and df is not None and not df.empty and "depot" in df.columns:
        df["depot"] = df["depot"].fillna("").replace("", _dn)
    return df

def load_df(force=False):
    sap_rows = st.session_state.pop("_sap_inv_rows", None)
    if sap_rows and st.session_state.inv_cache is None:
        df = ensure_types(pd.DataFrame(sap_rows))
        st.session_state.inv_cache = df
        st.session_state.cache_ts  = datetime.datetime.now()
    age = (datetime.datetime.now()-st.session_state.cache_ts).seconds if st.session_state.cache_ts else 9999
    if st.session_state.inv_cache is None or force or age > 90:
        try:
            from sap.invoices import get_invoices as _sap_inv
            depot = st.session_state.get("depot_number", "")
            if depot:
                rows = [inv.to_dict() for inv in _sap_inv(depot)]
                if rows:
                    df = ensure_types(pd.DataFrame(rows))
                    if "depot" in df.columns:
                        df["depot"] = df["depot"].fillna("").replace("", depot)
                    else:
                        df["depot"] = depot
                    st.session_state.inv_cache = df
                    st.session_state.cache_ts  = datetime.datetime.now()
        except Exception:
            pass
    return st.session_state.inv_cache if st.session_state.inv_cache is not None else pd.DataFrame()


def load_pod_store():
    depot = st.session_state.get("depot_number")
    if not depot:
        return
    try:
        data = GET("/pods", {"depot": depot})
        if data and isinstance(data, list):
            import json as _json
            for rec in data:
                inv = str(rec.get("invoice_no", "")).strip()
                if not inv:
                    continue
                st.session_state.pod_store[inv] = {
                    "data":         rec.get("file_b64", "") or rec.get("data", ""),
                    "content_type": rec.get("file_type", "") or rec.get("content_type", ""),
                    "filename":     rec.get("filename", "pod_file"),
                    "uploaded_at":  rec.get("uploaded_at", ""),
                }
    except Exception:
        pass



def get_pod(inv_no: str):
    return st.session_state.get("pod_store", {}).get(str(inv_no))




def top_bar():
    now       = datetime.datetime.now()
    role      = st.session_state.get("role", "depot")
    is_hq     = (role == "hq")
    dn        = st.session_state.depot_number or ("HQ" if is_hq else "")
    nm        = st.session_state.depot_name   or (st.session_state.get("name", "") if is_hq else "")
    zn        = st.session_state.get("zone")  or ""
    em        = st.session_state.email        or ""
    initials  = "HQ" if is_hq else ((dn[:2]).upper() if dn else "D")
    panel_lbl = "HQ VIEW" if is_hq else "DEPOT PANEL"
    avatar_bg = "linear-gradient(135deg,#7C3AED,#1E3A7B)" if is_hq else "linear-gradient(135deg,#1E3A7B,#16A34A)"

    zone_pill = (
        '<span style="font-size:9px;font-weight:600;color:#1a7a7a;'
        'background:#F0FDF4;border:1px solid #BBF7D0;'
        'border-radius:3px;padding:1px 5px;display:inline-block;margin-top:1px;">'
        + zn + '</span>'
    ) if zn else ""

    _lmime2   = _LOGO_MIME or "image/jpeg"
    logo_html = (
        f'<img src="data:{_lmime2};base64,' + EMAMI_LOGO_B64 + '" '
        'style="height:40px;width:auto;object-fit:contain;display:block;" alt="Emami">'
    ) if EMAMI_LOGO_B64 else (
        '<span style="font-size:14px;font-weight:900;color:#1E3A7B;font-style:italic;">emami</span>'
        '<span style="font-size:10px;font-weight:800;color:#1a7a7a;letter-spacing:.1em;text-transform:uppercase;margin-left:4px;">LIMITED</span>'
    )

    date_str = now.strftime("%d %b %Y")
    time_str = now.strftime("%H:%M")

    html = (
        "<style>"
        "section.main{background:#EEF1F6!important}"
        ".block-container{padding-top:52px!important;max-width:100%!important;padding-bottom:1.5rem!important}"
        "section[data-testid='stMain']>div{padding-top:0!important}"
        "</style>"
        "<div style='background:#ffffff;height:52px;padding:0 20px;display:flex;align-items:center;"
        "justify-content:space-between;border-bottom:2px solid #16A34A;"
        "box-shadow:0 1px 4px rgba(0,0,0,.07);position:fixed;top:0;left:0;right:0;z-index:1000;'>"

        "<div style='display:flex;align-items:center;gap:0;'>"
        "<div style='display:flex;align-items:center;padding-right:14px;border-right:1px solid #E2E8F0;'>"
        + logo_html +
        "</div>"
        "<div style='display:flex;flex-direction:column;padding:0 14px;border-right:1px solid #E2E8F0;line-height:1.2;'>"
        "<div style='display:flex;align-items:baseline;gap:4px;'>"
        "<span style='font-size:15px;font-weight:800;color:#1E3A7B;letter-spacing:-.4px;font-style:italic;'>emami</span>"
        "<span style='font-size:8px;font-weight:800;color:#1a7a7a;letter-spacing:.12em;text-transform:uppercase;'>LIMITED</span>"
        "</div>"
        "<span style='font-size:8px;font-weight:600;color:#94A3B8;letter-spacing:.08em;text-transform:uppercase;margin-top:1px;'>Dispatch Intelligence System</span>"
        "</div>"
        "<div style='padding-left:14px;'>"
        "<span style='background:#EEF3FF;border:1px solid #C7D7FD;border-radius:4px;"
        "padding:3px 10px;font-size:9px;font-weight:700;color:#1E3A7B;"
        "letter-spacing:.08em;text-transform:uppercase;'>" + panel_lbl + "</span>"
        "</div>"
        "</div>"

        "<div style='display:flex;align-items:center;gap:10px;'>"
        "<div style='display:flex;align-items:center;gap:5px;background:#F0FDF4;"
        "border:1px solid #BBF7D0;border-radius:20px;padding:3px 10px;'>"
        "<span style='display:inline-block;width:6px;height:6px;border-radius:50%;background:#16A34A;'></span>"
        "<span style='font-size:9px;font-weight:700;color:#15803D;letter-spacing:.08em;'>LIVE</span>"
        "</div>"
        "<span class='topbar-dt' style='font-size:10px;color:#94A3B8;'>" + date_str + "</span>"
        "<span class='topbar-dt' style='font-size:10px;font-weight:600;color:#374151;'>" + time_str + "</span>"
        "<div class='topbar-sep' style='width:1px;height:20px;background:#E2E8F0;'></div>"
        "<div style='display:flex;align-items:center;gap:8px;'>"
        "<div style='width:30px;height:30px;background:" + avatar_bg + ";"
        "border-radius:50%;display:flex;align-items:center;justify-content:center;"
        "font-size:11px;font-weight:700;color:#fff;'>" + initials + "</div>"
        "<div style='display:flex;flex-direction:column;line-height:1.3;'>"
        + (
            "<span style='font-size:11px;font-weight:700;color:#0F172A;'>" + em + "</span>"
            if is_hq else
            "<span style='font-size:11px;font-weight:700;color:#0F172A;'>" + dn + (" — " + nm if nm else "") + "</span>"
            + zone_pill +
            "<span class='topbar-email' style='font-size:9px;color:#94A3B8;'>" + em + "</span>"
        )
        + "</div>"
        "</div>"
        "</div>"
        "</div>"
        "</div>"
    )
    st.markdown(html, unsafe_allow_html=True)


def check_sap_status():
    st.session_state.sap_available = True

def main():
    _sp, _tb_c1 = st.columns([10, 1])
    with _tb_c1:
        st.markdown("""<style>
[class*="st-key-_dp_tbso"] button{background:#16A34A!important;border:1.5px solid #16A34A!important;
color:#fff!important;font-size:10px!important;font-weight:700!important;
height:26px!important;border-radius:6px!important;padding:0 10px!important;
width:100%!important;white-space:nowrap!important;box-shadow:0 1px 3px rgba(22,163,74,.25)!important;}
[class*="st-key-_dp_tbso"] button:hover{background:#15803D!important;border-color:#15803D!important;}
[class*="st-key-_dp_tbso"] button p{font-size:10px!important;font-weight:700!important;color:#fff!important;margin:0!important;}
</style>""", unsafe_allow_html=True)
        if st.button("Sign Out", key="_dp_tbso", use_container_width=True):
            for k in list(st.session_state.keys()): del st.session_state[k]
            st.rerun()

    st.markdown("""<style>

    /* ── Base: remove Streamlit width cap, full-viewport ── */
    .block-container {
        max-width:100% !important;
        padding-left:1.2rem !important;
        padding-right:1.2rem !important;
        padding-bottom:64px !important;
    }

    /* ── Nav tab buttons ─────────────────────────────────────────────── */
    div[class*="st-key-nav_0"] button, div[class*="st-key-nav_1"] button,
    div[class*="st-key-nav_2"] button, div[class*="st-key-nav_3"] button,
    div[class*="st-key-nav_4"] button, div[class*="st-key-nav_5"] button,
    div[class*="st-key-nav_6"] button {
        border-radius:6px 6px 0 0 !important; font-size:10px !important;
        font-weight:700 !important; letter-spacing:.05em !important;
        padding:6px 2px !important; border-bottom:none !important;
    }
    @media (min-width:1440px) {
        .block-container { padding-left:2rem !important; padding-right:2rem !important; }
    }

    /* ── KPI cards: equal height, clamp font so GSV never overflows ── */
    .db-kpi { height:100%; box-sizing:border-box; }
    .db-kpi-val {
        font-size:clamp(11px,1.4vw,20px) !important;
        overflow:hidden !important;
        text-overflow:ellipsis !important;
        white-space:nowrap !important;
    }

    /* ── DESKTOP ≥1400px ── */
    @media (min-width:1400px) {
        [data-testid="stHorizontalBlock"] { gap:10px !important; }
    }

    /* ── LAPTOP 1024–1399px ── */
    @media (min-width:1024px) and (max-width:1399px) {
        [data-testid="stHorizontalBlock"] { gap:7px !important; }
        .db-kpi-body { padding:8px 10px 7px !important; }
        .db-kpi-val { font-size:clamp(11px,1.2vw,16px) !important; }
    }

    /* ── TABLET LANDSCAPE 768–1023px ── */
    @media (min-width:768px) and (max-width:1023px) {
        /* KPI dashboard cards — 3 per row (5-col → 3+2) */
        [data-testid="stHorizontalBlock"]:has(.db-kpi) {
            gap:6px !important; flex-wrap:wrap !important;
        }
        [data-testid="stHorizontalBlock"]:has(.db-kpi) > [data-testid="column"] {
            flex:1 1 calc(33.33% - 6px) !important;
            min-width:160px !important;
            max-width:calc(33.33% - 6px) !important;
        }
        /* Business insight cards — 2 per row */
        [data-testid="stHorizontalBlock"]:has(.db-insight) {
            gap:6px !important; flex-wrap:wrap !important;
        }
        [data-testid="stHorizontalBlock"]:has(.db-insight) > [data-testid="column"] {
            flex:1 1 calc(50% - 4px) !important;
            min-width:180px !important;
            max-width:calc(50% - 4px) !important;
        }
        .db-kpi-body { padding:7px 8px 6px !important; }
        .db-kpi-val { font-size:clamp(12px,1.5vw,16px) !important; }
    }
    /* ── NARROW TABLET (768–900px): trim top-bar to prevent overflow ── */
    @media (min-width:768px) and (max-width:900px) {
        .topbar-dt    { display:none !important; }
        .topbar-sep   { display:none !important; }
        .topbar-email { display:none !important; }
    }

    /* ── MOBILE <768px: show warning, hide app ── */
    @media (max-width:767px) {
        .app-content { display:none !important; }
        .mobile-warn { display:flex !important; }
    }
    @media (min-width:768px) {
        .mobile-warn { display:none !important; }
    }

    /* Mobile warning card */
    .mobile-warn {
        display:none;
        position:fixed; inset:0; z-index:9999;
        background:#F8FAFF;
        align-items:center; justify-content:center;
        flex-direction:column; text-align:center; padding:32px;
    }
    .mobile-warn-box {
        background:#fff; border:1px solid #BFDBFE;
        border-radius:16px; padding:32px 28px; max-width:360px;
        box-shadow:0 4px 24px rgba(30,64,175,.12);
    }

    [data-testid="stAppViewContainer"] { min-height:100vh; }
    .main .block-container { animation:none !important; }

    /* ── Compact top area ─────────────────────────────────────────────── */
    /* Sign-out row: pin to button height, zero margin */
    [data-testid="stHorizontalBlock"]:has([class*="st-key-_dp_tbso"]) {
        margin-top:0 !important; margin-bottom:0 !important; padding-bottom:0 !important;
        max-height:26px !important;
    }
    /* Nav buttons: pull up hard — cancels gaps from intermediate markdown elements */
    [data-testid="stHorizontalBlock"]:has([class*="st-key-nav_0"]) {
        margin-top:-18px !important; margin-bottom:0 !important;
    }

    /* Collapse gap: buttons row → tabs */
    [data-testid="stHorizontalBlock"]:has([class*="st-key-_dp_tbref"]) {
        margin-bottom:0 !important; padding-bottom:0 !important; margin-top:0 !important;
    }
    [data-testid="stHorizontalBlock"]:has([class*="st-key-_dp_tbref"]) ~ [data-testid="element-container"] {
        height:0 !important; overflow:hidden !important; margin:0 !important; padding:0 !important;
    }
    [data-testid="stTabs"] { margin-top:-12px !important; }
    [data-testid="stTabs"] [data-baseweb="tab-list"] {
        position:sticky !important;
        top:52px !important;
        z-index:100 !important;
        background:#fff !important;
        border-bottom:1px solid #E2E8F0 !important;
    }

    .dtb { position:sticky; top:96px; z-index:50; }

    .ship-sidebar-list [data-testid="stRadio"]>div {
        max-height:calc(100vh - 260px) !important;
        overflow-y:auto !important;
    }

    .rp-tbl-scroll { overflow-x:auto !important; -webkit-overflow-scrolling:touch; }
    .rp-tbl-inner  { min-width:860px; }
    .rp-tbl-hdr    { position:sticky !important; top:0 !important; z-index:20 !important; }

    [data-testid="stPlotlyChart"] { overflow:visible !important; }
    .ship-sidebar,.rp-panel,.rf-wrap { box-shadow:0 1px 6px rgba(15,23,42,.07) !important; }


    </style>""", unsafe_allow_html=True)

    st.markdown("""
    <div class="mobile-warn">
      <div class="mobile-warn-box">
        <div style="font-size:36px;margin-bottom:12px;">📱</div>
        <div style="font-size:17px;font-weight:800;color:#1E3A7B;margin-bottom:8px;">
          Mobile Device Not Supported</div>
        <div style="font-size:13px;color:#475569;line-height:1.7;">
          This application is designed for operational use on
          <strong>tablet, laptop, and desktop</strong> devices.<br>
          Please use a screen wider than 768 px for the best experience.
        </div>
      </div>
    </div>""", unsafe_allow_html=True)
    top_bar()
    # Load POD store on first run after login (app.py login flow skips main_panel's page_login)
    if not st.session_state.get("_pod_store_loaded"):
        load_pod_store()
        st.session_state["_pod_store_loaded"] = True
    read_only   = st.session_state.get("read_only", False)
    _all_depots = st.session_state.get("depots") or []

    df = load_df()

    if not df.empty and "status" in df.columns and "dispatch_date" in df.columns:
        pn  = int(((df["status"]=="Pending")&(df["dispatch_date"].isna())).sum())
        pnd = int(((df["status"]=="Pending")&(df["dispatch_date"].notna())).sum())
    else:
        pn = pnd = 0

    if not df.empty:
        _dcr  = df["cancel_reason"].fillna("") if "cancel_reason" in df.columns else pd.Series("", index=df.index)
        pn_rt = int(((df["status"] == "Returned") | ((df["status"] == "Cancelled") & _dcr.str.startswith("RETURNED"))).sum())
        pn_cn = int(((df["status"] == "Cancelled") & ~_dcr.str.startswith("RETURNED")).sum())
    else:
        pn_rt = pn_cn = 0
    pod_pend = sum(1 for inv in (df[df["status"]=="Completed"]["invoice_no"].astype(str) if not df.empty else []) if not get_pod(inv))

    tabs = [
        "DASHBOARD",
        f"PENDING{(' · '+str(pn)) if pn else ''}",
        f"DISPATCHED{(' · '+str(pnd)) if pnd else ''}",
        f"COMPLETED{(' · POD: '+str(pod_pend)+' pending') if pod_pend else ''}",
        f"RETURNED{(' · '+str(pn_rt)) if pn_rt else ''}",
        f"CANCELLED{(' · '+str(pn_cn)) if pn_cn else ''}",
        "📊 REPORTS",
    ]
    _ctx = _NS(
        PATCH=PATCH, POST=POST,
        get_pod=get_pod,
        sap_check=check_sap_status,
        reload_df=lambda: load_df(force=True),
    )

    _active = st.session_state.get("active_tab", 0)

    _nav_items = [
        (0, "DASHBOARD",  ""),
        (1, "PENDING",    ""),
        (2, "DISPATCHED", ""),
        (3, "COMPLETED",  ""),
        (4, "RETURNED",   ""),
        (5, "CANCELLED",  ""),
        (6, "📊 REPORTS", ""),
    ]
    _tab_cache = {
        0: "inv_cache",
        1: "pend_cache",
        2: "disp_cache",
        3: "comp_cache",
        4: "ret_cache",
        5: "canc_cache",
        6: None,
    }
    _ncols = st.columns(len(_nav_items))
    for _ni, (_ncol, (_idx, _lbl, _badge)) in enumerate(zip(_ncols, _nav_items)):
        with _ncol:
            if st.button(f"{_lbl}{_badge}", key=f"nav_{_ni}",
                         use_container_width=True,
                         type="primary" if _active == _idx else "secondary"):
                st.session_state.active_tab = _idx
                _ck = _tab_cache.get(_idx)
                if _ck:
                    st.session_state[_ck] = None
                st.rerun()

    st.markdown('<hr style="margin:0 0 4px;border-color:#E2E8F0;">', unsafe_allow_html=True)

    if _active == 0:
        _email = st.session_state.get("email", "")
        if _email:
            _dash_loaders = [
                ("inv_cache",  "Fetching invoices…",            lambda: [r.to_dict() for r in sap.refresh_invoices(_email)]),
                ("pend_cache", "Fetching pending invoices…",    lambda: [r.to_dict() for r in sap.get_pending(_email)]),
                ("disp_cache", "Fetching dispatched invoices…", lambda: [r.to_dict() for r in sap.get_dispatch_details(_email)]),
                ("comp_cache", "Fetching completed invoices…",  lambda: [r.to_dict() for r in sap.get_completed(_email)]),
                ("ret_cache",  "Fetching returned invoices…",   lambda: [r.to_dict() for r in sap.get_returned(_email)]),
                ("canc_cache", "Fetching cancelled invoices…",  lambda: [r.to_dict() for r in sap.get_cancelled(_email)]),
            ]
            _missing = [(k, msg, fn) for k, msg, fn in _dash_loaders if st.session_state.get(k) is None]
            if _missing:
                with st.spinner(f"Loading dashboard data…"):
                    for _ck, _msg, _fetcher in _missing:
                        try:
                            _rows = _fetcher()
                            st.session_state[_ck] = ensure_types(pd.DataFrame(_rows)) if _rows else pd.DataFrame()
                            if _ck == "inv_cache":
                                st.session_state.cache_ts = datetime.datetime.now()
                        except sap.SAPODataError as e:
                            st.warning(f"SAP: {e}")
                        except Exception as e:
                            st.warning(f"Could not load {_ck}: {e}")
        def _cn(cache):
            c = st.session_state.get(cache)
            return len(c) if c is not None and not (hasattr(c, "empty") and c.empty) else None
        render_dashboard(
            st.session_state.inv_cache if st.session_state.inv_cache is not None else pd.DataFrame(),
            read_only=read_only,
            sap_kpi=st.session_state.get("sap_kpi") or {},
            cache_counts={
                "pend": _cn("pend_cache"),
                "disp": _cn("disp_cache"),
                "comp": _cn("comp_cache"),
                "canc": _cn("canc_cache"),
                "ret":  _cn("ret_cache"),
            },
        )
    elif _active == 1:
        if st.session_state.pend_cache is None:
            _email = st.session_state.get("email", "")
            if _email:
                with st.spinner("Fetching pending invoices from SAP…"):
                    try:
                        _rows = [r.to_dict() for r in sap.get_pending(_email)]
                        st.session_state.pend_cache = _fill_depot(ensure_types(pd.DataFrame(_rows)) if _rows else pd.DataFrame())
                    except sap.SAPODataError as e:
                        st.error(f"SAP error: {e}")
                    except Exception as e:
                        st.error(f"Could not reach SAP: {e}")
        render_pending(st.session_state.pend_cache if st.session_state.pend_cache is not None else pd.DataFrame(), read_only=read_only, ctx=None if read_only else _ctx)
    elif _active == 2:
        if st.session_state.disp_cache is None:
            with st.spinner("Fetching dispatch records from SAP…"):
                try:
                    _rows = [r.to_dict() for r in sap.get_dispatch_details(st.session_state.email or "")]
                    st.session_state.disp_cache = _fill_depot(ensure_types(pd.DataFrame(_rows)) if _rows else pd.DataFrame())
                except sap.SAPODataError as e:
                    st.error(f"SAP error: {e}")
                except Exception as e:
                    st.error(f"Could not reach SAP: {e}")
        render_sap_dispatched(
            st.session_state.disp_cache if st.session_state.disp_cache is not None else pd.DataFrame(),
            ctx=None if read_only else _ctx,
        )
    elif _active == 3:
        if st.session_state.comp_cache is None:
            with st.spinner("Fetching completed invoices from SAP…"):
                try:
                    _rows = [r.to_dict() for r in sap.get_completed(st.session_state.email or "")]
                    st.session_state.comp_cache = _fill_depot(ensure_types(pd.DataFrame(_rows)) if _rows else pd.DataFrame())
                except sap.SAPODataError as e:
                    st.error(f"SAP error: {e}")
                except Exception as e:
                    st.error(f"Could not reach SAP: {e}")
        render_completed(
            st.session_state.comp_cache if st.session_state.comp_cache is not None else pd.DataFrame(),
            pod_store=st.session_state.get("pod_store", {}), read_only=read_only, ctx=None if read_only else _ctx, pre_filtered=True,
        )
    elif _active == 4:
        if st.session_state.ret_cache is None:
            with st.spinner("Fetching returned invoices from SAP…"):
                try:
                    _rows = [r.to_dict() for r in sap.get_returned(st.session_state.email or "")]
                    st.session_state.ret_cache = _fill_depot(ensure_types(pd.DataFrame(_rows)) if _rows else pd.DataFrame())
                except sap.SAPODataError as e:
                    st.error(f"SAP error: {e}")
                except Exception as e:
                    st.error(f"Could not reach SAP: {e}")
        render_returned(
            st.session_state.ret_cache if st.session_state.ret_cache is not None else pd.DataFrame(),
            read_only=read_only, ctx=None if read_only else _ctx, pre_filtered=True,
        )
    elif _active == 5:
        if st.session_state.canc_cache is None:
            with st.spinner("Fetching cancelled invoices from SAP…"):
                try:
                    _rows = [r.to_dict() for r in sap.get_cancelled(st.session_state.email or "")]
                    st.session_state.canc_cache = _fill_depot(ensure_types(pd.DataFrame(_rows)) if _rows else pd.DataFrame())
                except sap.SAPODataError as e:
                    st.error(f"SAP error: {e}")
                except Exception as e:
                    st.error(f"Could not reach SAP: {e}")
        render_cancelled(
            st.session_state.canc_cache if st.session_state.canc_cache is not None else pd.DataFrame(),
            read_only=read_only, ctx=None if read_only else _ctx, pre_filtered=True,
        )
    elif _active == 6:
        _rpt_type = st.session_state.get("rpt_active", "all")
        _email    = st.session_state.email or ""
        if _email:
            _cache_fetchers = {
                "pend_cache": ("Fetching pending invoices…",    lambda: [r.to_dict() for r in sap.get_pending(_email)]),
                "disp_cache": ("Fetching dispatched invoices…", lambda: [r.to_dict() for r in sap.get_dispatch_details(_email)]),
                "comp_cache": ("Fetching completed invoices…",  lambda: [r.to_dict() for r in sap.get_completed(_email)]),
                "ret_cache":  ("Fetching returned invoices…",   lambda: [r.to_dict() for r in sap.get_returned(_email)]),
                "canc_cache": ("Fetching cancelled invoices…",  lambda: [r.to_dict() for r in sap.get_cancelled(_email)]),
            }
            _type_to_caches = {
                "all":        list(_cache_fetchers.keys()),
                "pending":    ["pend_cache"],
                "dispatched": ["disp_cache"],
                "completed":  ["comp_cache"],
                "returned":   ["ret_cache"],
                "cancelled":  ["canc_cache"],
            }
            for _ck in _type_to_caches.get(_rpt_type, []):
                if st.session_state.get(_ck) is None:
                    _msg, _fetcher = _cache_fetchers[_ck]
                    with st.spinner(_msg):
                        try:
                            _rows = _fetcher()
                            st.session_state[_ck] = _fill_depot(ensure_types(pd.DataFrame(_rows)) if _rows else pd.DataFrame())
                        except sap.SAPODataError as e:
                            st.error(f"SAP error: {e}")
                        except Exception as e:
                            st.error(f"Could not reach SAP: {e}")
        render_reports(df, depot_no=st.session_state.get("depot_number", "depot"), read_only=read_only, ctx=None if read_only else _ctx)

    st.markdown("""<script>
(function(){
  /* ── Real-time search: blur to trigger Streamlit's native commit ── */
  function _rts(){
    var d=window.parent.document;
    ['[class*="st-key-ps"] input','[class*="st-key-sap_disp_srch"] input',
     '[class*="st-key-cs"] input','[class*="st-key-ret_srch"] input',
     '[class*="st-key-can_srch"] input','[class*="st-key-rpt_srch"] input'].forEach(function(sel){
      d.querySelectorAll(sel).forEach(function(el){
        if(el._rtSrch)return; el._rtSrch=true;
        var _t;
        el.addEventListener('input',function(){
          clearTimeout(_t);
          _t=setTimeout(function(){ if(el.isConnected)el.blur(); },350);
        });
      });
    });
  }
  _rts();
  if(window.parent._dpSrchObs){window.parent._dpSrchObs.disconnect();delete window.parent._dpSrchObs;}
  window.parent._dpSrchObs=new MutationObserver(_rts);
  window.parent._dpSrchObs.observe(window.parent.document.body,{childList:true,subtree:true});
}})();
</script>""", unsafe_allow_html=True)

    st.markdown(
        "<style>"
        ".emami-footer{position:fixed;bottom:0;left:0;right:0;z-index:800;"
        "background:#ffffff;border-top:2px solid #E2E8F0;"
        "padding:8px 24px;display:flex;align-items:center;justify-content:center;gap:10px;"
        "box-shadow:0 -2px 8px rgba(0,0,0,.06);}"
        ".emami-footer img{height:22px;width:auto;object-fit:contain;}"
        ".emami-footer span{font-size:12px;font-weight:600;color:#1E3A7B;letter-spacing:.02em;}"
        ".emami-footer small{font-size:11px;font-weight:500;color:#475569;}"
        "/* Push content above fixed footer */"
        ".block-container{padding-bottom:56px!important;}"
        "</style>"
        f'<div class="emami-footer">'
        f'<img src="data:image/jpeg;base64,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AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA//2gAMAwEAAgADAAAAIfPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPOukvGskMPtvVfvPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPrDzf8gO6E+Ci/PPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPsEJNCXC91G6kFQKxEGUNvPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPNILLita02K6kHQK1grNyPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPOdnBf/PPCdi7Nl03Q2XQnw5KUPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPKDMxvKAEN2NmyeCaPgQR/wAD8ubTzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz4PP4D6gMMPRC6ddZcoRfjEZygniBzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzyMmlexSBMMdP1dqi+yrwQU3GEycyFzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzoOTSrZQAPvKpKjaVMgzxnI77AZ/GJTzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzyTiaTQBQpcFbq1dcjg7zxLAyDOVnEXHzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz7gCW2fgiqlcILH4qvw7z3rPI/K9PcTlrTzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzziZpBiTZtYLUQhUJkLzzzyWfk2VG1ZUICHzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzyh2ii1LVPs9604w4zzzz7rRplSbZR54a2/zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzuGvd5I4TzzzzzzzzzyImtZWYou+XJ3vVzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzTx8MTw2xzzzz7zzj7bgoCpW4IBYlsTEZtbzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzvrR3zzzzzzzzLr9xlCAT+AKX4rRJidiExXzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz1zzzzzzz7qkYzbfrPDKwMr3xTe2YjZvD7fzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzyzzzzzqDd7uFbZWMY4wqXG776y7UtGwrMZfzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzyd+EA8Z3dZU5YHS/wC+++8HA67tR3OP9888888888888888888888888888888888888888888888888+1lrawx4/P0ZW888888+6MPI6e/+JCk2888888888888888888888888888888888888888888888888stjooAFhl848888884/YJvT+GJ099sIc888888888888888888888888888888888888888888888888UHfj9bK8884w48FMC/nllYIk+aDDazV8888888888888888888888888888888888888888888888888OMS3Y2V888qplXlXE7rJYkb++uAABBf888888888888888888888888888888888888888888888888s0+rWql1+iDaE4Hf3n7SuQH84jfCCDG+8888888888888888888888888888888888888888888888888X5gdhb8uOCkQoh0BB88U8844ad/BD/+888888888888888888888888888888888888888888888888864AoXaDRsL1974JkpQRBtCN0rB/8W+88888888888888888888888888888888888888888888888888sHXi+aOATlL2ycoAIZguF30Z9JX9O8888888888888888888888888888888888888888888888888888sNOj2JqoavyAgeEpSw7UWMsV9H7U88888888888888888888888888888888888888888888888888888EHLnyefNAsabekqyBQzJ6uD70U888888888888888888888888888888888888888888888888888888ed9ACbj3scGcuHKqQUfkVaqPk8888888888888888888888888888888888888888888888888888888889mksQKyQ5P6UkaL2B1Iv9U88888888888888888888888888888888888888888888888888888888888sJPAw7uE1/vXhoM2uot88888888888888888zyR888888888888888888888888888888888888888888sEAZtBSco7dtQCDCs888888888888888888F8K/8AfPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPHPDD7f7XTPr3LPPPPPPPPPPPPPPPPPPo7RvqHbvvPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPGUNPHvOPPPPPPPPPPPPPPPPPPPPPPPPPvPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPqzexujvPPPPPPPPPPPPPPPPPPPOttOMPvPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPPK8G9OPvPPPPPPPPPPPPPPPPPOswfLDzs+/PPvNPOvPPPPNNPONPPPPOMPPMNPvPPNvPsPPNPPPOfvPPvLAvsDPvPPPPPPPPPPPPPPPPPJXdO9wdvOd7GvqRHiXF8d5fPWMNvPtBrrVQ5a/vF2vMirnbhOMVrROG2Okcot/PPPPPPPPPPPPPPPPPPO3vGPqgceO7K/H2uJ9fOPMpmvB3PLOPAMo2fPU/gvPDfonPjvWQHObHFfAvKl/PPPPPPPPPPPPPPPPPPNNPCPvqmHvPKf+FPKDPHnVvmPvDPKfJUvvpfPH/IPPM9POVPOnvrI/OQvAPf1vPPPPPPPPPPPPPPPPPPjfPL6AwPPvPK/PXPPgfPGFva9vPtPLEMcs4fPKvgPONPPKPfPnfLKvPv8AwD39bzzzzzzzzzzzzzzzzzz6cbjzxc/7zzynwtzzz3z3Dzz9fzpazjR3yrLzyryDyxfzzzTz/wD88o88d8A9/W8888888888888888885ZcriE8+8888p8r888988c88/X8+eWv4Mgld88q8A88D888097/88o88d8A9/W888888888888888888/wDPKHvPPPl8pKfKfPPLfPNPPP1/Put/O7fvPvPKPAPPA/PPvveX/PKPPHfAPf1vPPPPPPPPPPPPPPPPPKdPaX/PPOCPHKfK/PPPfPFPPP1/PuF/O9fsM/PPdAPPA/PPPvLX/PKPPN/APP1vPPPPPPPPPPPPPPPPPKjdLHpbw5rsfK/AfPPP/PFvPPlPP+q9ucYFO0/LVoNPA/POPvKP/PKPPE/g/Kl/PPPPPPPPPPPPPPPPPPvgNlvL/uALPLvzPPPMvPX/ADzp33x6g78j/wBQv/uAHV+H88q3/wCtPPCv7dvivaF/PPPPPPPPPPPPPPPPPPPPPD3fXvPPPPPPPPPPPPPPPPPPPPPPPP8A/wA88888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888+++88888888+88888++c++888888888888888888888888888888888888888888888888888lCe08884x+308888rpC188884/V9b0+88z2rU888888888888888888888888888888888888888888dDjf+888oSJMc888qeXJsU+887gUrq+888A2w0888888888888888888888888888888888888888888szHfL++8oVhfU8+8ygeEuZ888rAUrq+888QuWu888888888888888888888888888888888888888888/qRoA888IVacW888a1qkZf888sg4Tu888+Kl/c888888888888888888888888888888888888888888dolST+88ocj2U888oKm9t8+88uuukI8888LU88888888888888888888888888888888888888888888sMtvOc888fcce888s8PfM8888s8tPe8888tc88888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888/9oADAMBAAIAAwAAABDzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzjDzzTzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzy4a0CY6s8IomkLzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzypVP8xuuS1UHvzzzzzzzzzzzzzzzzzzzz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f3yxYAMcIIBcHzzzzzzzzzzzzzzzzzypKgKEGKFodAJICBTwCsIsjyCCkNeJSA31ZGPkFb5ioLRTzaAEB7yjIFGYI8dInzzzzzzzzzzzzzzzzzzzxwxtAmZzzzwwwzzzzzzzzzzxzyzzxxx22zwxwzywwxzzzwxwxzzyxyxzwxzzzzzzzzzzzzzzzzzzzzzzzzygBzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzjzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzxzzzzzwhDDDzzzyLILxTzzzjDDLjzzzwIKTqIDzzyAAhTzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzyh/yZjzzwAohNzzzyhln4PzzzwA6EOwlbyA4V7zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzot00wxTyz+BPTzzyDa0RSALzxF4AAMJTyijaKTzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzyyPT+z4L7wS+11zz6gXODjKwzzwH4AAMJTyjgFBrzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzBR70wRzyTnkFbzyy8pZqGgDzwYqboEBTyqILxzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzywWgZaAJTwDacO3TzxwsIWWA7zxJUceFTzyiMDzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzxz6496xzwz0y5xxzzxy//AMMs88cM9duM88sfe88888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888888/8QAMxEAAgEDAgQFBAEDBAMAAAAAAAECAwQRITEFEBJBIDIzUFETFCJAIxUwQgZgcZBSYXD/2gAIAQIBAT8A/wCqFsyN42FryyjqwKaMrnkyv9iNsnUhBZkytxWhT2ZV4/8A+KJ8Zry1iS4ncvdn39Z9yN/W+SPEKy1TKfFqy8xDi/yilfU5icZar/YGXkwZK15TpL8mXPHJN9NNFa7qVXmTJPO/gQtxMiyLE32KdzKHco8RzpIhVjPZ8n74ypUjTj1SL7jfT+NIqV5VdZPIn28ORMTE8oiRFpuJxaEkyFWcPKULzqwmJp+9IzkurynbxzJl5xKpcSwnhEvg2MsyzOgnyyIWpEhuUIddXBd2GIZiJ9hIixabFC6cNJEKsZrK96vb2nbQeupd3c68m5M2JJLbw9jPJMixMjo8nDo9VXJUXVHpK1L6VRpiERRoylV6WUqvWveL27jbw6mXVxKtLqbH4MmTJkyZ5Ji1FLDOFUcy6+XEofmmIQmJCSKNRxISUln3atVVOOWX9zKvNp7ElphGBoxyXNCehk3EQKFN1XhFnR+lSUTucSh/H1CYmIXJFGr0sUk/dHocSuZS/CLGs6jWBxGhrxpiEinGU5dKOGWHT+c1rz4h6PJCEJiYnqUKnb3S7rfTplSTk8jhpglEnEa1GPlkzzWRZKNGdWWIo4fwroxOpuLC0XPiMsUhMTExMTEzKKc3GRTn1xz7ne1Op4HHuSiSiSiVI4GjBg6TGNeWGUrapN6RZZ8DlNp1NEW9jSoLEULwcVq6dIhMTExMTE8GcltVx+PuOCrPpRWXUxw0HElElAqQROA4/J0Z2IW9ST0i2U+GXM9olDgVRvMyjwOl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" alt="Emami" />'
        f'<span>Emami Group</span>'
        f'<small>·</small>'
        f'<small>Dispatch Intelligence System</small>'
        f'<small>·</small>'
        f'<small>© 2026</small>'
        f'</div>',
        unsafe_allow_html=True)


main()


_GHOST_JS = (
    "<script>\n"
    "(function() {\n"
    "  \"use strict\";\n"
    "\n"
    "  var TRANSPARENT = \"display:none!important;width:0!important;height:0!important;overflow:hidden!important;padding:0!important;margin:0!important;border:none!important;\";\n"
    "\n"
    "  /* ── FIX 1: Force all baseweb portal dropdowns to white / light ── */\n"
    "  function fixDropdownPortals() {\n"
    "    // Baseweb renders popovers as direct children of <body>\n"
    "    // They often have inline style with dark background from Streamlit's theme\n"
    "    document.querySelectorAll('[data-baseweb=\"popover\"]').forEach(function(el) {\n"
    "      el.style.setProperty('background', '#ffffff', 'important');\n"
    "      el.style.setProperty('color', '#111827', 'important');\n"
    "      el.style.setProperty('color-scheme', 'light', 'important');\n"
    "      // Walk all children and force white bg\n"
    "      el.querySelectorAll('*').forEach(function(child) {\n"
    "        var bg = window.getComputedStyle(child).backgroundColor;\n"
    "        // Replace any dark (rgb close to 0,0,0) backgrounds\n"
    "        if (bg && bg !== 'transparent' && bg !== 'rgba(0, 0, 0, 0)') {\n"
    "          var m = bg.match(/rgba?[(]([0-9]+)[,][ ]*([0-9]+)[,][ ]*([0-9]+)/);\n"
    "          if (m) {\n"
    "            var r=+m[1], g=+m[2], b=+m[3];\n"
    "            var brightness = (r*299 + g*587 + b*114) / 1000;\n"
    "            if (brightness < 80) { // dark bg detected\n"
    "              child.style.setProperty('background', 'transparent', 'important');\n"
    "              child.style.setProperty('color', '#111827', 'important');\n"
    "            }\n"
    "          }\n"
    "        }\n"
    "      });\n"
    "    });\n"
    "\n"
    "    // Hide dark arrow SVGs inside dropdown options\n"
    "    document.querySelectorAll('[data-baseweb=\"menu\"] li svg, [role=\"option\"] svg').forEach(function(svg) {\n"
    "      svg.style.setProperty('display', 'none', 'important');\n"
    "    });\n"
    "    // Force ALL option children transparent\n"
    "    document.querySelectorAll('[role=\"option\"] > div, [role=\"option\"] > span').forEach(function(el) {\n"
    "      el.style.setProperty('background', 'transparent', 'important');\n"
    "      el.style.setProperty('color', 'inherit', 'important');\n"
    "    });\n"
    "    // Force menu list items\n"
    "    document.querySelectorAll('[data-baseweb=\"menu\"] li, [role=\"option\"]').forEach(function(li) {\n"
    "      li.style.setProperty('background', '#ffffff', 'important');\n"
    "      li.style.setProperty('color', '#111827', 'important');\n"
    "    });\n"
    "\n"
    "    // Force the outer portal wrapper divs that baseweb appends to body\n"
    "    Array.from(document.body.children).forEach(function(el) {\n"
    "      if (el.tagName === 'DIV' && !el.id && !el.dataset.testid) {\n"
    "        var hasPopover = el.querySelector('[data-baseweb=\"popover\"]');\n"
    "        if (hasPopover) {\n"
    "          el.style.setProperty('color-scheme', 'light', 'important');\n"
    "        }\n"
    "      }\n"
    "    });\n"
    "  }\n"
    "\n"
    "  /* ── FIX: Style POD + Dispatch action buttons by text content ── */\n"
    "  // ── Persistent <style> tag in <head> — survives React re-renders ──\n"
    "  (function injectBtnStyles() {\n"
    "    if (document.getElementById('emami-btn-styles')) return;\n"
    "    var s = document.createElement('style');\n"
    "    s.id = 'emami-btn-styles';\n"
    "    s.innerHTML = '"
    "      [data-emami-btn=upload] button {"
    "        background:#EEF3FF!important;border:1.5px solid #C7D7FD!important;"
    "        color:#1E3A7B!important;font-size:11px!important;font-weight:700!important;"
    "        border-radius:6px!important;height:32px!important;padding:0 10px!important;"
    "        white-space:nowrap!important;width:100%!important;}"
    "      [data-emami-btn=upload] button:hover {"
    "        background:#1E3A7B!important;color:#fff!important;border-color:#1E3A7B!important;}"
    "      [data-emami-btn=view] button {"
    "        background:#F0FDF4!important;border:1.5px solid #BBF7D0!important;"
    "        color:#15803D!important;font-size:11px!important;font-weight:700!important;"
    "        border-radius:6px!important;height:32px!important;padding:0 10px!important;"
    "        white-space:nowrap!important;width:100%!important;}"
    "      [data-emami-btn=view] button:hover {"
    "        background:#16A34A!important;color:#fff!important;border-color:#16A34A!important;}"
    "      [data-emami-btn=reup] button {"
    "        background:#FFFBEB!important;border:1.5px solid #FDE68A!important;"
    "        color:#92400E!important;font-size:11px!important;font-weight:700!important;"
    "        border-radius:6px!important;height:32px!important;padding:0 10px!important;"
    "        white-space:nowrap!important;width:100%!important;}"
    "      [data-emami-btn=reup] button:hover {"
    "        background:#D97706!important;color:#fff!important;border-color:#D97706!important;}"
    "      [data-emami-btn=deliver] button {"
    "        background:#F0FDF4!important;border:1.5px solid #BBF7D0!important;"
    "        color:#15803D!important;font-size:11px!important;font-weight:700!important;"
    "        border-radius:6px!important;height:32px!important;padding:0 6px!important;"
    "        white-space:nowrap!important;width:100%!important;}"
    "      [data-emami-btn=deliver] button:hover {"
    "        background:#16A34A!important;color:#fff!important;border-color:#16A34A!important;}"
    "      [data-emami-btn=return] button {"
    "        background:#FFFBEB!important;border:1.5px solid #FDE68A!important;"
    "        color:#92400E!important;font-size:11px!important;font-weight:700!important;"
    "        border-radius:6px!important;height:32px!important;padding:0 6px!important;"
    "        white-space:nowrap!important;width:100%!important;}"
    "      [data-emami-btn=return] button:hover {"
    "        background:#D97706!important;color:#fff!important;border-color:#D97706!important;}"
    "      [data-emami-btn=cancel] button {"
    "        background:#FEF2F2!important;border:1.5px solid #FECACA!important;"
    "        color:#B91C1C!important;font-size:11px!important;font-weight:700!important;"
    "        border-radius:6px!important;height:32px!important;padding:0 6px!important;"
    "        white-space:nowrap!important;width:100%!important;}"
    "      [data-emami-btn=cancel] button:hover {"
    "        background:#DC2626!important;color:#fff!important;border-color:#DC2626!important;}';\n"
    "    document.head.appendChild(s);\n"
    "  })();\n"
    "\n"
    "  // text → style key map\n"
    "  var BTN_MAP = [\n"
    "    ['\\uD83D\\uDCE4', 'upload'],\n"
    "    ['\\uD83D\\uDC41', 'view'  ],\n"
    "    ['\\u2B07',         'view'  ],\n"
    "    ['\\uD83D\\uDD04', 'reup'  ],\n"
    "    ['\\u2705',         'deliver'],\n"
    "    ['\\u21A9',         'return' ],\n"
    "    ['\\u2715',         'cancel' ],\n"
    "  ];\n"
    "\n"
    "  function styleActionButtons() {\n"
    "    var btns = document.querySelectorAll('[data-testid=\"stButton\"] button, [data-testid=\"baseButton-secondary\"], [data-testid=\"baseButton-primary\"]');\n"
    "    btns.forEach(function(btn) {\n"
    "      var txt = (btn.innerText || '').trim();\n"
    "      if (!txt) return;\n"
    "      var firstChar = txt.charAt(0);\n"
    "      var matched = null;\n"
    "      for (var j=0; j<BTN_MAP.length; j++) {\n"
    "        if (firstChar === BTN_MAP[j][0] || txt.indexOf(BTN_MAP[j][0]) === 0) {\n"
    "          matched = BTN_MAP[j][1]; break;\n"
    "        }\n"
    "      }\n"
    "      if (!matched) return;\n"
    "      // Walk up to find a container div and tag it\n"
    "      var el = btn;\n"
    "      for (var k=0; k<6; k++) {\n"
    "        if (!el.parentElement) break;\n"
    "        el = el.parentElement;\n"
    "        if (el.tagName === 'DIV' && (el.getAttribute('data-testid')||'').startsWith('st')) {\n"
    "          el.setAttribute('data-emami-btn', matched);\n"
    "          break;\n"
    "        }\n"
    "      }\n"
    "    });\n"
    "  }\n"
    "\n"
    "  function nukeGhostBoxes() {\n"
    "    fixDropdownPortals();\n"
    "    styleActionButtons();\n"
    "\n"
    "    // 1. Kill empty next-siblings after known widget containers\n"
    "    var widgets = document.querySelectorAll(\n"
    "      '[data-testid=\"stSelectbox\"],[data-testid=\"stTextInput\"],' +\n"
    "      '[data-testid=\"stDateInput\"],[data-testid=\"stNumberInput\"]'\n"
    "    );\n"
    "    widgets.forEach(function(w) {\n"
    "      var s = w.nextElementSibling;\n"
    "      while (s) {\n"
    "        if (!s.dataset.testid && !s.dataset.baseweb &&\n"
    "            s.children.length === 0 && s.textContent.trim() === \"\") {\n"
    "          s.style.cssText = TRANSPARENT;\n"
    "        }\n"
    "        s = s.nextElementSibling;\n"
    "      }\n"
    "    });\n"
    "\n"
    "    // 2. Kill all divs that are empty AND have a white/light background\n"
    "    //    but are NOT known structural containers\n"
    "    var allDivs = document.querySelectorAll(\n"
    "      '[data-testid=\"element-container\"] > div:empty,' +\n"
    "      '[data-testid=\"stVerticalBlock\"] > div > div > div:empty'\n"
    "    );\n"
    "    allDivs.forEach(function(el) {\n"
    "      var style = window.getComputedStyle(el);\n"
    "      var bg    = style.backgroundColor;\n"
    "      // If background is white/near-white and element has no purpose\n"
    "      if (bg && (bg === \"rgb(255, 255, 255)\" || bg === \"rgba(255, 255, 255, 1)\")) {\n"
    "        if (!el.dataset.testid && !el.dataset.baseweb && el.children.length === 0) {\n"
    "          el.style.cssText = TRANSPARENT;\n"
    "        }\n"
    "      }\n"
    "    });\n"
    "\n"
    "    // 3. Force all stWidgetLabel children with no real content to hidden\n"
    "    var labels = document.querySelectorAll('[data-testid=\"stWidgetLabel\"]');\n"
    "    labels.forEach(function(lbl) {\n"
    "      var hasText = lbl.textContent.trim() !== \"\";\n"
    "      var hasVis  = lbl.querySelector('[data-testid=\"stMarkdownContainer\"]');\n"
    "      if (!hasText && !hasVis) {\n"
    "        lbl.style.cssText = \"display:none!important;height:0!important;min-height:0!important;margin:0!important;padding:0!important;\";\n"
    "      }\n"
    "    });\n"
    "  }\n"
    "\n"
    "  // Run at multiple intervals to catch late renders\n"
    "  [50, 150, 300, 600, 1000, 2000, 3500].forEach(function(ms) {\n"
    "    setTimeout(nukeGhostBoxes, ms);\n"
    "  });\n"
    "\n"
    "  // Watch DOM for Streamlit re-renders AND dropdown opens\n"
    "  var observer = new MutationObserver(function(mutations) {\n"
    "    var relevant = mutations.some(function(m) {\n"
    "      return m.type === \"childList\" && m.addedNodes.length > 0;\n"
    "    });\n"
    "    if (relevant) {\n"
    "      // Check if a popover/dropdown was just added (immediate fix)\n"
    "      mutations.forEach(function(m) {\n"
    "        m.addedNodes.forEach(function(node) {\n"
    "          if (node.nodeType === 1) {\n"
    "            if (node.querySelector && node.querySelector('[data-baseweb=\"popover\"]')) {\n"
    "              setTimeout(fixDropdownPortals, 0);\n"
    "              setTimeout(fixDropdownPortals, 30);\n"
    "              setTimeout(fixDropdownPortals, 80);\n"
    "            }\n"
    "          }\n"
    "        });\n"
    "      });\n"
    "      setTimeout(nukeGhostBoxes, 80);\n"
    "    }\n"
    "  });\n"
    "\n"
    "  observer.observe(document.body, {childList: true, subtree: true});\n"
    "\n"
    "  // Also run fixDropdownPortals on every click (dropdowns open on click)\n"
    "  document.addEventListener('mousedown', function() {\n"
    "    setTimeout(fixDropdownPortals, 50);\n"
    "    setTimeout(fixDropdownPortals, 150);\n"
    "  }, true);\n"
    "\n"
    "}());\n"
    "</script>"
)
st.markdown(_GHOST_JS, unsafe_allow_html=True)

