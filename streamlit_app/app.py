"""EMAMI DISPATCH INTELLIGENCE SYSTEM"""
import sys, pathlib
_APP_DIR = str(pathlib.Path(__file__).parent.resolve())
if _APP_DIR not in sys.path:
    sys.path.insert(0, _APP_DIR)
import streamlit as st
import datetime
import sap

st.set_page_config(
    page_title="Emami Dispatch Intelligence System",
    page_icon="📦", layout="wide",
    initial_sidebar_state="collapsed",
)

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

for k, v in {
    "gw_page": "gateway", "page": "login",
    "depot_number": None, "depot_name": None, "email": None, "name": None,
    "inv_cache": None, "cache_ts": None, "msg": None,
    "read_only": False, "sap_kpi": {}, "depots": [],
}.items():
    if k not in st.session_state:
        st.session_state[k] = v

def footer_bar():
    st.markdown('<div class="emami-footer"><span>Emami Group</span><small>·</small><small>Dispatch Intelligence System</small><small>·</small><small>© 2026</small></div>', unsafe_allow_html=True)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');
*{box-sizing:border-box}
html,body,.stApp{background:#F0F2F5!important;color:#1a1f36!important;
  font-family:'Inter',-apple-system,sans-serif!important;-webkit-font-smoothing:antialiased!important}
#MainMenu,footer,header,.stDeployButton,.stDecoration,[data-testid="stToolbar"]{display:none!important}
section[data-testid="stSidebar"]{display:none!important}
.block-container{padding:0!important;max-width:100%!important}
[data-testid="stVerticalBlock"]>div{gap:0!important}
[data-testid="column"]{padding:0!important}
input{background:#fff!important;background-color:#fff!important;
  color:#1a1f36!important;-webkit-text-fill-color:#1a1f36!important;
  border:1.5px solid #E2E8F0!important;border-radius:8px!important;
  font-size:14px!important;font-family:'Inter',sans-serif!important;padding:10px 14px!important}
input:focus{outline:none!important}
input::placeholder{color:#9CA3AF!important;-webkit-text-fill-color:#9CA3AF!important}
[data-baseweb="input"],[data-baseweb="base-input"],
.stTextInput>div>div,.stTextInput>div{background:#fff!important;border:none!important;box-shadow:none!important}
.stTextInput>div>div>input{background:#fff!important;background-color:#fff!important;
  color:#1a1f36!important;-webkit-text-fill-color:#1a1f36!important;
  border:1.5px solid #E2E8F0!important;border-radius:8px!important;
  font-size:14px!important;padding:10px 14px!important}
.stTextInput label{color:#374151!important;font-size:13px!important;font-weight:600!important;
  text-transform:none!important;letter-spacing:0!important;margin-bottom:4px!important}
.stTextInput{margin-bottom:4px!important}
.stSelectbox>div>div,[data-baseweb="select"]>div{background:#fff!important;
  border:1.5px solid #E2E8F0!important;border-radius:8px!important;color:#1a1f36!important}
[data-baseweb="select"] *{color:#1a1f36!important;background-color:transparent!important}
[data-baseweb="popover"],[data-baseweb="menu"]{background:#fff!important;
  border:1px solid #E2E8F0!important;border-radius:10px!important;box-shadow:0 8px 24px rgba(0,0,0,.1)!important}
[data-baseweb="menu"] li{color:#1a1f36!important;background:#fff!important;font-size:13px!important}
[data-baseweb="menu"] li:hover{background:#E6F7F7!important}
.stSelectbox label,.stDateInput label{color:#374151!important;font-size:13px!important;
  font-weight:600!important;text-transform:none!important}
.stDateInput>div>div>input{background:#fff!important;background-color:#fff!important;
  color:#1a1f36!important;-webkit-text-fill-color:#1a1f36!important;
  border:1.5px solid #E2E8F0!important;border-radius:8px!important}
.stDateInput>div{background:#fff!important}
[data-baseweb="calendar"]{background:#fff!important;border:1px solid #E2E8F0!important;
  border-radius:12px!important;box-shadow:0 8px 24px rgba(0,0,0,.12)!important}
[data-baseweb="calendar"] *{color:#1a1f36!important;background-color:transparent!important}
[data-baseweb="calendar"] button{background:#fff!important;color:#1a1f36!important;border:none!important}
[data-baseweb="calendar"] button:hover{background:#E6F7F7!important}
[data-baseweb="calendar"] [aria-selected="true"]{background:#1a7a7a!important;border-radius:5px!important}
[data-baseweb="calendar"] [aria-selected="true"] *{color:#fff!important}
[data-baseweb="checkbox"] span{background:#fff!important;border:1.5px solid #CBD5E1!important;border-radius:4px!important}
[data-baseweb="checkbox"] input:checked+span{background:#1a7a7a!important;border-color:#1a7a7a!important}
.stCheckbox label{color:#374151!important;font-size:13px!important}
.stButton>button{background:#fff!important;border:1.5px solid #E2E8F0!important;
  border-radius:8px!important;color:#374151!important;font-family:'Inter',sans-serif!important;
  font-size:13px!important;font-weight:600!important;padding:10px 18px!important;
  transition:all .15s!important;width:100%!important}
.stButton>button:hover{background:#F8FAFC!important;border-color:#CBD5E1!important}
.stFormSubmitButton>button,.stDownloadButton>button{background:#1a7a7a!important;
  border:none!important;color:#fff!important;border-radius:8px!important;font-weight:700!important}
[data-testid="stFileUploader"],[data-testid="stFileUploadDropzone"]{
  background:#fff!important;border:2px dashed #CBD5E1!important;border-radius:12px!important}
[data-testid="stFileUploader"] *{color:#6B7280!important}
[data-testid="stFileUploader"] button{background:#1a7a7a!important;color:#fff!important;
  border:none!important;border-radius:7px!important}
.stTabs [data-baseweb="tab-list"]{background:transparent!important;
  border-bottom:2px solid #E2E8F0!important;gap:0!important}
.stTabs [data-baseweb="tab"]{background:transparent!important;
  border-bottom:2.5px solid transparent!important;margin-bottom:-2px!important;
  color:#9CA3AF!important;font-size:11px!important;font-weight:700!important;
  padding:11px 22px!important;text-transform:uppercase!important;letter-spacing:.07em!important}
.stTabs [aria-selected="true"]{color:#1a7a7a!important;border-bottom-color:#1a7a7a!important}
.stSuccess{background:#F0FDF9!important;border:1px solid #6EE7D1!important;color:#065F46!important;border-radius:8px!important;padding:10px 14px!important;font-size:13px!important}
.stError{background:#FEE2E2!important;border:2px solid #EF4444!important;border-left:4px solid #DC2626!important;color:#991B1B!important;border-radius:8px!important;padding:11px 14px!important;font-size:13px!important;font-weight:600!important;box-shadow:0 2px 10px rgba(220,38,38,.12)!important}
.stInfo{background:#EFF6FF!important;border:1px solid #BFDBFE!important;color:#1D4ED8!important;border-radius:8px!important;padding:10px 14px!important;font-size:13px!important}
.stWarning{background:#FFFBEB!important;border:1px solid #FDE68A!important;color:#92400E!important;border-radius:8px!important;padding:10px 14px!important;font-size:13px!important}
[data-testid="metric-container"]{background:#fff!important;border:1px solid #E2E8F0!important;
  border-radius:12px!important;padding:18px!important;box-shadow:0 1px 3px rgba(0,0,0,.06)!important}
[data-testid="metric-container"] label{color:#6B7280!important;font-size:11px!important;
  font-weight:600!important;text-transform:uppercase!important;letter-spacing:.07em!important}
[data-testid="metric-container"] [data-testid="stMetricValue"]{color:#1a1f36!important;
  font-size:26px!important;font-weight:700!important}
[data-testid="stDataFrame"]{border:1px solid #E2E8F0!important;border-radius:12px!important;overflow:hidden!important}
[data-testid="stDataFrame"] *{background:#fff!important;color:#1a1f36!important}
[data-testid="stDataFrame"] th{background:#F8FAFC!important;color:#1a7a7a!important;
  font-weight:700!important;font-size:11px!important;text-transform:uppercase!important}
[data-testid="stExpander"]{background:#fff!important;border:1px solid #E2E8F0!important;border-radius:12px!important}
[data-testid="stExpander"] summary{color:#1a1f36!important;font-size:13px!important;font-weight:600!important}
[data-testid="stForm"]{border:none!important;padding:0!important;background:transparent!important}
hr{border:none!important;border-top:1px solid #E2E8F0!important;margin:14px 0!important}
::-webkit-scrollbar{width:5px;height:5px}
::-webkit-scrollbar-track{background:#F1F5F9}
::-webkit-scrollbar-thumb{background:#CBD5E1;border-radius:10px}
/* ── Footer ─────────────────────────────────────────────────────────────────── */
.emami-footer{position:fixed;bottom:0;left:0;right:0;z-index:800;
  background:#fff;border-top:2px solid #E2E8F0;padding:8px 24px;
  display:flex;align-items:center;justify-content:center;gap:10px;
  box-shadow:0 -2px 8px rgba(0,0,0,.06);}
.emami-footer span{font-size:12px;font-weight:600;color:#1E3A7B;}
.emami-footer small{font-size:11px;font-weight:500;color:#475569;}
.block-container{padding-bottom:52px!important;}
/* ── Mobile Block (<768px) ─────────────────────────────────────────────────── */
@media (max-width: 767px) {
  .mobile-warn { display: flex !important; }
}
@media (min-width: 768px) {
  .mobile-warn { display: none !important; }
}
.mobile-warn {
  display: none;
  position: fixed; inset: 0; z-index: 9999;
  background: #F0F2F5;
  align-items: center; justify-content: center;
  flex-direction: column; text-align: center; padding: 32px;
}
.mobile-warn-box {
  background: #fff; border: 1px solid #BFDBFE;
  border-radius: 16px; padding: 32px 28px; max-width: 360px;
  box-shadow: 0 4px 24px rgba(30,64,175,.12);
}
</style>""", unsafe_allow_html=True)

DEPOT_GRAD = "linear-gradient(150deg,#1a8a8a 0%,#0d5252 100%)"

def _auth_css(grad, sys_color):
    now = datetime.datetime.now().strftime("%d %b %Y")
    focus_shadow = "rgba(26,122,122,.12)" if sys_color == "#1a7a7a" else "rgba(30,58,123,.12)"
    btn_hover = "#145f5f" if sys_color == "#1a7a7a" else "#152d62"
    _lm = _LOGO_MIME or "image/jpeg"
    _logo_nav = (f'<img src="data:{_lm};base64,{_LOGO_B64}" style="height:38px;width:auto;object-fit:contain;" alt="Emami">'
                 if _LOGO_B64 else
                 '<span style="font-size:20px;font-weight:800;color:#1E3A7B;letter-spacing:-.5px;font-style:italic;">emami</span>'
                 '<span style="font-size:12px;font-weight:800;color:#1a7a7a;letter-spacing:.07em;text-transform:uppercase;margin-left:4px;">LIMITED</span>')
    return f"""
<style>
.nav-bar{{position:fixed!important;top:0!important;left:0!important;
  width:100vw!important;z-index:9999!important;box-shadow:0 1px 8px rgba(0,0,0,.07)!important}}
.nav-white{{background:#fff;height:52px;padding:0 28px;
  display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid #E8ECF4}}
.nav-sys{{background:{sys_color};height:32px;padding:0 28px;
  display:flex;align-items:center;justify-content:space-between}}
.auth-left{{position:fixed!important;top:84px!important;left:0!important;
  width:54%!important;height:calc(100vh - 84px)!important;background:{grad};
  display:flex;flex-direction:column;justify-content:center;
  padding:56px 64px;z-index:100;overflow:hidden}}
.auth-left::after{{content:'';position:absolute;bottom:-100px;right:-100px;
  width:360px;height:360px;border-radius:50%;
  background:rgba(255,255,255,.04);pointer-events:none;}}
section.main{{margin-left:54%!important;padding-top:84px!important;
  background:#F8FAFC!important;height:100vh!important;overflow:hidden!important}}
section.main .block-container{{max-width:420px!important;margin:0 auto!important;
  padding:0 32px!important;height:calc(100vh - 84px)!important;
  display:flex!important;flex-direction:column!important;
  justify-content:center!important;overflow:hidden!important}}
[data-testid="stVerticalBlock"]>div{{gap:6px!important}}
.stTextInput{{margin-bottom:0!important}}
.stTextInput label{{margin-bottom:4px!important;font-size:11px!important;font-weight:700!important;
  color:#64748B!important;text-transform:uppercase!important;letter-spacing:.08em!important}}
.stTextInput>div>div>input{{padding:11px 14px!important;font-size:14px!important;
  background:#fff!important;background-color:#fff!important;
  border:1.5px solid #E2E8F0!important;border-radius:8px!important;
  color:#0F172A!important;-webkit-text-fill-color:#0F172A!important;
  transition:border-color .15s,box-shadow .15s!important;
  box-shadow:0 1px 2px rgba(0,0,0,.04)!important}}
.stTextInput>div>div,[data-baseweb="base-input"]{{
  background:#fff!important;background-color:#fff!important;border:none!important;box-shadow:none!important}}
.stTextInput>div>div>input:focus{{border-color:{sys_color}!important;
  box-shadow:0 0 0 3px {focus_shadow}!important;outline:none!important}}
.primary-btn
div:has(>.primary-btn)+div button{{
  background:{sys_color}!important;border:none!important;color:#fff!important;
  font-size:14px!important;font-weight:700!important;padding:13px!important;
  border-radius:9px!important;width:100%!important;letter-spacing:.02em!important;
  box-shadow:0 2px 10px {focus_shadow}!important;transition:all .15s ease!important}}
div:has(>.primary-btn)+div button:hover{{
  background:{btn_hover}!important;
  box-shadow:0 6px 18px {focus_shadow}!important;transform:translateY(-1px)!important}}
div:has(>.ghost-btn)+div button{{
  background:transparent!important;border:none!important;
  color:#94A3B8!important;font-size:12px!important;font-weight:500!important;
  padding:4px!important;box-shadow:none!important;width:100%!important;
  text-align:center!important;transition:color .12s!important}}
div:has(>.ghost-btn)+div button:hover{{color:#64748B!important;background:transparent!important}}
div:has(>.fp-link)+div button{{
  background:transparent!important;border:none!important;
  color:{sys_color}!important;font-size:12px!important;font-weight:600!important;
  padding:2px 4px!important;box-shadow:none!important;
  text-decoration:underline!important;text-underline-offset:2px!important;
  transition:opacity .12s!important}}
div:has(>.fp-link)+div button:hover{{opacity:.75!important;background:transparent!important}}
div:has(>.amber-btn)+div button{{
  background:#D97706!important;border:none!important;color:#fff!important;
  font-size:14px!important;font-weight:700!important;padding:13px!important;
  border-radius:9px!important;width:100%!important;letter-spacing:.02em!important;
  box-shadow:0 2px 8px rgba(217,119,6,.22)!important;transition:all .15s ease!important}}
div:has(>.amber-btn)+div button:hover{{
  background:#b45309!important;transform:translateY(-1px)!important;
  box-shadow:0 4px 14px rgba(217,119,6,.32)!important}}
div[data-testid="stAlert"]{{
  background:#FEF2F2!important;border:1.5px solid #FECACA!important;
  border-left:3px solid #EF4444!important;border-radius:8px!important;
  box-shadow:none!important;padding:0!important}}
div[data-testid="stAlert"]>div{{color:#991B1B!important;font-weight:600!important;font-size:13px!important}}
div[data-testid="stAlert"] p{{color:#991B1B!important;font-weight:600!important}}
div[data-testid="stAlert"] svg{{color:#EF4444!important;fill:#EF4444!important}}
@media(max-width:960px){{.auth-left{{width:46%!important;padding:40px 36px!important}}section.main{{margin-left:46%!important}}}}
@media(max-width:767px){{.auth-left{{display:none!important}}section.main{{margin-left:0!important}}
  section.main .block-container{{padding:0 20px!important}}}}
</style>
<div class="nav-bar">
  <div class="nav-white">
    <div style="display:flex;align-items:center;gap:5px;">{_logo_nav}</div>
    <div style="display:flex;align-items:center;gap:8px;">
      <div style="background:rgba(34,197,94,.1);border:1px solid rgba(34,197,94,.25);
                  border-radius:20px;padding:3px 10px;display:flex;align-items:center;gap:5px;">
        <div style="width:5px;height:5px;border-radius:50%;background:#22C55E;"></div>
        <span style="color:#16A34A;font-size:9px;font-weight:700;letter-spacing:.07em;">LIVE</span>
      </div>
      <span style="color:#94A3B8;font-size:11px;">{now}</span>
    </div>
  </div>
  <div class="nav-sys">
    <span style="color:rgba(255,255,255,.9);font-size:10px;font-weight:700;
                 letter-spacing:.14em;text-transform:uppercase;">Dispatch Intelligence System</span>
    <span style="color:rgba(255,255,255,.45);font-size:10px;font-weight:500;">Emami Limited</span>
  </div>
</div>"""


def _auth_left_html(icon, title, desc, feats):
    _chk = '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="#22C55E" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>'
    rows = "".join([
        f'<div style="display:flex;align-items:center;gap:10px;padding:8px 0;'
        f'border-bottom:1px solid rgba(255,255,255,.08);">'
        f'<div style="width:22px;height:22px;background:rgba(34,197,94,.15);border-radius:50%;'
        f'flex-shrink:0;display:flex;align-items:center;justify-content:center;">{_chk}</div>'
        f'<span style="font-size:13px;color:rgba(255,255,255,.82);font-weight:500;">{lb}</span></div>'
        for _, lb in feats
    ])
    return f"""
<div class="auth-left">
  <div style="margin-bottom:32px;">
    <div style="font-size:11px;font-weight:700;color:rgba(255,255,255,.4);
                letter-spacing:.16em;text-transform:uppercase;margin-bottom:16px;">Emami Limited</div>
    <div style="font-size:32px;font-weight:800;color:#fff;line-height:1.2;
                margin-bottom:12px;letter-spacing:-.6px;">{title}</div>
    <div style="width:32px;height:3px;background:rgba(255,255,255,.35);
                border-radius:2px;margin-bottom:14px;"></div>
    <div style="font-size:13px;color:rgba(255,255,255,.6);line-height:1.75;max-width:340px;">{desc}</div>
  </div>
  <div>{rows}</div>
  <div style="margin-top:32px;padding-top:20px;border-top:1px solid rgba(255,255,255,.1);
              display:flex;align-items:center;gap:8px;">
    <div style="width:7px;height:7px;border-radius:50%;background:#22C55E;"></div>
    <span style="font-size:11px;color:rgba(255,255,255,.45);font-weight:600;letter-spacing:.04em;">SYSTEM OPERATIONAL</span>
  </div>
</div>"""


def _card_header(icon_bg, icon, title, subtitle, notice="", accent="#1a7a7a"):
    _lock_svg = f'<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="{accent}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>'
    notice_html = f"""
<div style="background:#F0FDF4;border:1px solid #D1FAE5;border-radius:8px;
     padding:9px 12px;margin-top:14px;display:flex;gap:8px;align-items:flex-start;">
  {notice}
</div>""" if notice else ""
    return f"""
<div style="background:#fff;border-radius:12px;border-top:3px solid {accent};
  box-shadow:0 1px 4px rgba(0,0,0,.06),0 4px 16px rgba(0,0,0,.06);
  padding:20px 22px;margin-bottom:12px;">
  <div style="display:flex;align-items:center;gap:13px;">
    <div style="background:{icon_bg};border-radius:10px;width:42px;height:42px;flex-shrink:0;
                display:flex;align-items:center;justify-content:center;">{_lock_svg}</div>
    <div>
      <div style="font-size:18px;font-weight:800;color:#0F172A;letter-spacing:-.4px;">{title}</div>
      <div style="font-size:12px;color:#94A3B8;margin-top:2px;font-weight:500;">{subtitle}</div>
    </div>
  </div>
  {notice_html}
</div>"""


def page_gateway():
    now = datetime.datetime.now().strftime("%d %b %Y")
    _lm = _LOGO_MIME or "image/jpeg"
    _logo_gw = (f'<img src="data:{_lm};base64,{_LOGO_B64}" style="height:44px;width:auto;object-fit:contain;" alt="Emami">'
                if _LOGO_B64 else
                '<span style="font-size:22px;font-weight:800;color:#1E3A7B;letter-spacing:-.5px;font-style:italic;">emami</span>'
                '<span style="font-size:14px;font-weight:800;color:#1a7a7a;letter-spacing:.06em;text-transform:uppercase;margin-left:5px;">LIMITED</span>')
    st.markdown(f"""
    <style>
    section.main{{background:#F0F2F5!important;margin:0!important;padding:0!important}}
    .block-container{{padding:0!important;padding-top:102px!important;max-width:100%!important}}
    </style>
    <div style="position:fixed;top:0;left:0;right:0;z-index:9999;">
      <div style="background:#fff;height:62px;padding:0 32px;display:flex;align-items:center;
                  justify-content:space-between;border-bottom:1px solid #E2E8F0;
                  box-shadow:0 1px 4px rgba(0,0,0,.06);">
        <div style="display:flex;align-items:center;gap:6px;">{_logo_gw}</div>
      </div>
      <div style="background:#1E3A7B;height:40px;padding:0 32px;display:flex;align-items:center;
                  justify-content:space-between;">
        <span style="color:rgba(255,255,255,.88);font-size:11px;font-weight:700;
                     letter-spacing:.12em;text-transform:uppercase;">Dispatch Intelligence System</span>
        <div style="display:flex;align-items:center;gap:10px;">
          <div style="background:rgba(34,197,94,.18);border:1px solid rgba(34,197,94,.3);
                      border-radius:20px;padding:3px 10px;display:flex;align-items:center;gap:5px;">
            <div style="width:5px;height:5px;border-radius:50%;background:#22C55E;"></div>
            <span style="color:#22C55E;font-size:9px;font-weight:700;letter-spacing:.07em;">LIVE SYSTEM</span>
          </div>
          <span style="color:rgba(255,255,255,.4);font-size:11px;">{now}</span>
        </div>
      </div>
    </div>""", unsafe_allow_html=True)

    st.markdown("""
    <div style="text-align:center;padding:24px 24px 18px;">
      <div style="font-size:11px;font-weight:800;color:#1a7a7a;letter-spacing:.14em;
                  text-transform:uppercase;margin-bottom:8px;">Welcome to</div>
      <div style="font-size:34px;font-weight:800;color:#1a1f36;letter-spacing:-.6px;
                  line-height:1.2;margin-bottom:6px;">Dispatch Intelligence System</div>
      <div style="width:44px;height:3px;background:#1a7a7a;border-radius:2px;margin:8px auto 12px;"></div>
      <div style="font-size:13px;color:#6B7280;max-width:480px;margin:0 auto;line-height:1.7;">
        A centralized platform for invoice tracking, dispatch monitoring, depot operations,
        and national logistics analytics.</div>
    </div>""", unsafe_allow_html=True)

    _, c1, _ = st.columns([1, 4, 1])

    with c1:
        st.markdown("""
        <div style="background:#fff;border-radius:14px;padding:28px 24px 0;
                    box-shadow:0 2px 16px rgba(0,0,0,.08);border:1px solid #E2E8F0;
                    border-top:4px solid #1a7a7a;">
          <div style="display:flex;align-items:flex-start;gap:14px;margin-bottom:18px;">
            <div style="background:#E6F7F7;border-radius:11px;width:54px;height:54px;flex-shrink:0;
                        display:flex;align-items:center;justify-content:center;font-size:26px;">🔐</div>
            <div>
              <div style="font-size:16px;font-weight:800;color:#1a7a7a;margin-bottom:3px;">Single Sign-On Portal</div>
              <div style="font-size:12px;color:#94A3B8;">One login for all roles — access is granted based on your registered account</div>
            </div>
          </div>
          <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-bottom:18px;">
            <div style="display:flex;align-items:center;gap:8px;"><div style="width:18px;height:18px;background:#1a7a7a;border-radius:50%;flex-shrink:0;display:flex;align-items:center;justify-content:center;"><span style="color:#fff;font-size:10px;font-weight:800;">✓</span></div><span style="font-size:13px;color:#374151;">Invoice Dispatch Management</span></div>
            <div style="display:flex;align-items:center;gap:8px;"><div style="width:18px;height:18px;background:#1a7a7a;border-radius:50%;flex-shrink:0;display:flex;align-items:center;justify-content:center;"><span style="color:#fff;font-size:10px;font-weight:800;">✓</span></div><span style="font-size:13px;color:#374151;">National Depot Monitoring</span></div>
            <div style="display:flex;align-items:center;gap:8px;"><div style="width:18px;height:18px;background:#1a7a7a;border-radius:50%;flex-shrink:0;display:flex;align-items:center;justify-content:center;"><span style="color:#fff;font-size:10px;font-weight:800;">✓</span></div><span style="font-size:13px;color:#374151;">Delivery Confirmation</span></div>
            <div style="display:flex;align-items:center;gap:8px;"><div style="width:18px;height:18px;background:#1a7a7a;border-radius:50%;flex-shrink:0;display:flex;align-items:center;justify-content:center;"><span style="color:#fff;font-size:10px;font-weight:800;">✓</span></div><span style="font-size:13px;color:#374151;">Performance Analytics</span></div>
            <div style="display:flex;align-items:center;gap:8px;"><div style="width:18px;height:18px;background:#1a7a7a;border-radius:50%;flex-shrink:0;display:flex;align-items:center;justify-content:center;"><span style="color:#fff;font-size:10px;font-weight:800;">✓</span></div><span style="font-size:13px;color:#374151;">Shipment Tracking</span></div>
            <div style="display:flex;align-items:center;gap:8px;"><div style="width:18px;height:18px;background:#1a7a7a;border-radius:50%;flex-shrink:0;display:flex;align-items:center;justify-content:center;"><span style="color:#fff;font-size:10px;font-weight:800;">✓</span></div><span style="font-size:13px;color:#374151;">SAP Integration</span></div>
          </div>
          <div style="background:#E6F7F7;border-top:1px solid #b3e5e5;padding:12px 16px;
                      margin:0 -24px;border-radius:0 0 10px 10px;display:flex;align-items:center;gap:10px;">
            <span style="font-size:20px;">📦</span><span style="font-size:20px;">🚛</span><span style="font-size:20px;">🗺️</span><span style="font-size:20px;">📊</span>
            <div style="flex:1;text-align:right;font-size:9px;font-weight:700;color:#1a7a7a;
                        text-transform:uppercase;letter-spacing:.08em;">Depot · HQ · Role-based Access</div>
          </div>
        </div>""", unsafe_allow_html=True)
        st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)
        st.markdown("""<style>div[data-testid="column"]:nth-child(2) .stButton>button{
          background:#1a7a7a!important;border:none!important;color:#fff!important;
          font-size:14px!important;font-weight:700!important;padding:14px!important;
          border-radius:10px!important;box-shadow:0 3px 12px rgba(26,122,122,.28)!important}
          div[data-testid="column"]:nth-child(2) .stButton>button:hover{background:#155f5f!important}
        </style>""", unsafe_allow_html=True)
        if st.button("Enter Portal  →", key="gw_dep", use_container_width=True):
            st.session_state.gw_page = "depot_login"; st.rerun()

    footer_bar()


def page_depot_login():
    st.markdown(
        _auth_css(DEPOT_GRAD, "#1a7a7a") +
        _auth_left_html("📦","Dispatch Intelligence System",
            "Track every invoice from dispatch to delivery — across all depots, in real time.",
            [("✅","Invoice Dispatch Management"),("✅","National Depot Monitoring"),
             ("✅","Delivery Confirmation"),("✅","Performance Analytics")]),
        unsafe_allow_html=True)

    notice = """<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#16A34A" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" style="flex-shrink:0;margin-top:1px"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>
<span style="font-size:12px;color:#065F46;font-weight:500;line-height:1.5;">
  Enter your registered email address to receive a one-time password.</span>"""
    st.markdown(_card_header("#EEF3FF","","Login",
                "Access the Dispatch Intelligence System", notice, "#1a7a7a"), unsafe_allow_html=True)

    otp_sent  = st.session_state.get("_dl_otp_sent", False)
    otp_email = st.session_state.get("_dl_otp_email", "")

    if not otp_sent:
        email = st.text_input("Email Address", placeholder="Enter your email", key="dl_email")
        st.markdown('<div class="primary-btn">', unsafe_allow_html=True)
        if st.button("Send OTP  →", key="dl_btn", use_container_width=True):
            if not email.strip():
                st.error("Please enter your email address.")
            else:
                with st.spinner("Sending OTP…"):
                    try:
                        sap.send_otp(email.strip())
                        st.session_state._dl_otp_sent  = True
                        st.session_state._dl_otp_email = email.strip()
                        st.rerun()
                    except sap.SAPODataError as e:
                        st.error(str(e))
        st.markdown('</div>', unsafe_allow_html=True)
    else:
        st.info(f"OTP sent to **{otp_email}**")
        otp = st.text_input("Enter OTP", placeholder="Enter the OTP from your email", key="dl_otp")
        st.markdown('<div class="primary-btn">', unsafe_allow_html=True)
        if st.button("Validate OTP  →", key="dl_validate", use_container_width=True):
            if not otp.strip():
                st.error("Please enter the OTP.")
            else:
                with st.spinner("Validating…"):
                    try:
                        result = sap.validate_otp(otp_email, otp.strip())
                        st.session_state.depot_number  = result.depot_number
                        st.session_state.depot_name    = result.depot_name
                        st.session_state.depots        = result.depots
                        st.session_state.email         = result.email
                        st.session_state.name          = result.name
                        st.session_state.role          = result.role
                        st.session_state.read_only     = (result.role == "hq")
                        st.session_state.sap_kpi       = result.sap_kpi
                        st.session_state.inv_cache     = None
                        st.session_state.cache_ts      = None
                        st.session_state.msg           = None
                        st.session_state.page          = "main"
                        st.session_state.gw_page       = "depot_dashboard"
                        if result.invoices:
                            st.session_state._sap_inv_rows = [inv.to_dict() for inv in result.invoices]
                        st.session_state._dl_otp_sent  = False
                        st.rerun()
                    except sap.SAPODataError as e:
                        st.error(str(e))
        st.markdown('</div>', unsafe_allow_html=True)
        st.markdown('<div class="ghost-btn">', unsafe_allow_html=True)
        if st.button("← Change Email", key="dl_chg", use_container_width=True):
            st.session_state._dl_otp_sent = False
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="ghost-btn">', unsafe_allow_html=True)
    if st.button("← Back", key="dl_back", use_container_width=True):
        st.session_state.gw_page = "gateway"; st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)
    footer_bar()


def _load_panel(filename):
    import importlib.util, pathlib, sys, streamlit as _st
    for _m in ["dis_shared_components", filename[:-3]]:
        sys.modules.pop(_m, None)
    path = pathlib.Path(__file__).parent / filename
    spec = importlib.util.spec_from_file_location(filename[:-3], path)
    mod  = importlib.util.module_from_spec(spec)
    _orig = _st.set_page_config
    _st.set_page_config = lambda **kw: None
    try:    spec.loader.exec_module(mod)
    finally: _st.set_page_config = _orig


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

gp = st.session_state.gw_page
if   gp == "gateway":         page_gateway()
elif gp == "depot_login":     page_depot_login()
elif gp == "depot_dashboard": _load_panel("main_panel.py")
else:                         page_gateway()




