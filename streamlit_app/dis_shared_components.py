import streamlit as st
import pandas as pd
import datetime, math, io, base64 as _b64, json

CHART_CFG = {"displayModeBar": False}

def _fd(d):
    if d is None: return "—"
    try:
        if pd.isnull(d): return "—"
    except: pass
    try:
        if isinstance(d, str): d = datetime.date.fromisoformat(d[:10])
        return d.strftime("%d %b %Y")
    except: return "—"

def _finr(v):
    try:
        v = float(v)
        if math.isnan(v): return "—"
        return f"₹{v:,.2f}"
    except: return "—"

def _sv(v, fb=""):
    if v is None: return fb
    try:
        if pd.isnull(v): return fb
    except: pass
    s = str(v).strip()
    return s if s.lower() not in ("nan", "none", "nat", "") else fb

def _sfloat(v):
    try:
        f = float(v); return None if math.isnan(f) else f
    except: return None

def _to_date(v):
    if v is None: return None
    try:
        if pd.isnull(v): return None
    except: pass
    if isinstance(v, datetime.datetime): return v.date()
    if isinstance(v, datetime.date): return v
    s = str(v).strip().lower()
    if s in ("", "none", "nat", "nan"): return None
    try: return datetime.date.fromisoformat(str(v)[:10])
    except: return None

def _fmt_cw(cases, gross_wt):
    parts = []
    try:
        c = float(cases or 0)
        if c: parts.append(f"Cases: {c:.2f}")
    except: pass
    try:
        gv = str(gross_wt).strip() if gross_wt is not None else ""
        if gv and gv.lower() not in ("nan", "none", ""):
            parts.append(f"Weight: {float(gv):.2f} KG")
    except: pass
    return "  ·  ".join(parts) if parts else "—"

def _gsv_fmt(v):
    try:
        v = float(v)
        if v >= 1e7: return f"₹{v/1e7:.2f} Cr"
        if v >= 1e5: return f"₹{v/1e5:.2f} L"
        return f"₹{v:,.2f}"
    except: return "—"

def _chart_layout(h=230, legend=False):
    d = dict(
        paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF",
        font=dict(family="Inter,Arial,sans-serif", size=11, color="#374151"),
        margin=dict(t=32, b=20, l=12, r=20), height=h,
        xaxis=dict(showgrid=False, tickfont=dict(size=10, color="#6B7280"), linecolor="#E2E8F0"),
        yaxis=dict(showgrid=True, gridcolor="#F1F5F9", zeroline=False,
                   tickfont=dict(size=10, color="#6B7280")),
        hoverlabel=dict(bgcolor="#1E3A7B", font_color="#fff", font_size=11),
    )
    if legend:
        d["legend"] = dict(bgcolor="#FFFFFF", bordercolor="#E2E8F0", borderwidth=1,
                           font=dict(size=10, color="#111827"), orientation="h",
                           yanchor="bottom", y=1.02, xanchor="left", x=0)
    return d

def _kpi(icon, label, val, color="#1E3A7B", sub=""):
    ibg = {"#1E3A7B": "#EEF3FF", "#16A34A": "#F0FDF4", "#DC2626": "#FEF2F2",
           "#D97706": "#FFFBEB", "#7C3AED": "#F5F3FF", "#1a7a7a": "#E0F2F1", "#6B7280": "#F1F5F9"}
    bg = ibg.get(color, "#EEF3FF")
    sub_html = f'<div style="font-size:10px;color:#94A3B8;margin-top:4px;">{sub}</div>' if sub else ""
    return (
        f'<div style="background:#fff;border:1px solid #E2E8F0;border-radius:10px;overflow:hidden;'
        f'box-shadow:0 1px 4px rgba(15,23,42,.06);">'
        f'<div style="height:3px;background:{color};border-radius:10px 10px 0 0;"></div>'
        f'<div style="padding:10px 13px 10px;">'
        f'<div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:6px;">'
        f'<span style="font-size:8.5px;font-weight:700;color:#94A3B8;text-transform:uppercase;letter-spacing:.1em;">{label}</span>'
        f'<div style="background:{bg};border-radius:6px;width:26px;height:26px;display:flex;'
        f'align-items:center;justify-content:center;font-size:13px;">{icon}</div></div>'
        f'<div style="font-size:clamp(14px,1.8vw,22px);font-weight:900;color:#0F172A;'
        f'line-height:1.1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">{val}</div>'
        f'{sub_html}</div></div>'
    )

def _inv_total_for_depot(depot):
    t = 0
    for _k in ["pend_cache", "disp_cache", "comp_cache", "ret_cache", "canc_cache"]:
        _v = st.session_state.get(_k)
        if _v is None: continue
        t += len(_v[_v["depot"].fillna("") == depot]) if depot != "All Depots" and "depot" in _v.columns else len(_v)
    return t

def _sec(title, subtitle=""):
    sub_html = f'<span style="font-size:10px;color:#94A3B8;margin-left:4px;">{subtitle}</span>' if subtitle else ""
    st.markdown(
        f'<div style="display:flex;align-items:center;gap:7px;margin:14px 0 10px;">'
        f'<div style="width:3px;height:14px;background:#1E3A7B;border-radius:2px;flex-shrink:0;"></div>'
        f'<span style="font-size:10px;font-weight:700;color:#1E3A7B;text-transform:uppercase;letter-spacing:.1em;">{title}</span>'
        f'{sub_html}</div>',
        unsafe_allow_html=True)

def _no_data(msg="No data available", icon="📭", hint=""):
    hint_html = f'<div style="font-size:10px;color:#94A3B8;margin-top:2px;">{hint}</div>' if hint else ""
    st.markdown(
        f'<div style="background:#F8FAFF;border:1.5px dashed #C7D7FD;border-radius:10px;'
        f'padding:18px 20px;display:flex;align-items:center;gap:14px;margin:6px 0;">'
        f'<span style="font-size:20px;opacity:.6;">{icon}</span>'
        f'<div><div style="font-size:12px;font-weight:600;color:#374151;">{msg}</div>{hint_html}</div></div>',
        unsafe_allow_html=True)

_SHARED_TAB_IDX = {"pending": 1, "dispatched": 2, "completed": 3, "returned": 4, "cancelled": 5}

def _pg_controls(tab_key, df, page_size=7):
    total = len(df)
    if total <= page_size: return df
    total_pages = max(1, -(-total // page_size))
    page_key = f"_shpg_{tab_key}"
    if page_key not in st.session_state: st.session_state[page_key] = 1
    cur = max(1, min(st.session_state[page_key], total_pages))
    st.session_state[page_key] = cur
    start = (cur - 1) * page_size; end = min(start + page_size, total)
    _is_ro  = tab_key.endswith("_ro")
    _tidx   = _SHARED_TAB_IDX.get(tab_key.replace("_ro", ""), 0)
    def _pg_nav():
        if _is_ro and _tidx > 0:
            st.session_state["adm_active_tab"] = 2
            st.session_state["_adm_goto_sub"]  = _tidx
        elif _tidx > 0:
            st.session_state["active_tab"] = _tidx
    pc1, pc2, pc3 = st.columns([4, 1, 1])
    with pc1:
        st.markdown(f'<div style="font-size:11px;color:#6B7280;padding-top:7px;">'
                    f'Showing <b>{start+1}–{end}</b> of <b>{total}</b> &nbsp;(page {cur}/{total_pages})</div>',
                    unsafe_allow_html=True)
    with pc2:
        if st.button("◀ Prev", key=f"_shprev_{tab_key}", use_container_width=True, disabled=(cur <= 1)):
            st.session_state[page_key] = cur - 1; _pg_nav(); st.rerun()
    with pc3:
        if st.button("Next ▶", key=f"_shnext_{tab_key}", use_container_width=True, disabled=(cur >= total_pages)):
            st.session_state[page_key] = cur + 1; _pg_nav(); st.rerun()
    return df.iloc[start:end]

def _dfilter(df, dr, fd2=None, td2=None):
    if df.empty or "invoice_date" not in df.columns: return df
    today = datetime.date.today()
    if dr == "Today": cut = today
    elif dr == "Last 7 Days": cut = today - datetime.timedelta(7)
    elif dr == "Last 30 Days": cut = today - datetime.timedelta(30)
    elif dr == "This Month": cut = today.replace(day=1)
    elif dr == "Custom" and fd2 and td2:
        return df[(df["invoice_date"] >= pd.Timestamp(fd2)) & (df["invoice_date"] <= pd.Timestamp(td2))]
    else: return df
    return df[df["invoice_date"] >= pd.Timestamp(cut)]


def _modal_css(uid, w="540px"):
    return (
        f"<style>"
        f"#bd_{uid}{{position:fixed;top:0;left:0;width:100vw;height:100vh;"
        f"background:rgba(15,23,42,.55);backdrop-filter:blur(4px);"
        f"z-index:9000;pointer-events:all;}}"
        f"@keyframes mIn_{uid}{{from{{opacity:0;transform:translate(-50%,-54%) scale(.97)}}"
        f"to{{opacity:1;transform:translate(-50%,-52%) scale(1)}}}}"
        f"div[data-testid='stForm']:has(.mi_{uid}){{"
        f"position:fixed!important;top:50%!important;left:50%!important;"
        f"transform:translate(-50%,-52%)!important;"
        f"width:{w}!important;max-width:94vw!important;"
        f"background:#ffffff!important;border-radius:12px!important;"
        f"padding:24px 28px 22px!important;"
        f"z-index:9200!important;pointer-events:all!important;"
        f"box-shadow:0 24px 64px rgba(0,0,0,.28),0 0 0 1px rgba(0,0,0,.06)!important;"
        f"border:none!important;max-height:88vh!important;overflow-y:auto!important;"
        f"animation:mIn_{uid} .18s cubic-bezier(.16,1,.3,1) forwards!important;}}"
        f"div[data-testid='stForm']:has(.mi_{uid}) button{{"
        f"pointer-events:all!important;position:relative!important;z-index:9300!important;}}"
        f"div[data-testid='stForm']:has(.mi_{uid}) [data-testid='stFileUploader']{{"
        f"pointer-events:all!important;z-index:9300!important;position:relative!important;}}"
        f"div[data-testid='stForm']:has(.mi_{uid}) input,div[data-testid='stForm']:has(.mi_{uid}) select,"
        f"div[data-testid='stForm']:has(.mi_{uid}) textarea{{"
        f"pointer-events:all!important;position:relative!important;z-index:9300!important;}}"
        f"</style>"
        f"<div id='bd_{uid}'></div>"
    )


def _uid_pod(inv_no):
    return "pod_" + str(inv_no).replace(".", "_").replace("/", "_").replace(" ", "_").replace("-", "_")


def _confirm_delivery_modal(inv, ctx, disp_d, inv_dt, sel_key, caches_to_clear=(), gdi=0, deselect_keys=()):
    """Deliver popup — white CSS modal matching cancel popup style."""
    import base64 as _b64_dlg
    _today_d = datetime.date.today()
    _min_del  = disp_d or inv_dt or _today_d
    uid = "dlv_" + str(inv).replace("/", "_").replace(" ", "_").replace("-", "_") + f"_{gdi}"

    st.markdown(_modal_css(uid, "500px"), unsafe_allow_html=True)
    with st.form(key=f"dlg_delform_{inv}_{gdi}", clear_on_submit=False):
        st.markdown(
            f'<div class="mi_{uid}"></div>'
            f'<div style="display:flex;align-items:center;gap:10px;margin-bottom:4px;">'
            f'<div style="background:#F0FDF4;border-radius:8px;width:38px;height:38px;flex-shrink:0;'
            f'display:flex;align-items:center;justify-content:center;font-size:20px;">✅</div>'
            f'<div><div style="font-size:16px;font-weight:800;color:#15803D;">Confirm Delivery</div>'
            f'<div style="font-size:11px;color:#6B7280;">Invoice · {inv}</div>'
            f'</div></div>'
            f'<div style="height:1px;background:#E5E7EB;margin:14px 0 16px;"></div>',
            unsafe_allow_html=True)

        actual_del_date = st.date_input(
            "Actual Delivery Date",
            value=_today_d, min_value=_min_del, max_value=_today_d,
            key=f"dlg_del_date_{inv}_{gdi}")
        # pod_file = st.file_uploader(
        #     "POD Document (optional) — PDF · JPG · PNG",
        #     type=["pdf", "jpg", "jpeg", "png"],
        #     key=f"dlg_pod_{inv}_{gdi}")
        pod_file = None

        _dlv_err = st.session_state.pop(f"_dlv_err_{inv}", None)
        if _dlv_err:
            st.error(_dlv_err)

        st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)
        _c1, _c2 = st.columns(2)
        with _c1:
            _close_btn = st.form_submit_button("✕ Close", use_container_width=True)
        with _c2:
            _confirm_btn = st.form_submit_button("✅ Confirm Delivery", type="primary", use_container_width=True)

    if _close_btn:
        st.session_state[f"dp_pod_{inv}"] = False
        if sel_key:
            st.session_state[sel_key] = None
        for _dk in deselect_keys:
            st.session_state[_dk] = None
        st.rerun()
    if _confirm_btn:
        _patch = {
            "actual_delivery_date": actual_del_date.isoformat()
                if hasattr(actual_del_date, "isoformat") else str(actual_del_date),
            "status": "Completed",
        }
        if pod_file:
            _pb64     = _b64_dlg.b64encode(pod_file.read()).decode()
            _mimetype = pod_file.type or "application/octet-stream"
            st.session_state.setdefault("pod_store", {})[str(inv)] = {
                "filename": pod_file.name, "content_type": _mimetype,
                "data": _pb64, "status": "Uploaded",
            }
            _patch.update({"mimetype": _mimetype, "value": _pb64, "filename": pod_file.name})
        with st.spinner("Confirming delivery…"):
            res = ctx.PATCH(f"/invoices/{inv}", _patch)
        # Always close popup and refresh dispatch tab so get_dispatch_details runs.
        # SAP sometimes returns an internal error even when the POST succeeds;
        # show it as a warning banner rather than blocking the popup.
        st.session_state[f"dp_pod_{inv}"] = False
        if sel_key:
            st.session_state[sel_key] = None
        for _ck in caches_to_clear:
            st.session_state[_ck] = None
        if res and res.get("success"):
            st.session_state["msg"]      = f"✅ {inv} marked as delivered"
            st.session_state["msg_type"] = "success"
        else:
            _err = (res or {}).get("error", "")
            st.session_state["msg"]      = f"⚠️ {inv}: {_err}" if _err else f"⚠️ {inv} — SAP returned an error; please verify the delivery was recorded."
            st.session_state["msg_type"] = "warning"
        st.rerun()


def _dispatch_cancel_modal(inv, ctx, disp_d, sel_key, gdi=0, deselect_keys=()):
    """Cancel popup for dispatched invoices — cancel date range: dispatch_date → today."""
    _today_d  = datetime.date.today()
    _min_canc = disp_d or _today_d
    uid = "dcanc_" + str(inv).replace("/", "_").replace(" ", "_").replace("-", "_") + f"_{gdi}"

    st.markdown(_modal_css(uid, "520px"), unsafe_allow_html=True)
    with st.form(key=f"dlg_cancform_{inv}_{gdi}", clear_on_submit=False):
        st.markdown(
            f'<div class="mi_{uid}"></div>'
            f'<div style="display:flex;align-items:center;gap:10px;margin-bottom:4px;">'
            f'<div style="background:#FEF2F2;border-radius:8px;width:38px;height:38px;flex-shrink:0;'
            f'display:flex;align-items:center;justify-content:center;font-size:20px;">✕</div>'
            f'<div><div style="font-size:16px;font-weight:800;color:#B91C1C;">Cancel Invoice</div>'
            f'<div style="font-size:11px;color:#6B7280;">Invoice · {inv}</div>'
            f'</div></div>'
            f'<div style="height:1px;background:#E5E7EB;margin:14px 0 16px;"></div>',
            unsafe_allow_html=True)

        can_dt = st.date_input(
            "Cancel Date ✶",
            value=_today_d, min_value=_min_canc, max_value=_today_d,
            key=f"dlg_canc_date_{inv}_{gdi}")
        can_rsn = st.text_area(
            "Reason ✶", placeholder="Enter reason for cancelling…",
            height=90, key=f"dlg_canc_rsn_{inv}_{gdi}")

        _canc_err = st.session_state.pop(f"_canc_err_{inv}", None)
        if _canc_err:
            st.error(_canc_err)

        st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)
        _c1, _c2 = st.columns(2)
        with _c1:
            _close_btn = st.form_submit_button("✕ Close", use_container_width=True)
        with _c2:
            _save_btn = st.form_submit_button("💾 Save", type="primary", use_container_width=True)

    if _close_btn:
        st.session_state[f"dp_canc_{inv}"] = False
        if sel_key:
            st.session_state[sel_key] = None
        for _dk in deselect_keys:
            st.session_state[_dk] = None
        st.rerun()
    if _save_btn:
        _crsn = st.session_state.get(f"dlg_canc_rsn_{inv}_{gdi}", "").strip()
        if not _crsn:
            st.session_state[f"_canc_err_{inv}"] = "Please enter a reason."
            st.rerun()
        _cdt = st.session_state.get(f"dlg_canc_date_{inv}_{gdi}", _today_d)
        res = ctx.PATCH(f"/invoices/{inv}", {
            "status":        "Cancelled",
            "cancel_date":   (_cdt.isoformat() if hasattr(_cdt, "isoformat") else str(_cdt)),
            "cancel_reason": _crsn,
        })
        st.session_state[f"dp_canc_{inv}"] = False
        if sel_key:
            st.session_state[sel_key] = None
        for _dk in deselect_keys:
            st.session_state[_dk] = None
        st.session_state["disp_cache"] = None
        st.session_state["canc_cache"] = None
        if res and res.get("success"):
            st.session_state["msg"]      = f"✕ {inv} cancelled"
            st.session_state["msg_type"] = "success"
        else:
            _err = (res or {}).get("error", "")
            st.session_state["msg"]      = (f"⚠️ {inv}: {_err}" if _err
                                            else f"⚠️ {inv} — SAP returned an error; please verify the cancellation was recorded.")
            st.session_state["msg_type"] = "warning"
        st.rerun()


def _pod_view_simple(inv_no, pod_rec, modal_key):
    """POD preview popup — st.form wrapper so _modal_css overlay activates."""
    _sk          = str(inv_no).replace(".", "_").replace("/", "_").replace(" ", "_").replace("-", "_")
    uid          = f"pv_{modal_key}"
    filename     = pod_rec.get("filename", "pod_document")
    content_type = pod_rec.get("content_type", "")
    raw_data     = pod_rec.get("data", "")
    file_url     = pod_rec.get("url", "")

    # Decode before form so download_button (outside form) can use the bytes
    file_bytes = None
    if raw_data:
        try: file_bytes = _b64.b64decode(raw_data)
        except Exception: pass

    st.markdown(_modal_css(uid, "640px"), unsafe_allow_html=True)

    with st.form(key=f"pvf_{_sk}", clear_on_submit=False):
        st.markdown(
            f'<div class="mi_{uid}"></div>'
            f'<div style="display:flex;align-items:center;gap:10px;margin-bottom:4px;">'
            f'<div style="background:#EEF3FF;border-radius:8px;width:36px;height:36px;'
            f'display:flex;align-items:center;justify-content:center;font-size:18px;">📎</div>'
            f'<div><div style="font-size:15px;font-weight:800;color:#1E3A7B;">POD Document</div>'
            f'<div style="font-size:11px;color:#64748B;">Invoice · {inv_no} &nbsp;·&nbsp; {filename}</div>'
            f'</div></div>'
            f'<div style="height:1px;background:#E2E8F0;margin:12px 0 14px;"></div>',
            unsafe_allow_html=True)

        if file_bytes:
            is_img = (content_type in ("image/jpeg","image/jpg","image/png","image/gif")
                      or filename.lower().endswith((".jpg",".jpeg",".png",".gif")))
            is_pdf = (content_type == "application/pdf" or filename.lower().endswith(".pdf"))
            _ct_guess = content_type or ("image/jpeg" if is_img else "application/pdf")
            _data_uri = f"data:{_ct_guess};base64,{raw_data}"
            _zoom_btn = (
                f'<a href="{_data_uri}" target="_blank" title="Open full size in new tab" '
                f'style="display:inline-flex;align-items:center;justify-content:center;'
                f'width:28px;height:28px;border-radius:6px;background:#EEF3FF;'
                f'border:1.5px solid #C7D7FD;font-size:13px;text-decoration:none;'
                f'float:right;margin-top:-4px;">⛶</a>'
            )
            st.markdown(_zoom_btn, unsafe_allow_html=True)
            if is_img:
                st.markdown(
                    f'<a href="{_data_uri}" target="_blank" style="display:block;">'
                    f'<img src="{_data_uri}" style="max-width:100%;border-radius:4px;cursor:zoom-in;"/>'
                    f'</a>',
                    unsafe_allow_html=True)
            elif is_pdf:
                pdf_b64 = _b64.b64encode(file_bytes).decode()
                st.markdown(
                    f'<iframe src="data:application/pdf;base64,{pdf_b64}" '
                    f'width="100%" height="460px" '
                    f'style="border:1px solid #E2E8F0;border-radius:6px;"></iframe>',
                    unsafe_allow_html=True)
            else: st.info(f"📄 {filename}")
        elif file_url:
            st.markdown(
                f'<a href="{file_url}" target="_blank" '
                f'style="font-size:13px;color:#1E3A7B;font-weight:600;">'
                f'🔗 Open POD in new tab</a>', unsafe_allow_html=True)
        else:
            st.warning("No file data found for this POD.")

        st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
        _, cb_col = st.columns([4, 1])
        with cb_col:
            close_btn = st.form_submit_button("✕ Close", use_container_width=True)

    if file_bytes:
        st.download_button("⬇ Download POD", file_bytes, filename,
                           content_type or "application/octet-stream",
                           use_container_width=True, key=f"dl_{modal_key}")

    if close_btn:
        st.session_state["pod_active_view"] = None
        if st.session_state.get("adm_token"):
            st.session_state["adm_active_tab"] = 2
            st.session_state["_adm_goto_sub"]  = 3
        st.rerun()



def render_dashboard(df, read_only=False, sap_kpi=None, cache_counts=None):
    import plotly.graph_objects as go
    import re as _re_dash

    today = datetime.date.today()
    if df.empty:
        _no_data("No invoices available", "📦", "Upload SAP export or check API connection"); return

    _suffix = "_ro" if read_only else ""

    def _pcnt(p):
        """Return invoice count for a given period label (no Custom)."""
        _dc = "invoice_date"
        # Build combined df from all status caches for accurate total count
        _all_parts = []
        for _ck in ("pend_cache", "disp_cache", "comp_cache", "ret_cache", "canc_cache"):
            _sc = st.session_state.get(_ck)
            if _sc is not None and not (hasattr(_sc, "empty") and _sc.empty):
                _all_parts.append(_sc)
        _src = pd.concat(_all_parts, ignore_index=True, sort=False) if _all_parts else df
        if "invoice_no" in _src.columns:
            _src = _src.drop_duplicates(subset=["invoice_no"])
        if _src.empty: return 0
        try:
            if p == "All Time":   return len(_src)
            if p == "Today":      return int(_src[_dc].apply(lambda x: _to_date(x) == today).sum())
            if p == "Yesterday":
                _yd = today - datetime.timedelta(1)
                return int(_src[_dc].apply(lambda x: _to_date(x) == _yd).sum())
            if p == "Last 7 Days":
                _c7 = today - datetime.timedelta(7)
                return int(_src[_dc].apply(lambda x: _to_date(x) is not None and _to_date(x) >= _c7).sum())
            if p == "Last 30 Days":
                _c30 = today - datetime.timedelta(30)
                return int(_src[_dc].apply(lambda x: _to_date(x) is not None and _to_date(x) >= _c30).sum())
            if p == "This Month":
                return int(_src[_dc].apply(
                    lambda x: _to_date(x) is not None and _to_date(x).month == today.month
                    and _to_date(x).year == today.year).sum())
        except Exception:
            return 0
        return 0

    _base_periods = ["Today", "Yesterday", "Last 7 Days", "Last 30 Days", "This Month", "All Time", "Custom"]
    _period_opts  = [
        f"{p} ({_pcnt(p)})" if p != "Custom" else "Custom"
        for p in _base_periods
    ]

    pc, *_ = st.columns([1.6, 1, 1, 3])
    with pc:
        _sel   = st.selectbox("Period", _period_opts, index=5, key=f"db_period{_suffix}", label_visibility="collapsed")
        period = _re_dash.sub(r'\s*\(\d+\)$', '', _sel).strip()

    if period == "Custom":
        dc1, dc2, _ = st.columns([1, 1, 4])
        with dc1: fd2 = st.date_input("Start", value=today - datetime.timedelta(30), key=f"db_from{_suffix}", max_value=today)
        with dc2: td2 = st.date_input("End", value=today, key=f"db_to{_suffix}", min_value=fd2, max_value=today)
        if td2 < fd2: st.warning("⚠ End date before start date"); td2 = fd2
    else: fd2 = td2 = None

    d = df.copy()
    _dc = "invoice_date"
    if not d.empty:
        if period == "Today":
            d = d[d[_dc].apply(lambda x: _to_date(x) == today)]
        elif period == "Yesterday":
            d = d[d[_dc].apply(lambda x: _to_date(x) == today - datetime.timedelta(1))]
        elif period == "Last 7 Days":
            d = d[d[_dc].apply(lambda x: (_to_date(x) or datetime.date(2000, 1, 1)) >= today - datetime.timedelta(7))]
        elif period == "Last 30 Days":
            d = d[d[_dc].apply(lambda x: (_to_date(x) or datetime.date(2000, 1, 1)) >= today - datetime.timedelta(30))]
        elif period == "This Month":
            d = d[d[_dc].apply(lambda x: getattr(_to_date(x) or datetime.date(2000, 1, 1), "month", 0) == today.month)]
        elif period == "Custom" and fd2 and td2:
            d = d[d[_dc].apply(lambda x: fd2 <= (_to_date(x) or datetime.date(2000, 1, 1)) <= td2)]

    if not d.empty and "status" in d.columns:
        df_p  = d[(d["status"] == "Pending") & (d["dispatch_date"].isna())] if "dispatch_date" in d.columns else d[d["status"] == "Pending"]
        df_dp = d[(d["status"] == "Pending") & (d["dispatch_date"].notna())] if "dispatch_date" in d.columns else pd.DataFrame()
        df_c  = d[d["status"] == "Completed"]
        _dcr  = d["cancel_reason"].fillna("") if "cancel_reason" in d.columns else pd.Series("", index=d.index)
        df_r  = d[(d["status"] == "Returned") | ((d["status"] == "Cancelled") & _dcr.str.startswith("RETURNED"))]
        df_cn = d[(d["status"] == "Cancelled") & ~_dcr.str.startswith("RETURNED")]
    else:
        df_p = df_dp = df_c = df_r = df_cn = pd.DataFrame()

    def _sum_across_caches(col):
        total = 0.0
        found = False
        for _cn2 in ["pend_cache", "disp_cache", "comp_cache", "ret_cache", "canc_cache"]:
            _c2 = st.session_state.get(_cn2)
            if _c2 is not None and not (hasattr(_c2, "empty") and _c2.empty) and col in _c2.columns:
                total += float(_c2[col].fillna(0).sum()); found = True
        if not found and not d.empty and col in d.columns:
            total = float(d[col].fillna(0).sum())
        return total

    gsv   = _sum_across_caches("invoice_value")
    cases = _sum_across_caches("no_of_cases")
    _comp_c = st.session_state.get("comp_cache")
    if _comp_c is not None and not (hasattr(_comp_c, "empty") and _comp_c.empty) and "total_delay" in _comp_c.columns:
        _dl_s = _comp_c["total_delay"].fillna(0)
        ont   = int((_dl_s <= 0).sum())
        otp   = ont / max(len(_comp_c), 1) * 100
        avgd  = float(_dl_s.mean())
        _comp_n_for_ot = len(_comp_c)
    elif not df_c.empty and "total_delay" in df_c.columns:
        _dl_s = df_c["total_delay"].fillna(0)
        ont   = int((_dl_s <= 0).sum())
        otp   = ont / max(len(df_c), 1) * 100
        avgd  = float(_dl_s.mean())
        _comp_n_for_ot = len(df_c)
    else:
        ont = 0; otp = 0.0; avgd = 0.0; _comp_n_for_ot = 0

    _kpi_src = sap_kpi or {}
    _cc      = cache_counts or {}

    def _resolve(sap_key, cache_key, local_df):
        c = _cc.get(cache_key)
        if c is not None:
            return str(c)
        v = _kpi_src.get(sap_key)
        if v is not None:
            return str(v)
        return str(len(local_df))

    _pend_n = _resolve("pend_no", "pend", df_p)
    _disp_n = _resolve("disp_no", "disp", df_dp)
    _comp_n = _resolve("comp_no", "comp", df_c)
    _canc_n = _resolve("canc_no", "canc", df_cn)
    _ret_n  = _resolve("ret_no",  "ret",  df_r)

    _cc_vals = [_cc.get("pend"), _cc.get("disp"), _cc.get("comp"), _cc.get("canc"), _cc.get("ret")]
    _kpi_vals = [_kpi_src.get("pend_no"), _kpi_src.get("disp_no"), _kpi_src.get("comp_no"), _kpi_src.get("canc_no"), _kpi_src.get("ret_no")]
    if any(v is not None for v in _cc_vals):
        _total_n = str(sum(v for v in _cc_vals if v is not None))
    elif any(v is not None for v in _kpi_vals):
        _total_n = str(sum(v for v in _kpi_vals if v is not None))
    else:
        _total_n = str(len(d))

    r1c = st.columns(4, gap="small")
    r1c[0].markdown(_kpi("📥", "Total Invoices", _total_n, "#1E3A7B", "imported"),         unsafe_allow_html=True)
    r1c[1].markdown(_kpi("⏳", "Pending",         _pend_n,  "#D97706", "awaiting dispatch"), unsafe_allow_html=True)
    r1c[2].markdown(_kpi("🚚", "Dispatched",      _disp_n,  "#1a7a7a", "in transit"),        unsafe_allow_html=True)
    r1c[3].markdown(_kpi("✅", "Delivered",        _comp_n,  "#16A34A", "completed"),         unsafe_allow_html=True)
    st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)

    _otp_clr  = "#16A34A" if otp >= 80 else ("#D97706" if otp >= 50 else "#DC2626")
    _avgd_lbl = "On-time" if avgd <= 0 else f"+{avgd:.1f}d avg"
    _avgd_clr = "#16A34A" if avgd <= 0 else ("#D97706" if avgd <= 1 else "#DC2626")

    r2c = st.columns(4, gap="small")
    r2c[0].markdown(_kpi("↩", "Returned",    _ret_n,                    "#7C3AED"),                  unsafe_allow_html=True)
    r2c[1].markdown(_kpi("✕", "Cancelled",   _canc_n,                   "#DC2626"),                  unsafe_allow_html=True)
    r2c[2].markdown(_kpi("💰", "Total GSV",   _gsv_fmt(gsv),             "#F57F17", "invoice value"), unsafe_allow_html=True)
    r2c[3].markdown(_kpi("📦", "Total Cases", f"{cases:.0f}",            "#546E7A"),                  unsafe_allow_html=True)
    st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)

    r3c = st.columns(4, gap="small")
    r3c[0].markdown(_kpi("🎯", "On-Time %",   f"{otp:.1f}%",             _otp_clr,  f"{ont} of {_comp_n_for_ot} delivered"), unsafe_allow_html=True)
    r3c[1].markdown(_kpi("⏱", "Avg Delay",   _avgd_lbl if avgd <= 0 else f"{avgd:.2f} Days", _avgd_clr, "vs expected delivery"), unsafe_allow_html=True)
    r3c[2].markdown(_kpi("↩", "Return Rate", f"{int(_ret_n)/max(int(_total_n),1)*100:.1f}%" if _ret_n.isdigit() and _total_n.isdigit() else "—", "#7C3AED", f"{_ret_n} returns"), unsafe_allow_html=True)
    r3c[3].markdown(_kpi("✕", "Cancel Rate", f"{int(_canc_n)/max(int(_total_n),1)*100:.1f}%" if _canc_n.isdigit() and _total_n.isdigit() else "—", "#DC2626", f"{_canc_n} cancelled"), unsafe_allow_html=True)
    st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)

    if d.empty:
        _no_data("No data for selected period", "📭", "Try a different date range"); return

    _status_cache: dict = {}
    for _cname, _cstatus in [
        ("pend_cache", "Pending"), ("disp_cache", "Dispatched"),
        ("comp_cache", "Completed"), ("ret_cache", "Returned"), ("canc_cache", "Cancelled"),
    ]:
        _c = st.session_state.get(_cname)
        if _c is not None and not (hasattr(_c, "empty") and _c.empty):
            _cf = _c.copy()
            if "status" not in _cf.columns:
                _cf["status"] = _cstatus
            _status_cache[_cstatus] = _cf
    _parts = list(_status_cache.values())
    if _parts:
        _cd = pd.concat(_parts, ignore_index=True, sort=False)
        if "invoice_no" in _cd.columns:
            _cd = _cd.drop_duplicates(subset=["invoice_no"])
    else:
        _cd = d

    # Apply same period filter to combined cache data so Business Insights matches selected period
    if not _cd.empty and "invoice_date" in _cd.columns and period != "All Time":
        _cd_dc = "invoice_date"
        if period == "Today":
            _cd = _cd[_cd[_cd_dc].apply(lambda x: _to_date(x) == today)]
        elif period == "Yesterday":
            _cd = _cd[_cd[_cd_dc].apply(lambda x: _to_date(x) == today - datetime.timedelta(1))]
        elif period == "Last 7 Days":
            _c7 = today - datetime.timedelta(7)
            _cd = _cd[_cd[_cd_dc].apply(lambda x: (_to_date(x) or datetime.date(2000, 1, 1)) >= _c7)]
        elif period == "Last 30 Days":
            _c30 = today - datetime.timedelta(30)
            _cd = _cd[_cd[_cd_dc].apply(lambda x: (_to_date(x) or datetime.date(2000, 1, 1)) >= _c30)]
        elif period == "This Month":
            _cd = _cd[_cd[_cd_dc].apply(lambda x: getattr(_to_date(x) or datetime.date(2000, 1, 1), "month", 0) == today.month)]
        elif period == "Custom" and fd2 and td2:
            _cd = _cd[_cd[_cd_dc].apply(lambda x: fd2 <= (_to_date(x) or datetime.date(2000, 1, 1)) <= td2)]

    _cd_gsv   = float(_cd["invoice_value"].fillna(0).sum()) if not _cd.empty and "invoice_value" in _cd.columns else gsv
    _cd_cases = float(_cd["no_of_cases"].fillna(0).sum())   if not _cd.empty and "no_of_cases"   in _cd.columns else cases

    _sec("Business Insights", period)
    _top_trans = _top_cust = _top_town = "—"; _top_trans_cnt = _top_cust_gsv = _top_town_cnt = 0
    if "transporter" in _cd.columns:
        _tc = _cd["transporter"].dropna().replace("", pd.NA).dropna().value_counts()
        if not _tc.empty: _top_trans = str(_tc.index[0])[:28]; _top_trans_cnt = int(_tc.iloc[0])
    if "customer_name" in _cd.columns and "invoice_value" in _cd.columns:
        _cg = _cd.groupby("customer_name")["invoice_value"].sum()
        if not _cg.empty: _top_cust = str(_cg.idxmax())[:28]; _top_cust_gsv = float(_cg.max())
    if "town" in _cd.columns:
        _tw = _cd["town"].dropna().replace("", pd.NA).dropna().value_counts()
        if not _tw.empty: _top_town = str(_tw.index[0])[:24]; _top_town_cnt = int(_tw.iloc[0])

    # Best / Worst Depot from completed invoices (on-time %)
    _best_dep = _worst_dep = "—"; _best_dep_pct = _worst_dep_pct = 0.0
    _bi_comp = _status_cache.get("Completed")
    if _bi_comp is not None and not _bi_comp.empty and "depot" in _bi_comp.columns and "total_delay" in _bi_comp.columns:
        _bi_grp = _bi_comp.groupby("depot")["total_delay"].agg(
            total="count", on_time=lambda x: (x.fillna(0) <= 0).sum()
        ).reset_index()
        _bi_grp["ot_pct"] = _bi_grp["on_time"] / _bi_grp["total"].clip(lower=1) * 100
        if not _bi_grp.empty:
            _bi_best  = _bi_grp.loc[_bi_grp["ot_pct"].idxmax()]
            _bi_worst = _bi_grp.loc[_bi_grp["ot_pct"].idxmin()]
            _best_dep     = str(_bi_best["depot"])
            _best_dep_pct = float(_bi_best["ot_pct"])
            _worst_dep     = str(_bi_worst["depot"])
            _worst_dep_pct = float(_bi_worst["ot_pct"])

    ic1, ic2, ic3, ic4 = st.columns(4)
    for _col, (lbl, val, sub, clr) in zip([ic1, ic2, ic3, ic4], [
        ("Best Depot",           _best_dep,  f"{_best_dep_pct:.1f}% on-time",  "#16A34A"),
        ("Highest GSV Customer", _top_cust,  _finr(_top_cust_gsv),             "#1E3A7B"),
        ("Highest Volume Town",  _top_town,  f"{_top_town_cnt} invoices",      "#1a7a7a"),
        ("Worst Depot",          _worst_dep, f"{_worst_dep_pct:.1f}% on-time", "#DC2626"),
    ]):
        _col.markdown(
            f'<div style="background:#fff;border:1px solid #E2E8F0;border-radius:8px;padding:10px 13px;border-left:3px solid {clr};">'
            f'<div style="font-size:8.5px;font-weight:700;color:#94A3B8;text-transform:uppercase;letter-spacing:.1em;margin-bottom:4px;">{lbl}</div>'
            f'<div style="font-size:13px;font-weight:700;color:#0F172A;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">{val}</div>'
            f'<div style="font-size:9px;color:#94A3B8;margin-top:2px;">{sub}</div>'
            f'</div>', unsafe_allow_html=True)
    st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)

    _sec("Analytics", f"{period} · {_total_n} invoices")
    ch1, ch2 = st.columns(2, gap="small")

    with ch1:
        sc = {
            "Pending":    int(_pend_n)  if _pend_n.isdigit()  else 0,
            "Dispatched": int(_disp_n)  if _disp_n.isdigit()  else 0,
            "Completed":  int(_comp_n)  if _comp_n.isdigit()  else 0,
            "Returned":   int(_ret_n)   if _ret_n.isdigit()   else 0,
            "Cancelled":  int(_canc_n)  if _canc_n.isdigit()  else 0,
        }
        sf = {k: v for k, v in sc.items() if v > 0}
        if sf:
            _pie_colors = {"Pending": "#D97706", "Dispatched": "#1a7a7a", "Completed": "#16A34A",
                           "Returned": "#7C3AED", "Cancelled": "#DC2626"}
            fig1 = go.Figure(go.Pie(
                labels=list(sf.keys()), values=list(sf.values()),
                marker=dict(colors=[_pie_colors[k] for k in sf]),
                hole=0.52, textinfo="percent+label",
                textfont=dict(size=9, color="#1E293B"),
                automargin=True,
                insidetextorientation="horizontal"))
            lay1 = _chart_layout(270)
            lay1.update({"title": {"text": "Invoice Status Mix", "font": {"size": 12, "color": "#1E3A7B"}, "x": 0},
                         "showlegend": False, "margin": {"t": 36, "b": 20, "l": 30, "r": 30}})
            fig1.update_layout(**lay1)
            st.plotly_chart(fig1, use_container_width=True, config=CHART_CFG)

    with ch2:
        def _gsv_for(status_label):
            _sf = _status_cache.get(status_label)
            if _sf is None or _sf.empty or "invoice_value" not in _sf.columns:
                return 0.0
            return float(_sf["invoice_value"].fillna(0).sum())
        gsv_by = {
            "Completed":  _gsv_for("Completed"),
            "Pending":    _gsv_for("Pending"),
            "Dispatched": _gsv_for("Dispatched"),
            "Returned":   _gsv_for("Returned"),
            "Cancelled":  _gsv_for("Cancelled"),
        }
        gsv_f = {k: v for k, v in gsv_by.items() if v > 0}
        if gsv_f:
            _bar_colors = {"Completed": "#16A34A", "Pending": "#D97706", "Dispatched": "#1a7a7a",
                           "Returned": "#7C3AED", "Cancelled": "#DC2626"}
            fig2 = go.Figure(go.Bar(x=list(gsv_f.keys()), y=list(gsv_f.values()),
                marker=dict(color=[_bar_colors[k] for k in gsv_f]), opacity=0.85,
                text=[_finr(v) for v in gsv_f.values()], textposition="outside",
                textfont=dict(size=10, color="#374151"), cliponaxis=False))
            lay2 = _chart_layout(248)
            lay2.update({"title": {"text": "GSV by Status (₹)", "font": {"size": 12, "color": "#1E3A7B"}, "x": 0},
                         "margin": {"t": 32, "b": 16, "l": 8, "r": 16}})
            fig2.update_layout(**lay2); fig2.update_yaxes(visible=False)
            fig2.update_xaxes(tickfont=dict(size=11, color="#374151"))
            st.plotly_chart(fig2, use_container_width=True, config=CHART_CFG)

    st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)

    if not read_only:
        ch3, ch4 = st.columns(2, gap="small")

        with ch3:
            if "town" in _cd.columns:
                tc = _cd["town"].dropna().replace("", pd.NA).dropna().value_counts().head(10).reset_index()
                if not tc.empty:
                    tc.columns = ["t", "n"]; tc = tc.sort_values("n")
                    fig3 = go.Figure(go.Bar(x=tc["n"], y=tc["t"], orientation="h",
                        marker=dict(color="#1E3A7B"), opacity=0.82,
                        text=tc["n"], textposition="outside",
                        textfont=dict(size=10, color="#374151"), cliponaxis=False))
                    lay3 = _chart_layout(270)
                    lay3.update({"title": {"text": "Top Towns", "font": {"size": 12, "color": "#1E3A7B"}, "x": 0},
                                 "margin": {"t": 32, "b": 16, "l": 120, "r": 40}})
                    fig3.update_layout(**lay3); fig3.update_xaxes(visible=False)
                    st.plotly_chart(fig3, use_container_width=True, config=CHART_CFG)

        with ch4:
            if "customer_name" in _cd.columns:
                cc = _cd["customer_name"].dropna().replace("", pd.NA).dropna().value_counts().head(10).reset_index()
                if not cc.empty:
                    cc.columns = ["c", "n"]; cc = cc.sort_values("n")
                    cc["c"] = cc["c"].apply(lambda x: str(x)[:22])
                    fig4 = go.Figure(go.Bar(x=cc["n"], y=cc["c"], orientation="h",
                        marker=dict(color="#1a7a7a"), opacity=0.82,
                        text=cc["n"], textposition="outside",
                        textfont=dict(size=10, color="#374151"), cliponaxis=False))
                    lay4 = _chart_layout(270)
                    lay4.update({"title": {"text": "Top Customers", "font": {"size": 12, "color": "#1E3A7B"}, "x": 0},
                                 "margin": {"t": 32, "b": 16, "l": 140, "r": 40}})
                    fig4.update_layout(**lay4); fig4.update_xaxes(visible=False)
                    st.plotly_chart(fig4, use_container_width=True, config=CHART_CFG)

    else:
        _comp_df = _status_cache.get("Completed")
        if _comp_df is not None and not _comp_df.empty and "total_delay" in _comp_df.columns:
            _dl = _comp_df["total_delay"].fillna(0)

            # ── Step 1: Build SLA summary (analysis-first) ──────────────────
            _sla_labels  = ["On Time / Early", "1 Day Beyond SLA", "2 Days Beyond SLA",
                            "3 Days Beyond SLA", "4 Days Beyond SLA", "Above 4 Days Beyond SLA"]
            _sla_masks   = [_dl <= 0, _dl == 1, _dl == 2, _dl == 3, _dl == 4, _dl >= 5]
            _has_gsv     = "invoice_value" in _comp_df.columns
            _sla_orders  = [int(m.sum()) for m in _sla_masks]
            _sla_gsv     = [float(_comp_df.loc[m, "invoice_value"].fillna(0).sum())
                            if _has_gsv else 0.0 for m in _sla_masks]
            _total_orders = sum(_sla_orders) or 1
            _total_gsv    = sum(_sla_gsv)    or 1
            _sla_pct_ord  = [o / _total_orders * 100 for o in _sla_orders]
            _sla_pct_gsv  = [g / _total_gsv  * 100 for g in _sla_gsv]

            if any(o > 0 for o in _sla_orders):
                # ── Step 2: Charts (derived from summary) ───────────────────
                _ch3, _ch4 = st.columns(2, gap="small")

                with _ch3:
                    if (_comp_df is not None and not _comp_df.empty
                            and "depot" in _comp_df.columns
                            and "total_delay" in _comp_df.columns):
                        _dp_grp = _comp_df.groupby("depot")
                        _dp_rows = []
                        for _dep, _grp in _dp_grp:
                            _dl_vals  = _grp["total_delay"].fillna(0)
                            _cnt      = len(_grp)
                            _avg_dl   = float(_dl_vals.mean())
                            _max_dl   = int(_dl_vals.max())
                            _on_time  = int((_dl_vals <= 0).sum())
                            _dp_rows.append({
                                "depot":    _dep,
                                "count":    _cnt,
                                "avg":      _avg_dl,
                                "max":      _max_dl,
                                "on_time":  _on_time,
                                "ot_pct":   _on_time / _cnt * 100,
                                "bar_x":    max(0.0, _avg_dl),
                            })
                        _dp_df = (pd.DataFrame(_dp_rows)
                                  .sort_values("avg", ascending=True)
                                  .reset_index(drop=True))

                        _n = len(_dp_df)
                        _bar_h = max(270, _n * 42 + 80)

                        # Gradient: index 0 (best/lowest) = green, index n-1 (worst) = red
                        def _rank_color(i, n):
                            if n <= 1:
                                return "#16A34A"
                            t = i / (n - 1)          # 0 = best (green), 1 = worst (red)
                            if t < 0.33:
                                r, g, b = (22 + int((234-22)*t/0.33),
                                           163 - int((163-130)*t/0.33),
                                           74  - int((74-12)*t/0.33))
                            elif t < 0.66:
                                s = (t - 0.33) / 0.33
                                r, g, b = (234 + int((234-220)*s),
                                           130 - int((130-88)*s),
                                           12  + int((12-36)*s))
                            else:
                                s = (t - 0.66) / 0.34
                                r, g, b = (220 + int((220-185)*s),
                                           88  - int((88-28)*s),
                                           36  - int((36-25)*s))
                            return f"rgb({min(255,r)},{max(0,g)},{max(0,b)})"

                        _dp_colors = [_rank_color(i, _n) for i in range(_n)]

                        _bar_labels = [
                            f"  Early ({abs(r.avg):.1f}d)" if r.avg < 0 else f"  {r.avg:.1f} Days"
                            for r in _dp_df.itertuples()
                        ]

                        _cdata_bw = [
                            [int(r.count), round(r.avg, 1), int(r.max), round(r.ot_pct, 1)]
                            for r in _dp_df.itertuples()
                        ]

                        _max_bar = float(_dp_df["bar_x"].max()) or 1.0
                        _fig_bw = go.Figure(go.Bar(
                            x=_dp_df["bar_x"],
                            y=_dp_df["depot"],
                            orientation="h",
                            marker=dict(color=_dp_colors,
                                        line=dict(color="rgba(255,255,255,0.0)", width=0)),
                            opacity=0.92,
                            text=_bar_labels,
                            textposition="outside",
                            textfont=dict(size=10, color="#374151",
                                          family="Inter,Arial,sans-serif"),
                            cliponaxis=False,
                            customdata=_cdata_bw,
                            hovertemplate=(
                                "<b>Depot: %{y}</b><br>"
                                "──────────────────────<br>"
                                "Delivered Orders   : %{customdata[0]}<br>"
                                "Average Delay      : %{customdata[1]} Days<br>"
                                "Maximum Delay      : %{customdata[2]} Days<br>"
                                "On-Time Deliveries : %{customdata[3]:.1f}%"
                                "<extra></extra>"
                            ),
                        ))

                        _lay_bw = _chart_layout(_bar_h)
                        _lay_bw.update({
                            "title": {"text": "Best vs Worst Depots by Avg Delivery Delay",
                                      "font": {"size": 12, "color": "#1E3A7B"}, "x": 0},
                            "bargap": 0.32,
                            "margin": {"t": 36, "b": 16, "l": 56, "r": 16},
                            "xaxis": {"showgrid": False, "visible": False,
                                      "range": [0, _max_bar * 1.55]},
                            "yaxis": {"tickfont":  {"size": 11, "color": "#374151"},
                                      "showgrid": False,
                                      "categoryorder": "array",
                                      "categoryarray": _dp_df["depot"].tolist()},
                            "hoverlabel": {"bgcolor": "#1E293B", "font_color": "#F8FAFC",
                                           "font_size": 11, "align": "left"},
                            "annotations": [{
                                "text": "Worst ← · · · · · · · → Best",
                                "x": 0, "y": 1.0, "xref": "paper", "yref": "paper",
                                "xanchor": "left", "yanchor": "bottom",
                                "showarrow": False,
                                "font": {"size": 9, "color": "#94A3B8"},
                            }],
                        })
                        _fig_bw.update_layout(**_lay_bw)
                        st.plotly_chart(_fig_bw, use_container_width=True, config=CHART_CFG)

                with _ch4:
                    _sla_bar_cats = ["On Time /\nEarly", "1 Day\nBeyond SLA", "2 Days\nBeyond SLA",
                                     "3 Days\nBeyond SLA", "4 Days\nBeyond SLA", "Above 4 Days\nBeyond SLA"]
                    _fig_sla = go.Figure(go.Bar(
                        x=_sla_bar_cats, y=_sla_orders,
                        marker=dict(color="#B91C1C"), opacity=0.88,
                        text=[f"{o} ({p:.0f}%)" for o, p in zip(_sla_orders, _sla_pct_ord)],
                        textposition="outside",
                        textfont=dict(size=10, color="#374151"), cliponaxis=False))
                    _lay_sla = _chart_layout(270)
                    _lay_sla.update({
                        "title": {"text": "Orders vs SLA Breach Severity",
                                  "font": {"size": 12, "color": "#1E3A7B"}, "x": 0},
                        "margin": {"t": 32, "b": 20, "l": 8, "r": 16},
                        "xaxis": {"tickfont": {"size": 9, "color": "#374151"}, "tickangle": 0},
                        "yaxis": {"title": {"text": "Orders", "font": {"size": 10, "color": "#94A3B8"}},
                                  "showgrid": False, "tickfont": {"size": 10, "color": "#94A3B8"}},
                        "bargap": 0.35,
                    })
                    _fig_sla.update_layout(**_lay_sla)
                    st.plotly_chart(_fig_sla, use_container_width=True, config=CHART_CFG)

                # ── Step 3: SLA Summary table ────────────────────────────────
                st.markdown("<div style='height:4px'></div>", unsafe_allow_html=True)
                _th  = "padding:7px 14px;font-size:9px;font-weight:700;color:#475569;text-transform:uppercase;letter-spacing:.07em;background:#F8FAFC;text-align:left;white-space:nowrap;border-bottom:2px solid #E2E8F0;"
                _thr = "padding:7px 14px;font-size:9px;font-weight:700;color:#475569;text-transform:uppercase;letter-spacing:.07em;background:#F8FAFC;text-align:right;white-space:nowrap;border-bottom:2px solid #E2E8F0;"
                _td  = "padding:6px 14px;font-size:12px;color:#0F172A;border-bottom:1px solid #F1F5F9;white-space:nowrap;"
                _tdn = "padding:6px 14px;font-size:12px;font-weight:700;color:#1E3A7B;text-align:right;border-bottom:1px solid #F1F5F9;white-space:nowrap;"
                _tdp = "padding:6px 14px;font-size:12px;color:#64748B;text-align:right;border-bottom:1px solid #F1F5F9;white-space:nowrap;"
                _hdr = (f'<th style="{_th}">SLA Status</th>'
                        f'<th style="{_thr}">Orders</th>'
                        f'<th style="{_thr}">% of Orders</th>')
                if _has_gsv:
                    _hdr += (f'<th style="{_thr}">Invoice Value (₹)</th>'
                             f'<th style="{_thr}">% of Value</th>')
                _rows = ""
                for i, lbl in enumerate(_sla_labels):
                    _rows += f'<tr><td style="{_td}">{lbl}</td>'
                    _rows += f'<td style="{_tdn}">{_sla_orders[i]}</td>'
                    _rows += f'<td style="{_tdp}">{_sla_pct_ord[i]:.1f}%</td>'
                    if _has_gsv:
                        _rows += f'<td style="{_tdn}">{_finr(_sla_gsv[i])}</td>'
                        _rows += f'<td style="{_tdp}">{_sla_pct_gsv[i]:.1f}%</td>'
                    _rows += "</tr>"
                _tot_gsv_str = f'<td style="{_tdn}">{_finr(_total_gsv * (_total_gsv != 1))}</td><td style="{_tdp}">100.0%</td>' if _has_gsv else ""
                _rows += (f'<tr style="background:#F8FAFC;">'
                          f'<td style="padding:6px 14px;font-size:12px;font-weight:700;color:#0F172A;border-top:2px solid #E2E8F0;">Total</td>'
                          f'<td style="padding:6px 14px;font-size:12px;font-weight:700;color:#1E3A7B;text-align:right;border-top:2px solid #E2E8F0;">{sum(_sla_orders)}</td>'
                          f'<td style="padding:6px 14px;font-size:12px;color:#64748B;text-align:right;border-top:2px solid #E2E8F0;">100.0%</td>'
                          f'{_tot_gsv_str}</tr>')
                st.markdown(
                    f'<div style="background:#fff;border:1px solid #E2E8F0;border-radius:10px;overflow:hidden;">'
                    f'<div style="padding:10px 14px 4px;font-size:11px;font-weight:700;color:#1E3A7B;letter-spacing:.04em;">DELAY SEVERITY vs AGREED SLA</div>'
                    f'<div style="overflow-x:auto;">'
                    f'<table style="width:100%;border-collapse:collapse;font-family:Inter,sans-serif;">'
                    f'<thead><tr>{_hdr}</tr></thead>'
                    f'<tbody>{_rows}</tbody></table></div></div>',
                    unsafe_allow_html=True)

                # ── Depot-wise Best & Worst Transporter ─────────────────────
                if (_comp_df is not None and not _comp_df.empty
                        and "depot" in _comp_df.columns
                        and "transporter" in _comp_df.columns
                        and "total_delay" in _comp_df.columns):
                    st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)

                    _tw_css_th  = ("padding:7px 14px;font-size:9px;font-weight:700;color:#475569;"
                                   "text-transform:uppercase;letter-spacing:.07em;background:#F8FAFC;"
                                   "white-space:nowrap;border-bottom:2px solid #E2E8F0;")
                    _tw_css_dep = ("padding:6px 14px;font-size:12px;font-weight:700;color:#1E3A7B;"
                                   "border-bottom:1px solid #F1F5F9;white-space:nowrap;")
                    _tw_css_best= ("padding:6px 14px;font-size:12px;color:#16A34A;font-weight:600;"
                                   "border-bottom:1px solid #F1F5F9;white-space:nowrap;")
                    _tw_css_worst=("padding:6px 14px;font-size:12px;color:#DC2626;font-weight:600;"
                                   "border-bottom:1px solid #F1F5F9;white-space:nowrap;")
                    _tw_css_dly = ("padding:6px 14px;font-size:11px;color:#64748B;"
                                   "border-bottom:1px solid #F1F5F9;white-space:nowrap;")

                    _tw_hdr = (
                        f'<th style="{_tw_css_th}">Depot</th>'
                        f'<th style="{_tw_css_th}">Best Transporter</th>'
                        f'<th style="{_tw_css_th}">Shipments</th>'
                        f'<th style="{_tw_css_th}">On-Time %</th>'
                        f'<th style="{_tw_css_th}">Avg Delay</th>'
                        f'<th style="{_tw_css_th}">Worst Transporter</th>'
                        f'<th style="{_tw_css_th}">Shipments</th>'
                        f'<th style="{_tw_css_th}">On-Time %</th>'
                        f'<th style="{_tw_css_th}">Avg Delay</th>'
                    )

                    _comp_clean = _comp_df[
                        _comp_df["transporter"].notna() &
                        (_comp_df["transporter"].astype(str).str.strip() != "")
                    ].copy()

                    _tw_rows = ""
                    for _dep in sorted(_comp_clean["depot"].dropna().unique()):
                        _dep_t = _comp_clean[_comp_clean["depot"] == _dep]
                        _t_stats = _dep_t.groupby("transporter")["total_delay"].agg(
                            count="count",
                            avg=lambda x: x.fillna(0).mean(),
                            on_time=lambda x: (x.fillna(0) <= 0).sum()
                        ).reset_index()
                        _t_stats["ot_pct"] = _t_stats["on_time"] / _t_stats["count"].clip(lower=1) * 100
                        if _t_stats.empty:
                            continue
                        # Best: highest on-time %, tiebreak by lowest avg delay
                        _t_best = _t_stats.sort_values(["ot_pct", "avg"], ascending=[False, True])
                        _bi = _t_best.iloc[0]
                        # Worst: lowest on-time %, tiebreak by highest avg delay
                        _t_worst = _t_stats.sort_values(["ot_pct", "avg"], ascending=[True, False])
                        _wi = _t_worst.iloc[0]
                        def _dlbl(v):
                            return f"Early ({abs(v):.1f}d)" if v < 0 else ("On-time" if v == 0 else f"{v:.1f}d late")
                        _tw_rows += (
                            f'<tr>'
                            f'<td style="{_tw_css_dep}">{_dep}</td>'
                            f'<td style="{_tw_css_best}">{_bi["transporter"]}</td>'
                            f'<td style="{_tw_css_dly}">{int(_bi["count"])}</td>'
                            f'<td style="{_tw_css_best}">{_bi["ot_pct"]:.0f}%</td>'
                            f'<td style="{_tw_css_dly}">{_dlbl(_bi["avg"])}</td>'
                            f'<td style="{_tw_css_worst}">{_wi["transporter"]}</td>'
                            f'<td style="{_tw_css_dly}">{int(_wi["count"])}</td>'
                            f'<td style="{_tw_css_worst}">{_wi["ot_pct"]:.0f}%</td>'
                            f'<td style="{_tw_css_dly}">{_dlbl(_wi["avg"])}</td>'
                            f'</tr>'
                        )

                    if _tw_rows:
                        st.markdown(
                            f'<div style="background:#fff;border:1px solid #E2E8F0;'
                            f'border-radius:10px;overflow:hidden;">'
                            f'<div style="padding:10px 14px 4px;font-size:11px;font-weight:700;'
                            f'color:#1E3A7B;letter-spacing:.04em;">'
                            f'DEPOT-WISE BEST &amp; WORST TRANSPORTER</div>'
                            f'<div style="overflow-x:auto;">'
                            f'<table style="width:100%;border-collapse:collapse;'
                            f'font-family:Inter,sans-serif;">'
                            f'<thead><tr>{_tw_hdr}</tr></thead>'
                            f'<tbody>{_tw_rows}</tbody></table></div></div>',
                            unsafe_allow_html=True)

    st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)

    if read_only:
        _dw_src = {
            "Pending":    st.session_state.get("pend_cache"),
            "Dispatched": st.session_state.get("disp_cache"),
            "Completed":  st.session_state.get("comp_cache"),
            "Returned":   st.session_state.get("ret_cache"),
            "Cancelled":  st.session_state.get("canc_cache"),
        }
        _dw_src = {
            k: v for k, v in _dw_src.items()
            if v is not None and not (hasattr(v, "empty") and v.empty) and "depot" in v.columns
        }
        _all_depot_codes = sorted({
            dep
            for _df in _dw_src.values()
            for dep in _df["depot"].dropna().replace("", pd.NA).dropna().unique()
        })
        if _dw_src and _all_depot_codes:
            _sec("Depot-wise Overview", f"{len(_all_depot_codes)} depots")

            def _depot_cnt(cache_df, depot):
                return int((cache_df["depot"].fillna("") == depot).sum())

            def _depot_sum(cache_df, depot, col):
                if col not in cache_df.columns: return 0.0
                return float(cache_df.loc[cache_df["depot"].fillna("") == depot, col].fillna(0).sum())

            _dep_rows = []
            for _dep_code in _all_depot_codes:
                _p  = _depot_cnt(_dw_src["Pending"],    _dep_code) if "Pending"    in _dw_src else 0
                _d  = _depot_cnt(_dw_src["Dispatched"], _dep_code) if "Dispatched" in _dw_src else 0
                _c  = _depot_cnt(_dw_src["Completed"],  _dep_code) if "Completed"  in _dw_src else 0
                _r  = _depot_cnt(_dw_src["Returned"],   _dep_code) if "Returned"   in _dw_src else 0
                _cn = _depot_cnt(_dw_src["Cancelled"],  _dep_code) if "Cancelled"  in _dw_src else 0
                _gsv   = sum(_depot_sum(_dw_src[lbl], _dep_code, "invoice_value") for lbl in _dw_src)
                _cases = sum(_depot_sum(_dw_src[lbl], _dep_code, "no_of_cases")   for lbl in _dw_src)
                _dep_rows.append({
                    "Depot":      _dep_code,
                    "Total":      _p + _d + _c + _r + _cn,
                    "Pending":    _p,
                    "Dispatched": _d,
                    "Completed":  _c,
                    "Returned":   _r,
                    "Cancelled":  _cn,
                    "GSV (₹)":   _gsv,
                    "Cases":      _cases,
                })
            _dep_df = pd.DataFrame(_dep_rows).sort_values("Total", ascending=False)

            _th_css = "padding:7px 12px;font-size:9px;font-weight:700;color:#475569;text-transform:uppercase;letter-spacing:.07em;background:#F1F5F9;text-align:left;white-space:nowrap;"
            _td_css = "padding:7px 12px;font-size:12px;color:#0F172A;border-bottom:1px solid #F1F5F9;white-space:nowrap;"
            _td_num = "padding:7px 12px;font-size:12px;font-weight:700;color:#1E3A7B;border-bottom:1px solid #F1F5F9;white-space:nowrap;"
            _cols   = ["Depot","Total","Pending","Dispatched","Completed","Returned","Cancelled","GSV (₹)","Cases"]
            _th_row = "".join(f'<th style="{_th_css}">{c}</th>' for c in _cols)
            _tb_rows = ""
            for _, _r in _dep_df.iterrows():
                _tb_rows += (
                    f'<tr>'
                    f'<td style="{_td_num}">{_r["Depot"]}</td>'
                    f'<td style="{_td_num}">{int(_r["Total"])}</td>'
                    f'<td style="padding:7px 12px;font-size:12px;font-weight:700;color:#D97706;border-bottom:1px solid #F1F5F9;">{int(_r["Pending"])}</td>'
                    f'<td style="padding:7px 12px;font-size:12px;font-weight:700;color:#1a7a7a;border-bottom:1px solid #F1F5F9;">{int(_r["Dispatched"])}</td>'
                    f'<td style="padding:7px 12px;font-size:12px;font-weight:700;color:#16A34A;border-bottom:1px solid #F1F5F9;">{int(_r["Completed"])}</td>'
                    f'<td style="padding:7px 12px;font-size:12px;font-weight:700;color:#7C3AED;border-bottom:1px solid #F1F5F9;">{int(_r["Returned"])}</td>'
                    f'<td style="padding:7px 12px;font-size:12px;font-weight:700;color:#DC2626;border-bottom:1px solid #F1F5F9;">{int(_r["Cancelled"])}</td>'
                    f'<td style="{_td_css}">{_finr(_r["GSV (₹)"])}</td>'
                    f'<td style="{_td_css}">{_r["Cases"]:.0f}</td>'
                    f'</tr>'
                )
            st.markdown(
                f'<div style="border:1px solid #E2E8F0;border-radius:10px;overflow:hidden;margin-bottom:12px;">'
                f'<div style="overflow-x:auto;">'
                f'<table style="width:100%;border-collapse:collapse;font-family:Inter,sans-serif;">'
                f'<thead><tr style="background:#F1F5F9;">{_th_row}</tr></thead>'
                f'<tbody>{_tb_rows}</tbody></table></div></div>',
                unsafe_allow_html=True)

            _dc5, _dc6 = st.columns(2, gap="small")
            with _dc5:
                if "town" in _cd.columns:
                    _tc5 = _cd["town"].dropna().replace("", pd.NA).dropna().value_counts().head(10).reset_index()
                    if not _tc5.empty:
                        _tc5.columns = ["t", "n"]; _tc5 = _tc5.sort_values("n")
                        _fig5 = go.Figure(go.Bar(x=_tc5["n"], y=_tc5["t"], orientation="h",
                            marker=dict(color="#1E3A7B"), opacity=0.82,
                            text=_tc5["n"], textposition="outside",
                            textfont=dict(size=10, color="#374151"), cliponaxis=False))
                        _l5 = _chart_layout(270)
                        _l5.update({"title": {"text": "Top Towns", "font": {"size": 12, "color": "#1E3A7B"}, "x": 0},
                                    "margin": {"t": 32, "b": 16, "l": 120, "r": 40}})
                        _fig5.update_layout(**_l5); _fig5.update_xaxes(visible=False)
                        st.plotly_chart(_fig5, use_container_width=True, config=CHART_CFG)
            with _dc6:
                if "customer_name" in _cd.columns:
                    _cc6 = _cd["customer_name"].dropna().replace("", pd.NA).dropna().value_counts().head(10).reset_index()
                    if not _cc6.empty:
                        _cc6.columns = ["c", "n"]; _cc6 = _cc6.sort_values("n")
                        _cc6["c"] = _cc6["c"].apply(lambda x: str(x)[:22])
                        _fig6 = go.Figure(go.Bar(x=_cc6["n"], y=_cc6["c"], orientation="h",
                            marker=dict(color="#1a7a7a"), opacity=0.82,
                            text=_cc6["n"], textposition="outside",
                            textfont=dict(size=10, color="#374151"), cliponaxis=False))
                        _l6 = _chart_layout(270)
                        _l6.update({"title": {"text": "Top Customers", "font": {"size": 12, "color": "#1E3A7B"}, "x": 0},
                                    "margin": {"t": 32, "b": 16, "l": 140, "r": 40}})
                        _fig6.update_layout(**_l6); _fig6.update_xaxes(visible=False)
                        st.plotly_chart(_fig6, use_container_width=True, config=CHART_CFG)

            st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)


def render_pending(df, read_only=False, ctx=None):
    if not read_only:
        if st.session_state.get("msg"):
            getattr(st, st.session_state.get("msg_type", "info"), st.info)(st.session_state["msg"])
            st.session_state["msg"] = None

    if not read_only and ctx is not None:
        if st.session_state.get("sap_available") is None:
            ctx.sap_check()

    st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

    if df.empty or "status" not in df.columns:
        _no_data("No pending invoices", "✅", "All invoices have been dispatched or completed")
        return

    df_p = df[(df["status"] == "Pending") & (df["dispatch_date"].isna())].copy() if "dispatch_date" in df.columns else df[df["status"] == "Pending"].copy()
    df_p = df_p.sort_values("invoice_date", ascending=False, na_position="last")

    if df_p.empty:
        _no_data("No pending invoices", "✅", "All invoices have been dispatched or completed")
        return

    today = datetime.date.today()

    total_p   = len(df_p)

    _sec("Pending Invoices", f"{total_p} total")

    _sfx = "_ro" if read_only else ""
    filter_depot = "All Depots"
    if read_only:
        _dep_opts_p = ["All Depots"]
        _sess_deps = [d for d in st.session_state.get("depots", []) if d]
        _data_deps_p = df_p["depot"].dropna().replace("", pd.NA).dropna().unique().tolist() if "depot" in df_p.columns else []
        _all_deps_p = sorted(set(_sess_deps) | set(_data_deps_p))
        if _all_deps_p:
            _dep_opts_p = ["All Depots"] + _all_deps_p
        fc1, fc_dep, fc2, fc4, fc5 = st.columns([2, 1.2, 1.5, 1.5, 1.2])
    else:
        fc1, fc2, fc4, fc5 = st.columns([2, 1.5, 1.5, 1.2])
    with fc1:
        srch = st.text_input("🔍 Search", key=f"ps{_sfx}",
            placeholder="Invoice · Customer · Town · Route Code · Customer Code",
            label_visibility="collapsed")
    if read_only:
        with fc_dep:
            filter_depot = st.selectbox("Depot", _dep_opts_p, key=f"pf_depot{_sfx}", label_visibility="collapsed")
    with fc2:
        town_opts = ["All Towns"] + sorted(df_p["town"].dropna().unique().tolist())
        filter_town = st.selectbox("Town", town_opts, key=f"pf_town{_sfx}", label_visibility="collapsed")
    with fc4:
        filter_group = st.selectbox("Group By", [
            "None", "Town", "Customer Name", "Route Code"
        ], key=f"pf_group{_sfx}", label_visibility="collapsed")
    with fc5:
        show_all = st.toggle("Show All", key=f"pf_all{_sfx}", value=False)

    _fkey = f"{srch}|{filter_depot}|{filter_town}|{filter_group}"
    if st.session_state.get(f"_fh_pend{_sfx}") != _fkey:
        st.session_state[f"_fh_pend{_sfx}"] = _fkey
        st.session_state[f"_shpg_pending{_sfx}"] = 1

    ds = df_p.copy()
    if srch:
        m = (ds["invoice_no"].astype(str).str.contains(srch, case=False, na=False)
             | ds["customer_id"].astype(str).str.contains(srch, case=False, na=False)
             | ds["customer_name"].astype(str).str.contains(srch, case=False, na=False)
             | ds["town"].astype(str).str.contains(srch, case=False, na=False)
             | ds["route_code"].astype(str).str.contains(srch, case=False, na=False))
        ds = ds[m]
    if filter_depot != "All Depots" and "depot" in ds.columns:
        ds = ds[ds["depot"].fillna("") == filter_depot]
    if filter_town != "All Towns": ds = ds[ds["town"].fillna("") == filter_town]

    gsv_p    = float(ds["invoice_value"].fillna(0).sum())
    cases_p  = float(ds["no_of_cases"].fillna(0).sum())
    towns_p  = ds["town"].nunique() if "town" in ds.columns else 0
    _total_inv_p = _inv_total_for_depot(filter_depot)
    pk1, pk2, pk3, pk4 = st.columns(4)
    pk1.markdown(_kpi("⏳", "Pending",      f"{len(ds)}/{_total_inv_p}", "#D97706"), unsafe_allow_html=True)
    pk2.markdown(_kpi("📦", "Total Cases",  f"{cases_p:.0f}",            "#1a7a7a"), unsafe_allow_html=True)
    pk3.markdown(_kpi("💰", "GSV",          _finr(gsv_p),                "#D97706"), unsafe_allow_html=True)
    pk4.markdown(_kpi("📍", "Towns",        str(towns_p),                "#1E3A7B"), unsafe_allow_html=True)
    st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)

    if ds.empty: _no_data("No invoices match", "🔍"); return

    def _render_rows(df_slice, offset=0, grp_idx=""):
        page_ds = df_slice if show_all else _pg_controls(f"pending{_sfx}{grp_idx}", df_slice, page_size=7)
        for loop_idx, (_, row) in enumerate(page_ds.iterrows()):
            inv       = str(row.get("invoice_no", "—"))
            depot_p   = _sv(row.get("depot", ""))
            town      = _sv(row.get("town", ""))
            cust      = _sv(row.get("customer_name", ""))
            inv_dt    = _to_date(row.get("invoice_date"))
            val_s     = _finr(row.get("invoice_value", 0))
            src       = row.get("source", "")
            _idx_key = f"{offset+loop_idx}"
            _edd_p    = _to_date(row.get("edd"))
            if _edd_p:
                _edd_p_s   = _fd(_edd_p)
                _edd_p_css = ("color:#DC2626;font-weight:700;" if _edd_p < today else
                              "color:#D97706;font-weight:700;" if _edd_p == today else
                              "color:#1E3A7B;font-weight:700;")
            else:
                _edd_p_s = "—"; _edd_p_css = "color:#9CA3AF;"

            if src == "sap_excel":
                src_badge = '<span style="background:#FFFBEB;color:#92400E;font-size:9px;padding:1px 6px;border-radius:3px;font-weight:700;margin-left:6px;">XLS</span>'
            elif src == "sap_live":
                src_badge = '<span style="background:#EFF6FF;color:#1D4ED8;font-size:9px;padding:1px 6px;border-radius:3px;font-weight:700;margin-left:6px;">LIVE</span>'
            else:
                src_badge = ""
            card_border = "1px solid #E2E8F0"
            card_bg     = "#fff"

            st.markdown(
                f'<div style="background:{card_bg};border:{card_border};border-radius:8px;'
                f'overflow:hidden;margin-bottom:3px;box-shadow:0 1px 3px rgba(0,0,0,.04);">'
                f'<div style="background:#F8FAFF;border-bottom:1px solid #E4E7EC;padding:9px 14px;'
                f'display:grid;grid-template-columns:1.6fr 0.9fr 1.1fr 1.8fr 1fr 0.9fr;align-items:center;gap:8px;">'
                f'<div><div style="font-size:9px;color:#6B7280;font-weight:700;text-transform:uppercase;letter-spacing:.07em;margin-bottom:2px;">Invoice No</div>'
                f'<div style="font-size:13px;font-weight:800;color:#0F172A;">{inv}{src_badge}'
                + (f'<span style="background:#EEF3FF;color:#1E3A7B;font-size:9px;padding:1px 6px;border-radius:3px;font-weight:700;margin-left:4px;">{depot_p}</span>' if depot_p else '')
                + f'</div></div>'
                f'<div><div style="font-size:9px;color:#6B7280;font-weight:700;text-transform:uppercase;letter-spacing:.07em;margin-bottom:2px;">Invoice Date</div>'
                f'<div style="font-size:12px;font-weight:600;color:#374151;">{_fd(inv_dt)}</div></div>'
                f'<div><div style="font-size:9px;color:#6B7280;font-weight:700;text-transform:uppercase;letter-spacing:.07em;margin-bottom:2px;">Value</div>'
                f'<div style="font-size:13px;font-weight:700;color:#D97706;">{val_s}</div></div>'
                f'<div><div style="font-size:9px;color:#6B7280;font-weight:700;text-transform:uppercase;letter-spacing:.07em;margin-bottom:2px;">Customer</div>'
                f'<div style="font-size:12px;font-weight:600;color:#111827;">{cust[:26] or "—"}</div></div>'
                f'<div><div style="font-size:9px;color:#6B7280;font-weight:700;text-transform:uppercase;letter-spacing:.07em;margin-bottom:2px;">Town</div>'
                f'<div style="font-size:12px;font-weight:700;color:#1E3A7B;">{town or "—"}</div></div>'
                f'<div><div style="font-size:9px;color:#6B7280;font-weight:700;text-transform:uppercase;letter-spacing:.07em;margin-bottom:2px;">EDD</div>'
                f'<div style="font-size:12px;{_edd_p_css}">{_edd_p_s}</div></div>'
                f'</div>'
                f'</div>',
                unsafe_allow_html=True)

            def _detail_table():
                detail_rows = [
                    ("Customer ID",    _sv(row.get("customer_id", ""))),
                    ("Channel",        _sv(row.get("channel", ""))),
                    ("Division",       _sv(row.get("division", ""))),
                    ("Cases / Weight", _fmt_cw(row.get("no_of_cases"), row.get("gross_weight_kg"))),
                    ("Order Date",     _fd(_to_date(row.get("order_receiving_date")))),
                    ("Payment Date",   _fd(_to_date(row.get("payment_receiving_date")))),
                    ("Distance",       f'{_sfloat(row.get("distance_km")):.0f} km' if _sfloat(row.get("distance_km")) else "—"),
                    ("Route Code",     _sv(row.get("route_code", "")) or "—"),
                ]
                rows_html = ""
                for i2, (lbl, val) in enumerate(detail_rows):
                    bg = "#fff" if i2 % 2 == 0 else "#F8FAFF"
                    rows_html += (f'<tr style="background:{bg};">'
                        f'<td style="padding:6px 12px;font-size:10px;font-weight:700;color:#6B7280;text-transform:uppercase;letter-spacing:.06em;width:40%;border-bottom:1px solid #F1F5F9;">{lbl}</td>'
                        f'<td style="padding:6px 12px;font-size:11px;color:#111827;border-bottom:1px solid #F1F5F9;">{val or "—"}</td></tr>')
                st.markdown(f'<div style="border:1px solid #E5E7EB;border-radius:6px;overflow:hidden;">'
                            f'<table style="width:100%;border-collapse:collapse;"><tbody>{rows_html}</tbody></table></div>',
                            unsafe_allow_html=True)

            if read_only:
                with st.expander("▾ Details", expanded=False):
                    _detail_table()

            if not read_only and ctx is not None:
                inv_dt_p   = _to_date(row.get("invoice_date"))
                _sh_action = st.session_state.get(f"_sh_do_{inv}")

                if _sh_action == "cancel":
                    uid_c = f"shcan_{_idx_key}"
                    st.markdown(_modal_css(uid_c, "520px"), unsafe_allow_html=True)
                    with st.form(key=f"sh_canf_{inv}_{_idx_key}", clear_on_submit=False):
                        st.markdown(
                            f'<div class="mi_{uid_c}"></div>'
                            f'<div style="display:flex;align-items:center;gap:10px;margin-bottom:4px;">'
                            f'<div style="background:#FEF2F2;border-radius:8px;width:38px;height:38px;flex-shrink:0;'
                            f'display:flex;align-items:center;justify-content:center;font-size:20px;">✕</div>'
                            f'<div><div style="font-size:16px;font-weight:800;color:#B91C1C;">Cancel Invoice</div>'
                            f'<div style="font-size:11px;color:#6B7280;">Invoice · {inv}</div>'
                            f'</div></div>'
                            f'<div style="height:1px;background:#E5E7EB;margin:14px 0 16px;"></div>',
                            unsafe_allow_html=True)
                        can_dt  = st.date_input("Cancel Date ✶", value=today,
                                                min_value=inv_dt_p or today, max_value=today,
                                                key=f"sh_candt_{inv}_{_idx_key}")
                        can_rsn = st.text_area("Reason ✶", placeholder="Enter reason for cancelling…",
                                               height=90, key=f"sh_canrsn_{inv}_{_idx_key}")
                        _, cf1, cf2 = st.columns([4, 2, 2])
                        with cf1: _cc_btn = st.form_submit_button("✕ Close", use_container_width=True)
                        with cf2: _cd_btn = st.form_submit_button("💾 Save",  use_container_width=True, type="primary")
                    if _cc_btn:
                        st.session_state[f"_sh_do_{inv}"] = None; st.session_state["active_tab"] = 1; st.rerun()
                    if _cd_btn:
                        _crsn = st.session_state.get(f"sh_canrsn_{inv}_{_idx_key}", "").strip()
                        if not _crsn:
                            st.session_state["msg"] = "Please enter a reason."
                            st.session_state["msg_type"] = "error"
                        else:
                            _cdt = st.session_state.get(f"sh_candt_{inv}_{_idx_key}", today)
                            res = ctx.PATCH(f"/invoices/{inv}", {
                                "status": "Cancelled",
                                "cancel_date": (_cdt.isoformat() if hasattr(_cdt, "isoformat") else str(_cdt)),
                                "cancel_reason": _crsn
                            })
                            if res and res.get("success"):
                                st.session_state[f"_sh_do_{inv}"] = None
                                st.session_state["msg"] = f"✓ {inv} cancelled"
                                st.session_state["msg_type"] = "success"
                                _ic = st.session_state.get("inv_cache")
                                if _ic is not None and not _ic.empty and "invoice_no" in _ic.columns:
                                    _ic = _ic.copy()
                                    _ic.loc[_ic["invoice_no"] == inv, "status"] = "Cancelled"
                                    st.session_state["inv_cache"] = _ic
                                else:
                                    st.session_state.pop("inv_cache", None)
                                st.session_state["pend_cache"] = None
                                st.session_state["canc_cache"] = None
                            else:
                                _err = res.get("error", "") if res else ""
                                st.session_state["msg"] = f"Failed to cancel {inv}. {_err}".strip()
                                st.session_state["msg_type"] = "error"
                                st.session_state[f"_sh_do_{inv}"] = None
                        st.session_state["active_tab"] = 1; st.rerun()

                elif _sh_action == "dispatch":
                    uid_d = f"shdisp_{inv}"
                    st.markdown(_modal_css(uid_d, "560px"), unsafe_allow_html=True)
                    depot_no_d  = st.session_state.get("depot_number", "")
                    _cur_t      = _sv(row.get("transporter", ""))
                    _route_code = _sv(row.get("route_code", ""))
                    try:
                        from sap import get_transporters
                        _trans_opts = get_transporters(_route_code)
                    except Exception:
                        _trans_opts = []

                    _ddl_opts = ["— Select Transporter —"] + _trans_opts
                    _ddl_idx  = (_ddl_opts.index(_cur_t) if _cur_t in _ddl_opts else 0)

                    with st.form(key=f"sh_dispf_{inv}", clear_on_submit=False):
                        _inv_date_s = _fd(inv_dt_p) if inv_dt_p else "—"
                        _cust_s = _sv(row.get("customer_name", ""))
                        _town_s = _sv(row.get("town", ""))
                        st.markdown(
                            f'<div class="mi_{uid_d}"></div>'
                            f'<div style="display:flex;align-items:center;gap:10px;margin-bottom:4px;">'
                            f'<div style="background:#F0FDF4;border-radius:8px;width:38px;height:38px;'
                            f'flex-shrink:0;display:flex;align-items:center;justify-content:center;font-size:20px;">🚚</div>'
                            f'<div><div style="font-size:15px;font-weight:800;color:#15803D;">Dispatch Invoice</div>'
                            f'<div style="font-size:11px;color:#6B7280;">'
                            f'Invoice · <strong>{inv}</strong> &nbsp;·&nbsp; {_fmt_cw(row.get("no_of_cases"), row.get("gross_weight_kg"))}'
                            f'</div>'
                            f'<div style="font-size:11px;color:#475569;margin-top:2px;">'
                            f'Date: <strong>{_inv_date_s}</strong> &nbsp;·&nbsp; {_cust_s}, {_town_s}'
                            f'</div></div></div>'
                            f'<div style="height:1px;background:#E5E7EB;margin:12px 0 14px;"></div>',
                            unsafe_allow_html=True)
                        _disp_errs = st.session_state.pop(f"disp_errs_{inv}", [])
                        if _disp_errs:
                            st.error(" · ".join(_disp_errs))
                        dc1, dc2 = st.columns(2)
                        with dc1:
                            nd = st.date_input("Dispatch Date ✶", value=today,
                                               min_value=inv_dt_p or today, max_value=today,
                                               key=f"sh_dd_{inv}")
                        with dc2:
                            nl = st.text_input("LR Number ✶", value=_sv(row.get("lr_no", "")),
                                               placeholder="Enter LR number", key=f"sh_lr_{inv}")
                        dv1, dv2 = st.columns(2)
                        with dv1:
                            veh_type = st.selectbox("Vehicle Type ✶",
                                ["— Select —", "FTL (Full Truck Load)", "PTL (Part Truck Load)", "Trip"],
                                key=f"sh_vtype_{inv}")
                        with dv2:
                            _is_ftl_trip = veh_type in ("FTL (Full Truck Load)", "Trip")
                            _vlbl = "Vehicle No ✶" if _is_ftl_trip else "Vehicle No"
                            _vph  = "e.g. WB12AB3456 or NA" if _is_ftl_trip else "e.g. WB12AB3456"
                            nv = st.text_input(_vlbl, value=_sv(row.get("vehicle_no", "")),
                                               placeholder=_vph, key=f"sh_veh_{inv}")
                        dt1, dt2 = st.columns([3, 2])
                        with dt1:
                            nt_sel = st.selectbox(
                                "Transporter ✶",
                                options=_ddl_opts,
                                index=_ddl_idx,
                                key=f"sh_ttxt_{inv}",
                            )
                        with dt2:
                            nc = st.number_input("Cases ✶", value=float(row.get("no_of_cases", 0) or 0),
                                                 min_value=0.0, step=0.5, format="%.2f",
                                                 key=f"sh_nc_{inv}")
                        st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)
                        bf1, bf2 = st.columns(2)
                        with bf1: _dc_btn = st.form_submit_button("✕ Cancel", use_container_width=True)
                        with bf2: _dd_btn = st.form_submit_button("🚚 Dispatch", use_container_width=True, type="primary")

                    if _dc_btn:
                        st.session_state[f"_sh_do_{inv}"] = None
                        st.session_state["active_tab"] = 1; st.rerun()
                    if _dd_btn:
                        _vtype  = st.session_state.get(f"sh_vtype_{inv}", "— Select —")
                        _final_v = st.session_state.get(f"sh_veh_{inv}", "").strip()
                        _nl     = st.session_state.get(f"sh_lr_{inv}", "").strip()
                        _nd     = st.session_state.get(f"sh_dd_{inv}", today)
                        _nc     = st.session_state.get(f"sh_nc_{inv}", 0.0)
                        _raw_t  = st.session_state.get(f"sh_ttxt_{inv}", "")
                        final_t = "" if _raw_t == "— Select Transporter —" else _raw_t.strip()
                        errs = []
                        if not _nd: errs.append("Dispatch Date required.")
                        elif inv_dt_p and _nd < inv_dt_p: errs.append(f"Date before Invoice Date ({_fd(inv_dt_p)}).")
                        if not _nl: errs.append("LR Number required.")
                        if _vtype == "— Select —": errs.append("Vehicle Type required.")
                        if _vtype in ("FTL (Full Truck Load)", "Trip") and not _final_v:
                            errs.append("Vehicle No is required for FTL/Trip — enter the vehicle number or 'NA' if not available.")
                        if not final_t: errs.append("Transporter required.")
                        if errs:
                            st.session_state[f"disp_errs_{inv}"] = errs
                            st.rerun()
                        res = ctx.PATCH(f"/invoices/{inv}", {
                            "dispatch_date": (_nd.isoformat() if hasattr(_nd, "isoformat") else str(_nd)),
                            "lr_no":         _nl,
                            "transporter":   final_t,
                            "vehicle_type":  _vtype if _vtype != "— Select —" else "",
                            "vehicle_no":    _final_v,
                            "no_of_cases":   round(float(_nc), 2),
                            "status":        "Pending"
                        })
                        if res and res.get("success"):
                            st.session_state[f"_sh_do_{inv}"] = None
                            _vt_s = {"FTL (Full Truck Load)": "FTL", "PTL (Part Truck Load)": "PTL",
                                     "Trip": "Trip"}.get(_vtype, _vtype)
                            st.session_state["msg"] = f"✓ {inv} dispatched via {final_t} [{_vt_s}]"
                            st.session_state["msg_type"] = "success"
                            _ic = st.session_state.get("inv_cache")
                            if _ic is not None and not _ic.empty and "invoice_no" in _ic.columns:
                                _ic = _ic.copy()
                                _ic.loc[_ic["invoice_no"] == inv, "status"] = "Dispatched"
                                st.session_state["inv_cache"] = _ic
                            else:
                                st.session_state.pop("inv_cache", None)
                            st.session_state["pend_cache"] = None
                            st.session_state["disp_cache"] = None
                        else:
                            _err = res.get("error", "") if res else ""
                            st.session_state["msg"] = f"Failed to dispatch {inv}. {_err}".strip()
                            st.session_state["msg_type"] = "error"
                            st.session_state[f"_sh_do_{inv}"] = None
                        st.session_state["active_tab"] = 1; st.rerun()

                else:
                    _dk = f"di_btn_{inv}_{_idx_key}"
                    _ck = f"ci_btn_{inv}_{_idx_key}"
                    ab1, ab2, ab3 = st.columns([3, 1.2, 1.2])
                    with ab1:
                        with st.expander("▾ Details", expanded=False):
                            _detail_table()
                    with ab2:
                        st.markdown(
                            f'<style>#{_dk} button{{background:#F0FDF4!important;border:1.5px solid #BBF7D0!important;'
                            f'color:#15803D!important;font-size:11px!important;font-weight:700!important;'
                            f'border-radius:6px!important;height:34px!important;width:100%!important;}}'
                            f'#{_dk} button:hover{{background:#16A34A!important;color:#fff!important;}}</style>'
                            f'<div id="{_dk}"></div>', unsafe_allow_html=True)
                        _disp_click = st.button("🚚 Dispatch", key=f"_sh_disp_{inv}_{_idx_key}", use_container_width=True)
                    with ab3:
                        st.markdown(
                            f'<style>#{_ck} button{{background:#FEF2F2!important;border:1.5px solid #FECACA!important;'
                            f'color:#B91C1C!important;font-size:11px!important;font-weight:700!important;'
                            f'border-radius:6px!important;height:34px!important;width:100%!important;'
                            f'padding:0 6px!important;white-space:nowrap!important;}}'
                            f'#{_ck} button:hover{{background:#DC2626!important;color:#fff!important;}}</style>'
                            f'<div id="{_ck}"></div>', unsafe_allow_html=True)
                        _can_click = st.button("✕ Cancel", key=f"_sh_can_{inv}_{_idx_key}", use_container_width=True)
                    if _disp_click:
                        st.session_state[f"_sh_do_{inv}"] = "dispatch"; st.rerun()
                    if _can_click:
                        st.session_state[f"_sh_do_{inv}"] = "cancel";   st.rerun()

            elif not read_only:
                ab2, ab3 = st.columns([1, 1])
                with ab2:
                    st.button("🚚 Dispatch", key=f"_sh_disp_{inv}_{offset+loop_idx}",
                              use_container_width=True, disabled=True)
                with ab3:
                    st.button("✕ Cancel", key=f"_sh_can_{inv}_{offset+loop_idx}",
                              use_container_width=True, disabled=True)


    if filter_group == "None":
        _render_rows(ds, 0)
    else:
        _group_col = {
            "Town":          "town",
            "Customer Name": "customer_name",
            "Route Code":    "route_code",
        }.get(filter_group, "town")
        ds["_gval"] = ds[_group_col].fillna("Unknown").astype(str)
        _off = 0
        for _gi, gval in enumerate(sorted(ds["_gval"].unique())):
            gdf = ds[ds["_gval"] == gval]
            st.markdown(
                f'<div style="background:#EEF3FF;border:1px solid #C7D7FD;border-radius:6px;'
                f'padding:8px 14px;margin:10px 0 6px;display:flex;align-items:center;justify-content:space-between;">'
                f'<span style="font-size:12px;font-weight:800;color:#1E3A7B;">{gval}</span>'
                f'<span style="background:#1E3A7B;color:#fff;font-size:11px;font-weight:700;padding:2px 10px;border-radius:12px;">{len(gdf)}</span></div>',
                unsafe_allow_html=True)
            _render_rows(gdf, _off, grp_idx=f"_g{_gi}")
            _off += len(gdf)




def render_sap_dispatched(df, ctx=None):
    """Dispatch tab — data comes directly from InvoiceDispSet (SAP). No status filtering."""
    if df is None or df.empty:
        _no_data("No dispatched invoices", "🚚", "Dispatch records from SAP will appear here")
        return
    dd = df.copy()

    if st.session_state.get("msg"):
        getattr(st, st.session_state.get("msg_type", "info"), st.info)(st.session_state["msg"])
        st.session_state["msg"] = None

    today = datetime.date.today()

    st.markdown("""<style>
    .dt-wrap { border:1px solid #E2E8F0; border-radius:0 10px 10px 0; overflow:hidden; box-shadow:0 1px 5px rgba(15,23,42,.05); background:#fff; }
    .dt-scroll { overflow-x:auto; -webkit-overflow-scrolling:touch; }
    .dt-scroll::-webkit-scrollbar { height:5px; }
    .dt-scroll::-webkit-scrollbar-thumb { background:#CBD5E1; border-radius:3px; }
    .dt-badge { display:inline-block; font-size:9px; font-weight:700; padding:2px 8px; border-radius:10px; letter-spacing:.04em; white-space:nowrap; border:1px solid; }
    .dt-abar { display:flex; align-items:center; gap:8px; background:#F8FAFF; border:1px solid #E2E8F0; border-radius:8px; padding:5px 10px; margin-bottom:8px; min-height:36px; }
    .dt-abar-lbl  { font-size:9px;font-weight:700;color:#94A3B8;text-transform:uppercase;letter-spacing:.07em;white-space:nowrap;flex-shrink:0; }
    .dt-abar-chip { font-size:11px;font-weight:700;color:#1E40AF;background:#EFF6FF;border:1px solid #BFDBFE;border-radius:5px;padding:2px 9px;white-space:nowrap; }
    .dt-abar-hint { font-size:11px;color:#94A3B8;font-style:italic; }
    div[data-testid="stHorizontalBlock"].disp-lr > div:first-child { min-width:52px !important; max-width:52px !important; flex:0 0 52px !important; padding:0 !important; }
    div[data-testid="stHorizontalBlock"].disp-lr > div:last-child { flex:1 1 auto !important; padding:0 !important; min-width:0; }
    div[data-testid="stHorizontalBlock"].disp-lr { gap:0 !important; align-items:stretch !important; margin:0 !important; }
    [data-testid="stRadio"] [data-testid="stWidgetLabel"] { display:none !important; }
    [data-testid="stRadio"] [data-testid="stRadioGroup"] { gap:0 !important; }
    [data-testid="stRadio"] label[data-baseweb="radio"] { height:37px !important; min-height:37px !important; width:52px !important; display:flex !important; align-items:center !important; justify-content:center !important; padding:0 !important; margin:0 !important; background:#ffffff !important; border-bottom:1px solid #F1F5F9 !important; cursor:pointer !important; }
    [data-testid="stRadio"] label[data-baseweb="radio"]:hover { background:#EFF6FF !important; }
    [data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked) { background:#DBEAFE !important; }
    [data-testid="stRadio"] label[data-baseweb="radio"] > div:last-child { display:none !important; }
    [data-testid="stRadio"] input[type="radio"] { width:15px !important; height:15px !important; accent-color:#1E40AF !important; cursor:pointer !important; }
    </style>""", unsafe_allow_html=True)

    def _row_edd(row):
        return _to_date(row.get("edd"))

    dd["_edd"] = dd.apply(_row_edd, axis=1)

    _d_read_only = st.session_state.get("read_only", False)
    filter_depot_d = "All Depots"
    if _d_read_only:
        _dep_opts_d = ["All Depots"]
        _sess_deps_d = [d for d in st.session_state.get("depots", []) if d]
        _data_deps_d = dd["depot"].dropna().replace("", pd.NA).dropna().unique().tolist() if "depot" in dd.columns else []
        _all_deps_d = sorted(set(_sess_deps_d) | set(_data_deps_d))
        if _all_deps_d:
            _dep_opts_d = ["All Depots"] + _all_deps_d
        fc1, fc_dep_d, fc2, fc3 = st.columns([3, 1.2, 1.5, 1])
    else:
        fc1, fc2, fc3 = st.columns([3, 1.5, 1])
    with fc1:
        srch = st.text_input("", key="sap_disp_srch",
            placeholder="🔍  Invoice · Customer · Town · LR No · Transporter · Vehicle No",
            label_visibility="collapsed")
    if _d_read_only:
        with fc_dep_d:
            filter_depot_d = st.selectbox("Depot", _dep_opts_d, key="sap_disp_depot", label_visibility="collapsed")
    with fc2:
        sort_col = st.selectbox("Sort", [
            "Dispatch Date ↓", "Dispatch Date ↑", "EDD ↑ (urgent first)",
            "EDD ↓", "Invoice No", "Customer", "Value ↓",
        ], key="sap_disp_sort", label_visibility="collapsed")
    with fc3:
        pg_size = st.selectbox("Rows", [25, 50, 100], key="sap_disp_pgsize", label_visibility="collapsed")

    ds = dd.copy()
    if filter_depot_d != "All Depots" and "depot" in ds.columns:
        ds = ds[ds["depot"].fillna("") == filter_depot_d]
    if srch:
        sl = srch.strip().lower()
        mask = (
            ds["invoice_no"].astype(str).str.lower().str.contains(sl, na=False)
            | ds["customer_name"].astype(str).str.lower().str.contains(sl, na=False)
            | ds["town"].astype(str).str.lower().str.contains(sl, na=False)
            | ds["lr_no"].astype(str).str.lower().str.contains(sl, na=False)
            | ds["transporter"].astype(str).str.lower().str.contains(sl, na=False)
            | ds["vehicle_no"].astype(str).str.lower().str.contains(sl, na=False)
        )
        ds = ds[mask]

    _sort_map = {
        "Dispatch Date ↓":      ("dispatch_date", False),
        "Dispatch Date ↑":      ("dispatch_date", True),
        "EDD ↑ (urgent first)": ("_edd",          True),
        "EDD ↓":                ("_edd",           False),
        "Invoice No":           ("invoice_no",     True),
        "Customer":             ("customer_name",  True),
        "Value ↓":              ("invoice_value",  False),
    }
    _sc, _asc = _sort_map.get(sort_col, ("dispatch_date", False))
    ds = ds.sort_values(_sc, ascending=_asc, na_position="last")

    _total_inv_d  = _inv_total_for_depot(filter_depot_d)
    _gsv_d        = float(ds["invoice_value"].fillna(0).sum()) if "invoice_value" in ds.columns else 0.0
    _cases_d      = float(ds["no_of_cases"].fillna(0).sum()) if "no_of_cases" in ds.columns else 0.0
    dk1, dk2, dk3 = st.columns(3)
    dk1.markdown(_kpi("🚚", "Dispatched",  f"{len(ds)}/{_total_inv_d}", "#1a7a7a"), unsafe_allow_html=True)
    dk2.markdown(_kpi("📦", "Total Cases", f"{_cases_d:.0f}",           "#1E3A7B"), unsafe_allow_html=True)
    dk3.markdown(_kpi("💰", "GSV",         _finr(_gsv_d),               "#D97706"), unsafe_allow_html=True)
    st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)

    _pk = "sap_disp_pg"
    if _pk not in st.session_state:
        st.session_state[_pk] = 1
    _total = len(ds)
    _pages = max(1, (_total + pg_size - 1) // pg_size)
    if st.session_state[_pk] > _pages:
        st.session_state[_pk] = 1
    _rs = (st.session_state[_pk] - 1) * pg_size
    _re = min(_rs + pg_size, _total)
    page_ds = ds.iloc[_rs:_re].reset_index(drop=True)

    _sel_key = "sap_disp_sel"
    if _sel_key not in st.session_state:
        st.session_state[_sel_key] = None
    _page_invs = [str(r.get("invoice_no", "—")) for _, r in page_ds.iterrows()]
    if st.session_state[_sel_key] not in _page_invs:
        st.session_state[_sel_key] = None
    _sel_inv = st.session_state[_sel_key]

    _gsv = float(ds["invoice_value"].fillna(0).sum()) if "invoice_value" in ds.columns else 0.0
    st.markdown(
        f'<div style="display:flex;align-items:center;padding:4px 2px 6px;">'
        f'<span style="font-size:11px;color:#6B7280;">Showing '
        f'<strong style="color:#1E3A7B;">{_rs+1}–{_re}</strong> of '
        f'<strong style="color:#1E3A7B;">{_total}</strong> invoices</span>'
        f'<span style="margin-left:auto;font-size:11px;color:#6B7280;">'
        f'Total GSV: <strong style="color:#D97706;">{_finr(_gsv)}</strong></span>'
        f'</div>', unsafe_allow_html=True)

    if ctx is not None and any(st.session_state.get(f"dp_pod_{i}") for i in _page_invs):
        for ri, row in page_ds.iterrows():
            inv    = str(row.get("invoice_no", "—"))
            inv_dt = _to_date(row.get("invoice_date"))
            disp_d = _to_date(row.get("dispatch_date"))
            _gdi   = _rs * 1000 + ri
            if st.session_state.get(f"dp_pod_{inv}"):
                _confirm_delivery_modal(
                    inv=inv, ctx=ctx, disp_d=disp_d, inv_dt=inv_dt,
                    sel_key=_sel_key,
                    caches_to_clear=("disp_cache", "comp_cache", "inv_cache"),
                    gdi=_gdi,
                    deselect_keys=("sap_disp_radio",),
                )

    if ctx is not None and any(st.session_state.get(f"dp_canc_{i}") for i in _page_invs):
        for ri, row in page_ds.iterrows():
            inv    = str(row.get("invoice_no", "—"))
            disp_d = _to_date(row.get("dispatch_date"))
            _gdi   = _rs * 1000 + ri
            if st.session_state.get(f"dp_canc_{inv}"):
                _dispatch_cancel_modal(
                    inv=inv, ctx=ctx, disp_d=disp_d,
                    sel_key=_sel_key,
                    gdi=_gdi,
                    deselect_keys=("sap_disp_radio",),
                )

    if ctx is not None:
        _chip = (f"📄 {_sel_inv}" if _sel_inv else None)
        _chip_html = f'<span class="dt-abar-chip">{_chip}</span>' if _chip else '<span class="dt-abar-hint">Select an invoice to act on it</span>'
        ab0, ab1, ab2 = st.columns([5, 0.75, 0.75])
        with ab0:
            st.markdown(
                f'<div class="dt-abar"><span class="dt-abar-lbl">{"Selected" if _chip else "Actions"}</span>'
                f'{_chip_html}'
                f'</div>', unsafe_allow_html=True)
        with ab1:
            if st.button("✓ Deliver", key="sap_ab_deliver", use_container_width=True, disabled=(_sel_inv is None)):
                if not st.session_state.get(f"dp_pod_{_sel_inv}"):
                    st.session_state[f"dp_pod_{_sel_inv}"] = True
                    st.session_state[f"dp_ret_{_sel_inv}"] = False
                    st.rerun()
        with ab2:
            if st.button("✕ Cancel", key="sap_ab_cancel", use_container_width=True, disabled=(_sel_inv is None)):
                if not st.session_state.get(f"dp_canc_{_sel_inv}"):
                    st.session_state[f"dp_canc_{_sel_inv}"] = True
                    st.rerun()

    if ctx is not None:
        st.markdown('<div data-testid="stHorizontalBlock" class="disp-lr">', unsafe_allow_html=True)
        _lc, _rc = st.columns([1, 30])
        with _lc:
            st.markdown(
                '<div style="height:38px;background:#F1F5F9;border-bottom:2px solid #E2E8F0;'
                'flex-shrink:0;display:flex;align-items:center;justify-content:center;'
                'font-size:9px;font-weight:700;color:#64748B;letter-spacing:.06em;'
                'text-transform:uppercase;">SELECT</div>', unsafe_allow_html=True)
            _picked = st.radio("inv_sel", options=_page_invs, index=None,
                               key="sap_disp_radio", label_visibility="collapsed",
                               format_func=lambda x: "")
            if _picked != _sel_inv:
                st.session_state[_sel_key] = _picked
                st.rerun()
        _table_col = _rc
    else:
        _table_col = st.container()

    with _table_col:
        HEADERS = [
            ("Invoice No",    "130px"), ("Depot",         "72px"),  ("Customer",      "165px"), ("Town",          "105px"),
            ("Cases",         "62px"),  ("Gross WT",      "78px"),  ("Value (₹)",     "112px"),
            ("EDD",           "98px"),  ("LR No",         "105px"), ("Dispatch Date", "108px"),
            ("Transporter",   "148px"), ("Vehicle No",    "108px"), ("Vehicle Type",  "108px"),
            ("Status",        "98px"),
        ]
        th_html = "".join(
            f'<th style="padding:9px 10px;font-size:9px;font-weight:700;color:#475569;'
            f'text-transform:uppercase;letter-spacing:.07em;white-space:nowrap;'
            f'background:#F1F5F9;text-align:left;min-width:{w};">{h}</th>'
            for h, w in HEADERS)

        tbody_rows = ""
        for ri, row in page_ds.iterrows():
            inv      = str(row.get("invoice_no", "—"))
            depot_sd = _sv(row.get("depot", ""))
            _depot_sd_html = ('<span style="background:#EEF3FF;border:1px solid #C7D7FD;border-radius:4px;padding:2px 6px;">' + depot_sd + '</span>') if depot_sd else "—"
            cust     = _sv(row.get("customer_name", ""))
            town     = _sv(row.get("town", ""))
            cases    = row.get("no_of_cases")
            gw_r     = row.get("gross_weight_kg")
            val      = row.get("invoice_value", 0)
            lr       = _sv(row.get("lr_no", ""))
            disp_d   = _to_date(row.get("dispatch_date"))
            trans    = _sv(row.get("transporter", ""))
            veh_no   = _sv(row.get("vehicle_no", ""))
            veh_type = _sv(row.get("vehicle_type", ""))
            edd_d    = row.get("_edd")

            cases_s  = f"{float(cases):.0f}" if cases else "—"
            gw_s     = (f"{float(gw_r):.1f}" if gw_r not in (None, "") and str(gw_r).strip().lower() not in ("nan","none","") else "—")
            val_s    = _finr(val)
            disp_s   = _fd(disp_d)
            trans_s  = (trans[:21] + "…") if trans and len(trans) > 21 else (trans or "—")

            if edd_d:
                edd_s   = _fd(edd_d)
                edd_css = ("color:#DC2626;font-weight:700;" if edd_d < today else
                           "color:#D97706;font-weight:700;" if edd_d == today else
                           "color:#16A34A;font-weight:700;")
            else:
                edd_s = "—"; edd_css = ""

            _ist = row.get("status", "")
            if _ist == "Completed":
                _badge = '<span class="dt-badge" style="background:#F0FDF4;color:#15803D;border-color:#BBF7D0;">DELIVERED</span>'
            elif _ist == "Returned":
                _badge = '<span class="dt-badge" style="background:#F5F3FF;color:#7C3AED;border-color:#DDD6FE;">RETURNED</span>'
            elif _ist == "Cancelled":
                _badge = '<span class="dt-badge" style="background:#FEF2F2;color:#B91C1C;border-color:#FECACA;">CANCELLED</span>'
            else:
                _badge = '<span class="dt-badge" style="background:#EFF6FF;color:#1E40AF;border-color:#BFDBFE;">IN TRANSIT</span>'

            _row_bg = "background:#DBEAFE;" if inv == _sel_inv else ""
            tbody_rows += (
                f'<tr style="border-bottom:1px solid #F1F5F9;{_row_bg}">'
                f'<td style="padding:8px 10px;font-size:11.5px;font-weight:800;color:#1E40AF;white-space:nowrap;">{inv}</td>'
                f'<td style="padding:8px 10px;font-size:10px;font-weight:700;color:#1E3A7B;white-space:nowrap;">{_depot_sd_html}</td>'
                f'<td style="padding:8px 10px;font-size:11px;font-weight:600;color:#0F172A;white-space:nowrap;" title="{cust}">{cust[:23] or "—"}</td>'
                f'<td style="padding:8px 10px;font-size:11px;color:#374151;white-space:nowrap;">{town or "—"}</td>'
                f'<td style="padding:8px 10px;font-size:11px;color:#374151;white-space:nowrap;">{cases_s}</td>'
                f'<td style="padding:8px 10px;font-size:11px;color:#374151;white-space:nowrap;">{gw_s}</td>'
                f'<td style="padding:8px 10px;font-size:11px;font-weight:800;color:#D97706;white-space:nowrap;">{val_s}</td>'
                f'<td style="padding:8px 10px;font-size:11px;white-space:nowrap;{edd_css}">{edd_s}</td>'
                f'<td style="padding:8px 10px;font-size:11px;color:#374151;white-space:nowrap;">{lr or "—"}</td>'
                f'<td style="padding:8px 10px;font-size:11px;color:#374151;white-space:nowrap;">{disp_s}</td>'
                f'<td style="padding:8px 10px;font-size:11px;color:#374151;white-space:nowrap;">{trans_s}</td>'
                f'<td style="padding:8px 10px;font-size:11px;color:#374151;white-space:nowrap;">{veh_no or "—"}</td>'
                f'<td style="padding:8px 10px;font-size:11px;color:#374151;white-space:nowrap;">{veh_type or "—"}</td>'
                f'<td style="padding:8px 10px;white-space:nowrap;">{_badge}</td>'
                f'</tr>'
            )

        st.markdown(
            f'<div class="dt-wrap" style="border-radius:0 10px 10px 0;">'
            f'<div class="dt-scroll">'
            f'<table style="width:100%;border-collapse:collapse;min-width:1050px;font-family:Inter,sans-serif;">'
            f'<thead><tr style="background:#F1F5F9;border-bottom:2px solid #E2E8F0;">{th_html}</tr></thead>'
            f'<tbody>{tbody_rows}</tbody></table></div></div>',
            unsafe_allow_html=True)

    if ctx is not None:
        st.markdown("</div>", unsafe_allow_html=True)

    st.markdown(
        f'<div style="font-size:11px;color:#6B7280;padding:8px 2px;">'
        f'Showing <b>{_rs+1}–{_re}</b> of <b>{_total}</b> invoices · '
        f'Page <b>{st.session_state[_pk]}</b> of <b>{_pages}</b></div>',
        unsafe_allow_html=True)

    if _pages > 1:
        pg1, pg2, pg3, pg4 = st.columns(4)
        with pg1:
            if st.button("⇤ First", key="sap_d_pg_first", use_container_width=True, disabled=st.session_state[_pk]==1):
                st.session_state[_pk] = 1; st.rerun()
        with pg2:
            if st.button("‹ Prev",  key="sap_d_pg_prev",  use_container_width=True, disabled=st.session_state[_pk]==1):
                st.session_state[_pk] -= 1; st.rerun()
        with pg3:
            if st.button("Next ›",  key="sap_d_pg_next",  use_container_width=True, disabled=st.session_state[_pk]>=_pages):
                st.session_state[_pk] += 1; st.rerun()
        with pg4:
            if st.button("Last ⇥",  key="sap_d_pg_last",  use_container_width=True, disabled=st.session_state[_pk]>=_pages):
                st.session_state[_pk] = _pages; st.rerun()

    st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)

    st.markdown("<div style='height:20px'></div>", unsafe_allow_html=True)


def render_completed(df, pod_store=None, read_only=False, ctx=None, pre_filtered=False):
    if pod_store is None: pod_store = {}

    if df.empty or "status" not in df.columns:
        _no_data("No completed invoices yet", "✅"); return

    dc = df.copy() if pre_filtered else df[df["status"] == "Completed"].copy()
    if dc.empty: _no_data("No completed invoices yet", "✅"); return

    _sfx = "_ro" if read_only else ""

    if not read_only:
        if st.session_state.get("msg"):
            getattr(st, st.session_state.get("msg_type", "info"), st.info)(st.session_state["msg"])
            st.session_state["msg"] = None

    st.markdown("""
        <style>
        [data-testid="stDownloadButton"] > button,
        [data-testid="stDownloadButton"] > button:hover,
        [data-testid="stDownloadButton"] > button:focus,
        [data-testid="stDownloadButton"] > button:active {
            background:#EEF3FF!important;border:1.5px solid #C7D7FD!important;
            color:#1E3A7B!important;font-size:10px!important;font-weight:700!important;
            border-radius:5px!important;height:28px!important;width:100%!important;
            padding:0 4px!important;box-shadow:none!important;
        }
        [data-testid="stDownloadButton"] > button:hover {
            background:#DBEAFE!important;border-color:#93C5FD!important;
        }
        </style>
    """, unsafe_allow_html=True)

    filter_depot_c = "All Depots"
    if read_only:
        _dep_opts_c = ["All Depots"]
        _sess_deps_c = [d for d in st.session_state.get("depots", []) if d]
        _data_deps_c = dc["depot"].dropna().replace("", pd.NA).dropna().unique().tolist() if "depot" in dc.columns else []
        _all_deps_c = sorted(set(_sess_deps_c) | set(_data_deps_c))
        if _all_deps_c:
            _dep_opts_c = ["All Depots"] + _all_deps_c
        fc1, fc_dep_c, fc2, fc3 = st.columns([3, 1.2, 1.8, 1.8])
    else:
        fc1, fc2, fc3 = st.columns([3, 1.8, 1.8])
    with fc1: srch = st.text_input("Search", key=f"cs{_sfx}", placeholder="🔍  Invoice · Customer · Town · LR", label_visibility="collapsed")
    if read_only:
        with fc_dep_c:
            filter_depot_c = st.selectbox("Depot", _dep_opts_c, key=f"cdepot{_sfx}", label_visibility="collapsed")
    with fc2: dr = st.selectbox("Period", ["All Time", "Today", "Last 7 Days", "Last 30 Days", "This Month", "Custom"], key=f"cdr{_sfx}", label_visibility="collapsed")
    with fc3:
        t2 = ["All"] + sorted(dc["transporter"].dropna().unique().tolist())
        ctf = st.selectbox("Transporter", t2, key=f"ctf{_sfx}", label_visibility="collapsed")

    sc1, sc2 = st.columns([5, 1])
    with sc1:
        sc = st.selectbox("Sort completed by",
                          ["invoice_date", "actual_delivery_date", "invoice_value", "total_delay", "town"],
                          key=f"csc{_sfx}", label_visibility="collapsed",
                          format_func=lambda x: {
                              "invoice_date":         "📅 Invoice Date",
                              "actual_delivery_date": "📅 Delivery Date",
                              "invoice_value":        "💰 Value",
                              "total_delay":          "⏱ Delay",
                              "town":                 "📍 Town"
                          }.get(x, x))
    with sc2:
        st.markdown("<div style='height:2px'></div>", unsafe_allow_html=True)
        sa = st.checkbox("↑ Asc", value=False, key=f"csa{_sfx}")

    fd2 = td2 = None
    if dr == "Custom":
        cx1, cx2 = st.columns(2)
        with cx1: fd2 = st.date_input("From", key=f"cdf{_sfx}", value=datetime.date.today() - datetime.timedelta(30))
        with cx2: td2 = st.date_input("To", key=f"cdt{_sfx}", value=datetime.date.today())

    _fh_c = f"{srch}|{filter_depot_c}|{dr}|{ctf}"
    if st.session_state.get(f"_fh_comp{_sfx}") != _fh_c:
        st.session_state[f"_fh_comp{_sfx}"]       = _fh_c
        st.session_state[f"_shpg_completed{_sfx}"] = 1

    ds = dc.copy()
    if filter_depot_c != "All Depots" and "depot" in ds.columns:
        ds = ds[ds["depot"].fillna("") == filter_depot_c]
    if srch:
        m = (ds["invoice_no"].astype(str).str.contains(srch, case=False, na=False)
             | ds["customer_name"].astype(str).str.contains(srch, case=False, na=False)
             | ds["town"].astype(str).str.contains(srch, case=False, na=False)
             | ds.get("transporter", pd.Series([""] * len(ds))).astype(str).str.contains(srch, case=False, na=False)
             | ds.get("lr_no", pd.Series([""] * len(ds))).astype(str).str.contains(srch, case=False, na=False))
        ds = ds[m]
    if dr != "All Time": ds = _dfilter(ds, dr, fd2, td2)
    if ctf != "All": ds = ds[ds["transporter"] == ctf]

    ds = ds.sort_values(sc, ascending=sa, na_position="last")
    if ds.empty: _no_data("No invoices match filters", "🔍"); return

    gsv_c   = float(ds["invoice_value"].fillna(0).sum())
    avgd_c  = float(ds["total_delay"].fillna(0).mean()) if not ds["total_delay"].isna().all() else 0.0
    ot_c    = int(ds["total_delay"].fillna(0).eq(0).sum()) if not ds.empty else 0
    _tc_c   = float(ds["no_of_cases"].fillna(0).sum())
    otp_c   = ot_c / max(len(ds), 1) * 100
    _total_inv_c = _inv_total_for_depot(filter_depot_c)

    ck1, ck2, ck3, ck4 = st.columns(4)
    ck1.markdown(_kpi("✅", "Completed",   f"{len(ds)}/{_total_inv_c}", "#16A34A"), unsafe_allow_html=True)
    ck2.markdown(_kpi("📦", "Total Cases", f"{_tc_c:.0f}", "#1a7a7a"), unsafe_allow_html=True)
    ck3.markdown(_kpi("💰", "GSV",         _finr(gsv_c),   "#D97706"), unsafe_allow_html=True)
    ck4.markdown(_kpi("🎯", "On-Time",     f"{otp_c:.0f}%","#1E3A7B", f"Avg delay {avgd_c:.1f}d"), unsafe_allow_html=True)
    st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)

    page_ds = _pg_controls(f"completed{_sfx}", ds, page_size=7)

    for i, (_, row) in enumerate(page_ds.iterrows()):
        inv_no   = str(row.get("invoice_no", "—"))
        depot_cp = _sv(row.get("depot", ""))
        inv_dt   = _fd(_to_date(row.get("invoice_date")))
        cust     = _sv(row.get("customer_name", ""))
        town     = _sv(row.get("town", ""))
        val_s   = _finr(row.get("invoice_value", 0))
        disp_s  = _fd(_to_date(row.get("dispatch_date")))
        act_s   = _fd(_to_date(row.get("actual_delivery_date")))
        cases   = _fmt_cw(row.get("no_of_cases"), row.get("gross_weight_kg"))
        transp  = _sv(row.get("transporter", ""))

        _act2   = _to_date(row.get("actual_delivery_date"))
        _edd_d2 = _to_date(row.get("edd"))
        _edd2 = "—"; _edc2 = "#9CA3AF"
        if _edd_d2:
            _edd2 = _fd(_edd_d2)
            _edc2 = "#16A34A" if (_act2 and _act2 <= _edd_d2) else "#DC2626"
        try:
            dl    = float(row.get("total_delay", 0) or 0)
            dly_s = f"{int(dl)}d" if dl != 0 else "On-time"
            dc3   = "#16A34A" if dl == 0 else ("#D97706" if dl <= 1 else "#DC2626")
        except Exception:
            dly_s = "—"; dc3 = "#6B7280"

        delay_html = f'<span style="font-size:11px;font-weight:700;color:{dc3};">{dly_s}</span>'
        _lk  = f"vwp_{i}_{_uid_pod(inv_no)}"
        _rlk = f"cret_{i}_{_uid_pod(inv_no)}"

        if read_only:
            # HQ: full-width expanded card with 9 columns
            st.markdown(
                f'<div style="border:1px solid #E5E7EB;border-left:4px solid #16A34A;'
                f'border-radius:8px;padding:10px 16px;margin-bottom:4px;">'
                f'<div style="display:grid;'
                f'grid-template-columns:1.2fr 1.6fr 0.9fr 0.9fr 0.9fr 1fr 1.5fr 0.7fr;'
                f'gap:10px;align-items:start;">'

                f'<div><div style="font-size:9px;color:#6B7280;font-weight:700;text-transform:uppercase;margin-bottom:2px;">Invoice No</div>'
                f'<div style="font-size:13px;font-weight:800;color:#0F172A;">{inv_no}'
                + (f'<span style="background:#EEF3FF;color:#1E3A7B;font-size:9px;padding:1px 6px;border-radius:3px;font-weight:700;margin-left:4px;">{depot_cp}</span>' if depot_cp else '')
                + f'</div>'
                f'<div style="font-size:9px;color:#6B7280;margin-top:2px;">Inv: {inv_dt}</div></div>'

                f'<div><div style="font-size:9px;color:#6B7280;font-weight:700;text-transform:uppercase;margin-bottom:2px;">Customer</div>'
                f'<div style="font-size:12px;font-weight:600;color:#0F172A;">{cust[:28]}</div>'
                f'<div style="font-size:9px;color:#1E3A7B;font-weight:600;">{town}</div></div>'

                f'<div><div style="font-size:9px;color:#6B7280;font-weight:700;text-transform:uppercase;margin-bottom:2px;">Dispatch</div>'
                f'<div style="font-size:12px;font-weight:600;color:#1D4ED8;">{disp_s}</div></div>'

                f'<div><div style="font-size:9px;color:#6B7280;font-weight:700;text-transform:uppercase;margin-bottom:2px;">Delivered</div>'
                f'<div style="font-size:12px;color:#374151;">{act_s}</div></div>'

                f'<div><div style="font-size:9px;color:#6B7280;font-weight:700;text-transform:uppercase;margin-bottom:2px;">EDD</div>'
                f'<div style="font-size:12px;font-weight:700;color:{_edc2};">{_edd2}</div></div>'

                f'<div><div style="font-size:9px;color:#6B7280;font-weight:700;text-transform:uppercase;margin-bottom:2px;">Value / Cases</div>'
                f'<div style="font-size:12px;color:#B45309;font-weight:700;">{val_s}</div>'
                f'<div style="font-size:9px;color:#374151;">{cases}</div></div>'

                f'<div><div style="font-size:9px;color:#6B7280;font-weight:700;text-transform:uppercase;margin-bottom:2px;">Transporter</div>'
                f'<div style="font-size:11px;font-weight:600;color:#1E3A7B;">{transp if transp else "—"}</div></div>'

                f'<div><div style="font-size:9px;color:#6B7280;font-weight:700;text-transform:uppercase;margin-bottom:2px;">Delay</div>'
                f'<div>{delay_html}</div></div>'

                f'</div></div>',
                unsafe_allow_html=True
            )
        else:
            card_col, act_col = st.columns([8.8, 1.2])
            with card_col:
                st.markdown(
                    f'<div style="border:1px solid #E5E7EB;border-left:4px solid #16A34A;'
                    f'border-radius:8px;padding:10px 14px;margin-bottom:4px;">'

                    f'<div style="display:grid;'
                    f'grid-template-columns:1.2fr 1.6fr 0.9fr 0.9fr 0.9fr 1fr 1.4fr 0.65fr;'
                    f'gap:8px;align-items:start;">'

                    f'<div><div style="font-size:9px;color:#6B7280;font-weight:700;text-transform:uppercase;margin-bottom:2px;">Invoice No</div>'
                    f'<div style="font-size:13px;font-weight:800;color:#0F172A;">{inv_no}'
                    + (f'<span style="background:#EEF3FF;color:#1E3A7B;font-size:9px;padding:1px 6px;border-radius:3px;font-weight:700;margin-left:4px;">{depot_cp}</span>' if depot_cp else '')
                    + f'</div>'
                    f'<div style="font-size:9px;color:#6B7280;margin-top:2px;">Inv: {inv_dt}</div></div>'

                    f'<div><div style="font-size:9px;color:#6B7280;font-weight:700;text-transform:uppercase;margin-bottom:2px;">Customer</div>'
                    f'<div style="font-size:12px;font-weight:600;color:#0F172A;">{cust[:26]}</div>'
                    f'<div style="font-size:9px;color:#1E3A7B;font-weight:600;">{town}</div></div>'

                    f'<div><div style="font-size:9px;color:#6B7280;font-weight:700;text-transform:uppercase;margin-bottom:2px;">Dispatch</div>'
                    f'<div style="font-size:12px;font-weight:600;color:#1D4ED8;">{disp_s}</div></div>'

                    f'<div><div style="font-size:9px;color:#6B7280;font-weight:700;text-transform:uppercase;margin-bottom:2px;">Delivered</div>'
                    f'<div style="font-size:12px;color:#374151;">{act_s}</div></div>'

                    f'<div><div style="font-size:9px;color:#6B7280;font-weight:700;text-transform:uppercase;margin-bottom:2px;">EDD</div>'
                    f'<div style="font-size:12px;font-weight:700;color:{_edc2};">{_edd2}</div></div>'

                    f'<div><div style="font-size:9px;color:#6B7280;font-weight:700;text-transform:uppercase;margin-bottom:2px;">Value / Cases</div>'
                    f'<div style="font-size:12px;color:#B45309;font-weight:700;">{val_s}</div>'
                    f'<div style="font-size:9px;color:#374151;">{cases}</div></div>'

                    f'<div><div style="font-size:9px;color:#6B7280;font-weight:700;text-transform:uppercase;margin-bottom:2px;">Transporter</div>'
                    f'<div style="font-size:11px;font-weight:600;color:#1E3A7B;">{transp if transp else "—"}</div></div>'

                    f'<div><div style="font-size:9px;color:#6B7280;font-weight:700;text-transform:uppercase;margin-bottom:2px;">Delay</div>'
                    f'<div>{delay_html}</div></div>'

                    f'</div>'
                    f'</div>',
                    unsafe_allow_html=True
                )

            with act_col:
                _pod_r = pod_store.get(str(inv_no)) if pod_store else None
                st.markdown('<div style="margin-top:16px;"></div>', unsafe_allow_html=True)
                if _pod_r and not read_only:
                    st.markdown(
                        f'<style>[class*="st-key-{_lk}"] button{{'
                        f'background:#EEF3FF!important;border:1.5px solid #C7D7FD!important;'
                        f'color:#1E3A7B!important;font-size:9px!important;font-weight:700!important;'
                        f'border-radius:5px!important;height:26px!important;width:100%!important;'
                        f'padding:0 2px!important;box-shadow:none!important;}}'
                        f'[class*="st-key-{_lk}"] button:hover{{'
                        f'background:#DBEAFE!important;border-color:#93C5FD!important;}}'
                        f'</style>', unsafe_allow_html=True)
                    if st.button("👁 POD", key=_lk, use_container_width=True):
                        st.session_state["pod_active_view"] = inv_no
                        st.session_state["pod_active_upload"] = None
                        st.rerun()
                if not read_only and ctx is not None:
                    st.markdown(
                        f'<style>[class*="st-key-{_rlk}"] button{{background:#FFFBEB!important;'
                        f'border:1.5px solid #FDE68A!important;color:#92400E!important;'
                        f'font-size:9px!important;font-weight:700!important;border-radius:5px!important;'
                        f'height:26px!important;width:100%!important;padding:0 2px!important;}}'
                        f'[class*="st-key-{_rlk}"] button:hover{{background:#D97706!important;color:#fff!important;}}'
                        f'</style>', unsafe_allow_html=True)
                    if st.button("↩ Return", key=_rlk, use_container_width=True):
                        st.session_state[f"cp_ret_{inv_no}"] = True
                        st.session_state["active_tab"] = 3
                        st.rerun()

        if not read_only and ctx is not None and st.session_state.get(f"cp_ret_{inv_no}"):
            _today_cp  = datetime.date.today()
            _min_dt_cp = _to_date(row.get("actual_delivery_date")) or _today_cp
            uid_cp = f"cpret_{i}_{_uid_pod(inv_no)}"
            st.markdown(_modal_css(uid_cp, "560px"), unsafe_allow_html=True)
            with st.form(key=f"cprf_{inv_no}_{i}", clear_on_submit=False):
                st.markdown(
                    f'<div class="mi_{uid_cp}"></div>'
                    f'<div style="display:flex;align-items:center;gap:10px;margin-bottom:4px;">'
                    f'<div style="background:#FFFBEB;border-radius:8px;width:36px;height:36px;'
                    f'flex-shrink:0;display:flex;align-items:center;justify-content:center;font-size:18px;">↩</div>'
                    f'<div><div style="font-size:15px;font-weight:800;color:#92400E;">Return Invoice</div>'
                    f'<div style="font-size:11px;color:#64748B;">Invoice · {inv_no} · Completed → Returned</div>'
                    f'</div></div>'
                    f'<div style="height:1px;background:#E2E8F0;margin:12px 0 14px;"></div>',
                    unsafe_allow_html=True)
                rc1, rc2 = st.columns(2)
                with rc1: recv_date_cp = st.date_input("Receiving Date ✶", value=_min_dt_cp,
                    min_value=_min_dt_cp, max_value=_today_cp, key=f"cprecv_{inv_no}_{i}")
                with rc2: sap_date_cp  = st.date_input("SAP Entry Date ✶", value=_min_dt_cp,
                    min_value=_min_dt_cp, max_value=_today_cp, key=f"cpsapd_{inv_no}_{i}")
                rc3, rc4 = st.columns(2)
                with rc3: ret_type_cp = st.selectbox("Return Type ✶",
                    ["Full Return", "Partial Refund"], key=f"cprtype_{inv_no}_{i}")
                with rc4:
                    _gm = f"cpgm_{str(inv_no).replace('-','_').replace('/','_')}_{i}"
                    st.markdown(
                        f'<style>'
                        f'div:has(.{_gm}) ~ div[data-testid="stFormSubmitButton"] button{{'
                        f'height:36px!important;min-height:36px!important;'
                        f'padding:0 6px!important;font-size:9px!important;font-weight:700!important;'
                        f'background:#EFF6FF!important;border:1.5px solid #BFDBFE!important;'
                        f'color:#1D4ED8!important;border-radius:6px!important;line-height:1!important;}}'
                        f'div:has(.{_gm}) ~ div[data-testid="stFormSubmitButton"] button:hover{{'
                        f'background:#1D4ED8!important;color:#fff!important;}}'
                        f'</style>'
                        f'<p style="font-size:14px;color:#31333F;margin-bottom:4px;">Credit Note ✶</p>'
                        f'<span class="{_gm}"></span>',
                        unsafe_allow_html=True)
                    _cn_c, _get_c = st.columns([3, 1])
                    with _cn_c:
                        credit_note_cp = st.text_input("Credit Note ✶",
                            placeholder="Enter credit note no.", key=f"cpcred_{inv_no}_{i}",
                            label_visibility="collapsed")
                    with _get_c:
                        get_rv_btn = st.form_submit_button("Get", use_container_width=True)
                _ret_val_disp = st.session_state.get(f"cpretval_{inv_no}_{i}", "")
                if _ret_val_disp:
                    st.markdown(
                        f'<div style="background:#FEF08A;border:2px solid #EAB308;border-radius:8px;'
                        f'padding:8px 14px;margin-bottom:6px;display:flex;align-items:center;gap:10px;">'
                        f'<span style="font-size:16px;">🏷️</span>'
                        f'<span style="font-size:11px;color:#713F12;font-weight:600;">Return Value</span>'
                        f'<span style="font-size:15px;font-weight:800;color:#78350F;letter-spacing:0.3px;">{_ret_val_disp}</span>'
                        f'</div>',
                        unsafe_allow_html=True)
                pieces_ret_cp = 0.0
                mat_name_cp   = ""
                if ret_type_cp == "Partial Refund":
                    rc5, rc6 = st.columns(2)
                    with rc5: pieces_ret_cp = st.number_input("Pieces Returned ✶",
                        min_value=0.0, step=1.0, key=f"cppcs_{inv_no}_{i}")
                    with rc6: mat_name_cp   = st.text_input("Material Name ✶",
                        placeholder="Enter material name", key=f"cpmat_{inv_no}_{i}")
                _cp_ret_err = st.session_state.pop(f"_cp_ret_err_{inv_no}", None)
                if _cp_ret_err:
                    st.error(_cp_ret_err)
                rb1_cp, rb2_cp = st.columns(2)
                with rb1_cp: close_cp = st.form_submit_button("✕ Close", use_container_width=True)
                with rb2_cp: save_cp  = st.form_submit_button("💾 Save", use_container_width=True, type="primary")
            if get_rv_btn:
                _cn = st.session_state.get(f"cpcred_{inv_no}_{i}", "").strip()
                if _cn:
                    try:
                        from sap import get_ret_val
                        st.session_state[f"cpretval_{inv_no}_{i}"] = get_ret_val(_cn)
                    except Exception:
                        st.session_state[f"cpretval_{inv_no}_{i}"] = ""
                st.rerun()
            if close_cp:
                st.session_state[f"cp_ret_{inv_no}"] = False
                st.session_state.pop(f"cpretval_{inv_no}_{i}", None)
                st.rerun()
            if save_cp:
                errs_cp = []
                if not recv_date_cp: errs_cp.append("Receiving Date required.")
                if not sap_date_cp:  errs_cp.append("SAP Entry Date required.")
                if not credit_note_cp.strip(): errs_cp.append("Credit Note required.")
                if ret_type_cp == "Partial Refund":
                    if not pieces_ret_cp: errs_cp.append("Pieces Returned required.")
                    if not mat_name_cp or not mat_name_cp.strip(): errs_cp.append("Material Name required.")
                if errs_cp:
                    st.session_state[f"_cp_ret_err_{inv_no}"] = " · ".join(errs_cp)
                    st.rerun()
                lbl_cp    = "FULL" if ret_type_cp == "Full Return" else "PARTIAL"
                reason_cp = (f"{lbl_cp} | Credit:{credit_note_cp.strip()} | SAP:{sap_date_cp.isoformat()}"
                             + (f" | Pieces:{int(pieces_ret_cp)} | Mat:{mat_name_cp.strip()}"
                                if ret_type_cp == "Partial Refund" else ""))
                res_cp = ctx.PATCH(f"/invoices/{inv_no}", {
                    "status": "Returned",
                    "cancel_reason": reason_cp,
                    "cancel_date": recv_date_cp.isoformat()
                })
                st.session_state[f"cp_ret_{inv_no}"] = False
                st.session_state.pop(f"cpretval_{inv_no}_{i}", None)
                st.session_state["comp_cache"] = None
                st.session_state["ret_cache"] = None
                if res_cp and res_cp.get("success"):
                    st.session_state["msg"] = f"↩ {inv_no} returned successfully"
                    st.session_state["msg_type"] = "success"
                else:
                    _err_detail = (res_cp or {}).get("error", "")
                    st.session_state["msg"] = (f"⚠️ {inv_no}: {_err_detail}" if _err_detail
                                               else f"⚠️ {inv_no} — SAP returned an error; please verify.")
                    st.session_state["msg_type"] = "warning"
                st.rerun()

    _avw = st.session_state.get("pod_active_view")
    if _avw:
        _arec = pod_store.get(str(_avw)) if pod_store else None
        if _arec:
            _pod_view_simple(str(_avw), _arec, f"avw_{_uid_pod(str(_avw))}")



def render_returned(df, read_only=False, ctx=None, pre_filtered=False):
    if not read_only:
        _ret_msg = st.session_state.pop("_ret_msg", None)
        if _ret_msg:
            st.success(_ret_msg)

    if df.empty or "status" not in df.columns:
        _no_data("No returned invoices yet", "↩"); return
    if pre_filtered:
        dr_df = df.copy()
    else:
        if "cancel_reason" not in df.columns:
            df = df.copy(); df["cancel_reason"] = ""
        _cr = df["cancel_reason"].fillna("")
        dr_df = df[(df["status"] == "Returned") | ((df["status"] == "Cancelled") & _cr.str.startswith("RETURNED"))].copy()
    if dr_df.empty:
        if not read_only and st.session_state.get("msg"):
            getattr(st, st.session_state.get("msg_type", "info"), st.info)(st.session_state["msg"])
            st.session_state["msg"] = None
        _no_data("No returned invoices yet", "↩"); return

    if not read_only:
        if st.session_state.get("msg"):
            getattr(st, st.session_state.get("msg_type", "info"), st.info)(st.session_state["msg"])
            st.session_state["msg"] = None

    _sfx = "_ro" if read_only else ""
    full_cnt    = int(dr_df["cancel_reason"].fillna("").str.startswith("FULL").sum())
    partial_cnt = int(dr_df["cancel_reason"].fillna("").str.startswith("PARTIAL").sum())
    gsv_r   = float(dr_df["invoice_value"].fillna(0).sum())
    cases_r = float(dr_df["no_of_cases"].fillna(0).sum())
    _dep_r = st.session_state.get(f"ret_depot{_sfx}", "All Depots")
    _total_inv_r = _inv_total_for_depot(_dep_r)
    k1, k2, k3, k4 = st.columns(4)
    k1.markdown(_kpi("↩", "Total Returns",   f"{len(dr_df)}/{_total_inv_r}", "#7C3AED"), unsafe_allow_html=True)
    k2.markdown(_kpi("📦", "Full Returns",    str(full_cnt),   "#1E3A7B"), unsafe_allow_html=True)
    k3.markdown(_kpi("🔄", "Partial Refunds", str(partial_cnt),"#D97706"), unsafe_allow_html=True)
    k4.markdown(_kpi("💰", "GSV Returned",    _finr(gsv_r),    "#DC2626", f"{cases_r:.0f} cases"), unsafe_allow_html=True)
    st.markdown("<div style='height:4px'></div>", unsafe_allow_html=True)

    filter_depot_r = "All Depots"
    if read_only:
        _dep_opts_r = ["All Depots"]
        _sess_deps_r = [d for d in st.session_state.get("depots", []) if d]
        _data_deps_r = df["depot"].dropna().replace("", pd.NA).dropna().unique().tolist() if "depot" in df.columns else []
        _all_deps_r = sorted(set(_sess_deps_r) | set(_data_deps_r))
        if _all_deps_r:
            _dep_opts_r = ["All Depots"] + _all_deps_r
        rf1, rf_dep, rf2, rf3 = st.columns([3, 1.2, 1.5, 1.5])
    else:
        rf1, rf2, rf3 = st.columns([3, 1.5, 1.5])
    with rf1: srch = st.text_input("Search", key=f"ret_srch{_sfx}", placeholder="🔍  Invoice / Customer / Town", label_visibility="collapsed")
    if read_only:
        with rf_dep: filter_depot_r = st.selectbox("Depot", _dep_opts_r, key=f"ret_depot{_sfx}", label_visibility="collapsed")
    with rf2: dr_filter = st.selectbox("Period", ["All Time", "Today", "Last 7 Days", "Last 30 Days", "This Month"], key=f"ret_dr{_sfx}", label_visibility="collapsed")
    with rf3: ret_type_f = st.selectbox("Type", ["All", "Full Return", "Partial Refund"], key=f"ret_tf{_sfx}", label_visibility="collapsed")

    _fh_r = f"{srch}|{filter_depot_r}|{dr_filter}|{ret_type_f}"
    if st.session_state.get(f"_fh_ret{_sfx}") != _fh_r:
        st.session_state[f"_fh_ret{_sfx}"]   = _fh_r
        st.session_state[f"_shpg_returned{_sfx}"] = 1

    ds = dr_df.copy()
    if filter_depot_r != "All Depots" and "depot" in ds.columns:
        ds = ds[ds["depot"].fillna("") == filter_depot_r]
    if srch:
        m = (ds["invoice_no"].astype(str).str.contains(srch, case=False, na=False)
             | ds["customer_name"].astype(str).str.contains(srch, case=False, na=False)
             | ds["town"].astype(str).str.contains(srch, case=False, na=False))
        ds = ds[m]
    if dr_filter != "All Time": ds = _dfilter(ds, dr_filter)
    if ret_type_f == "Full Return":      ds = ds[ds["cancel_reason"].fillna("").str.startswith("FULL")]
    elif ret_type_f == "Partial Refund": ds = ds[ds["cancel_reason"].fillna("").str.startswith("PARTIAL")]
    ds = ds.sort_values("cancel_date" if "cancel_date" in ds.columns else "invoice_date", ascending=False, na_position="last")
    if ds.empty: _no_data("No results", "🔍"); return

    _rv_cache = st.session_state.setdefault("_rv_cache", {})

    page_ds = _pg_controls(f"returned{_sfx}", ds, page_size=7)
    for i, (_, row) in enumerate(page_ds.iterrows()):
        inv        = str(row.get("invoice_no", "—"))
        depot_rt   = _sv(row.get("depot", ""))
        inv_dt     = _to_date(row.get("invoice_date"))
        cust       = _sv(row.get("customer_name", ""))
        town       = _sv(row.get("town", ""))
        val_s      = _finr(row.get("invoice_value", 0))
        reason     = _sv(row.get("cancel_reason", ""))
        recv_dt    = _to_date(row.get("receiving_date"))
        act_del    = _fd(_to_date(row.get("actual_delivery_date")))
        recv_show  = _fd(recv_dt) if recv_dt else "—"
        bg         = "#fff" if i % 2 == 0 else "#F8FAFF"
        is_full    = reason.startswith("FULL")
        is_partial = reason.startswith("PARTIAL")
        ret_lbl    = "Full Return" if is_full else ("Partial Refund" if is_partial else "Return")

        _ret_badge_html = (
            f'<span style="background:#F5F3FF;color:#6D28D9;border:1px solid #DDD6FE;'
            f'font-size:9px;font-weight:700;padding:2px 8px;border-radius:20px;">↩ {ret_lbl}</span>'
        )
        _post_del_badge = (
            '<span style="background:#FEF9C3;color:#92400E;border:1px solid #FDE68A;'
            'font-size:9px;font-weight:700;padding:2px 8px;border-radius:20px;">📦 Return after deliver</span>'
            if (bool(_to_date(row.get("actual_delivery_date"))) and (is_full or is_partial)) else ""
        )

        import re as _re
        def _parse(key, rsn=reason):
            for _p in _re.split(r"\|", rsn):
                _p = _p.strip()
                if _p.startswith(key + ":"): return _p[len(key) + 1:].strip()
            return "—"

        credit_note  = _parse("Credit")
        sap_date_str = _parse("SAP")
        pieces       = _parse("Pieces")
        material     = _parse("Mat")

        _ret_val = ""
        if credit_note and credit_note != "—":
            if credit_note not in _rv_cache:
                try:
                    from sap import get_ret_val
                    _rv_cache[credit_note] = get_ret_val(credit_note)
                except Exception:
                    _rv_cache[credit_note] = ""
            _ret_val = _rv_cache.get(credit_note, "")
        _cases_val   = _fmt_cw(row.get("no_of_cases"), row.get("gross_weight_kg"))
        _ph = (f'<span style="font-size:11px;color:#6B7280;">Pieces: <strong>{pieces}</strong></span>'
               if is_partial and pieces != "—" else "")
        _mh = (f'<span style="font-size:11px;color:#6B7280;">Material: <strong>{material}</strong></span>'
               if is_partial and material != "—" else "")

        st.markdown(
            f'<div style="background:{bg};border:1px solid #E5E7EB;border-left:4px solid #7C3AED;'
            f'border-radius:8px;padding:10px 14px;margin-bottom:4px;">'

            f'<div style="display:grid;grid-template-columns:1.4fr 0.9fr 1.8fr 0.9fr 1fr 1fr 1.1fr 1.1fr;'
            f'gap:8px;align-items:start;margin-bottom:8px;">'
            f'<div><div style="font-size:9px;color:#6B7280;font-weight:700;text-transform:uppercase;margin-bottom:2px;">Invoice No</div>'
            f'<div style="font-size:13px;font-weight:800;color:#0F172A;">{inv}'
            + (f'<span style="background:#EEF3FF;color:#1E3A7B;font-size:9px;padding:1px 6px;border-radius:3px;font-weight:700;margin-left:4px;">{depot_rt}</span>' if depot_rt else '')
            + f'</div></div>'

            f'<div><div style="font-size:9px;color:#6B7280;font-weight:700;text-transform:uppercase;margin-bottom:2px;">Inv. Date</div>'
            f'<div style="font-size:12px;color:#374151;">{_fd(inv_dt)}</div></div>'

            f'<div><div style="font-size:9px;color:#6B7280;font-weight:700;text-transform:uppercase;margin-bottom:2px;">Customer</div>'
            f'<div style="font-size:12px;color:#374151;">{cust[:28]}</div>'
            f'<div style="font-size:9px;color:#1E3A7B;font-weight:600;">{town}</div></div>'

            f'<div><div style="font-size:9px;color:#6B7280;font-weight:700;text-transform:uppercase;margin-bottom:2px;">Cases</div>'
            f'<div style="font-size:12px;font-weight:600;">{_cases_val}</div></div>'

            f'<div><div style="font-size:9px;color:#6B7280;font-weight:700;text-transform:uppercase;margin-bottom:2px;">Value</div>'
            f'<div style="font-size:12px;color:#d29922;font-weight:700;">{val_s}</div></div>'

            f'<div><div style="font-size:9px;color:#6B7280;font-weight:700;text-transform:uppercase;margin-bottom:2px;">Act. Delivery</div>'
            f'<div style="font-size:12px;">{act_del}</div></div>'

            f'<div><div style="font-size:9px;color:#6B7280;font-weight:700;text-transform:uppercase;margin-bottom:2px;">Receiving Date</div>'
            f'<div style="font-size:12px;font-weight:600;color:#7C3AED;">{recv_show}</div></div>'

            f'<div><div style="font-size:9px;color:#6B7280;font-weight:700;text-transform:uppercase;margin-bottom:2px;">Return Type</div>'
            f'<div style="margin-top:2px;">{_ret_badge_html}</div></div>'
            f'</div>'

            f'<div style="border-top:1px solid #F1F5F9;padding-top:8px;display:flex;gap:12px;flex-wrap:wrap;align-items:center;">'
            f'{_post_del_badge}'
            f'<span style="font-size:11px;color:#6B7280;">Credit Note: <strong style="color:#7C3AED;">{credit_note}</strong></span>'
            + (f'<span style="background:#FEFCE8;border:1px solid #FDE047;border-radius:4px;padding:2px 8px;font-size:11px;color:#713F12;font-weight:600;">Return Value: <strong style="color:#92400E;">{_ret_val}</strong></span>' if _ret_val else '')
            + f'<span style="font-size:11px;color:#6B7280;">SAP Entry: <strong>{sap_date_str}</strong></span>'
            f'{_ph}{_mh}'
            f'</div></div>',
            unsafe_allow_html=True
        )



def render_cancelled(df, read_only=False, ctx=None, pre_filtered=False):
    if df.empty or "status" not in df.columns:
        _no_data("No cancelled invoices yet", "✕"); return
    if pre_filtered:
        dc_df = df.copy()
    else:
        _cr = df["cancel_reason"].fillna("") if "cancel_reason" in df.columns else df["status"].str.slice(0, 0)
        dc_df = df[(df["status"] == "Cancelled") & ~_cr.str.startswith("RETURNED")].copy()
    if dc_df.empty: _no_data("No cancelled invoices yet", "✕"); return

    if not read_only:
        if st.session_state.get("msg"):
            getattr(st, st.session_state.get("msg_type", "info"), st.info)(st.session_state["msg"])
            st.session_state["msg"] = None

    _sfx = "_ro" if read_only else ""
    gsv_cn  = float(dc_df["invoice_value"].fillna(0).sum())
    cases_cn= float(dc_df["no_of_cases"].fillna(0).sum())
    _dep_cn = st.session_state.get(f"can_depot{_sfx}", "All Depots")
    _total_inv_cn = _inv_total_for_depot(_dep_cn)
    k1, k2 = st.columns(2)
    k1.markdown(_kpi("✕", "Total Cancelled",  f"{len(dc_df)}/{_total_inv_cn}", "#DC2626"), unsafe_allow_html=True)
    k2.markdown(_kpi("💰", "GSV Cancelled",    _finr(gsv_cn),   "#6B7280", f"{cases_cn:.0f} cases"), unsafe_allow_html=True)
    st.markdown("<div style='height:4px'></div>", unsafe_allow_html=True)

    filter_depot_cn = "All Depots"
    if read_only:
        _dep_opts_cn = ["All Depots"]
        _sess_deps_cn = [d for d in st.session_state.get("depots", []) if d]
        _data_deps_cn = dc_df["depot"].dropna().replace("", pd.NA).dropna().unique().tolist() if "depot" in dc_df.columns else []
        _all_deps_cn = sorted(set(_sess_deps_cn) | set(_data_deps_cn))
        if _all_deps_cn:
            _dep_opts_cn = ["All Depots"] + _all_deps_cn
        cf1, cf_dep, cf2 = st.columns([3, 1.2, 1.5])
    else:
        cf1, cf2 = st.columns([3, 1.5])
    with cf1: srch = st.text_input("Search", key=f"can_srch{_sfx}", placeholder="🔍  Invoice / Customer / Town", label_visibility="collapsed")
    if read_only:
        with cf_dep: filter_depot_cn = st.selectbox("Depot", _dep_opts_cn, key=f"can_depot{_sfx}", label_visibility="collapsed")
    with cf2: dr_filter = st.selectbox("Period", ["All Time", "Today", "Last 7 Days", "Last 30 Days", "This Month"], key=f"can_dr{_sfx}", label_visibility="collapsed")

    _fh_cn = f"{srch}|{filter_depot_cn}|{dr_filter}"
    if st.session_state.get(f"_fh_can{_sfx}") != _fh_cn:
        st.session_state[f"_fh_can{_sfx}"]       = _fh_cn
        st.session_state[f"_shpg_cancelled{_sfx}"] = 1

    ds = dc_df.copy()
    if filter_depot_cn != "All Depots" and "depot" in ds.columns:
        ds = ds[ds["depot"].fillna("") == filter_depot_cn]
    if srch:
        m = (ds["invoice_no"].astype(str).str.contains(srch, case=False, na=False)
             | ds["customer_name"].astype(str).str.contains(srch, case=False, na=False)
             | ds["town"].astype(str).str.contains(srch, case=False, na=False))
        ds = ds[m]
    if dr_filter != "All Time": ds = _dfilter(ds, dr_filter)
    ds = ds.sort_values("cancel_date" if "cancel_date" in ds.columns else "invoice_date", ascending=False, na_position="last")
    if ds.empty: _no_data("No results", "🔍"); return

    page_ds = _pg_controls(f"cancelled{_sfx}", ds, page_size=7)
    for i, (_, row) in enumerate(page_ds.iterrows()):
        inv      = str(row.get("invoice_no", "—")); depot_cn = _sv(row.get("depot", ""))
        inv_dt   = _to_date(row.get("invoice_date"))
        disp_d   = _to_date(row.get("dispatch_date")); cust = _sv(row.get("customer_name", ""))
        town     = _sv(row.get("town", "")); val_s = _finr(row.get("invoice_value", 0))
        reason   = _sv(row.get("cancel_reason", "")); can_dt = _sv(row.get("cancel_date", ""))
        is_after= disp_d is not None; lbl = "After Dispatch" if is_after else "Before Dispatch"
        _can_badge_html = f'<span style="background:#FEF2F2;color:#B91C1C;border:1px solid #FECACA;font-size:9px;font-weight:700;padding:2px 8px;border-radius:20px;">✕ {lbl}</span>'
        bg = "#fff" if i % 2 == 0 else "#FEF9F9"
        st.markdown(
            f'<div style="background:{bg};border:1px solid #FECACA;border-left:4px solid #DC2626;border-radius:8px;padding:10px 14px;margin-bottom:4px;">'
            f'<div style="display:grid;grid-template-columns:1.4fr 0.9fr 1.8fr 0.9fr 1fr 1fr 1fr 1.2fr;gap:8px;align-items:start;margin-bottom:8px;">'
            f'<div><div style="font-size:9px;color:#6B7280;font-weight:700;text-transform:uppercase;margin-bottom:2px;">Invoice No</div><div style="font-size:13px;font-weight:800;">{inv}'
            + (f'<span style="background:#EEF3FF;color:#1E3A7B;font-size:9px;padding:1px 6px;border-radius:3px;font-weight:700;margin-left:4px;">{depot_cn}</span>' if depot_cn else '')
            + f'</div></div>'
            f'<div><div style="font-size:9px;color:#6B7280;font-weight:700;text-transform:uppercase;margin-bottom:2px;">Inv Date</div><div style="font-size:12px;">{_fd(inv_dt)}</div></div>'
            f'<div><div style="font-size:9px;color:#6B7280;font-weight:700;text-transform:uppercase;margin-bottom:2px;">Customer</div><div style="font-size:12px;">{cust[:28]}</div></div>'
            f'<div><div style="font-size:9px;color:#6B7280;font-weight:700;text-transform:uppercase;margin-bottom:2px;">Town</div><div style="font-size:12px;color:#1E3A7B;font-weight:600;">{town}</div></div>'
            f'<div><div style="font-size:9px;color:#6B7280;font-weight:700;text-transform:uppercase;margin-bottom:2px;">Cases</div><div style="font-size:11px;font-weight:600;">{_fmt_cw(row.get("no_of_cases"), row.get("gross_weight_kg"))}</div></div>'
            f'<div><div style="font-size:9px;color:#6B7280;font-weight:700;text-transform:uppercase;margin-bottom:2px;">Value</div><div style="font-size:12px;color:#d29922;font-weight:700;">{val_s}</div></div>'
            f'<div><div style="font-size:9px;color:#6B7280;font-weight:700;text-transform:uppercase;margin-bottom:2px;">Cancel Date</div><div style="font-size:12px;color:#DC2626;">{can_dt[:10] if can_dt else "—"}</div></div>'
            f'<div><div style="font-size:9px;color:#6B7280;font-weight:700;text-transform:uppercase;margin-bottom:2px;">Dispatch</div><div style="font-size:12px;">{_fd(disp_d) if disp_d else "Not dispatched"}</div></div>'
            f'<div>{_can_badge_html}</div>'
            f'</div>'
            f'<div style="border-top:1px solid #FEE2E2;padding-top:8px;">'
            f'<span style="font-size:11px;color:#6B7280;">Reason: <strong style="color:#B91C1C;">{reason[:100]}</strong></span>'
            f'</div></div>', unsafe_allow_html=True)



def render_reports(df, depot_no="depot", read_only=False, ctx=None):
    _sfx  = "_ro" if read_only else ""
    today = datetime.date.today(); dt_str = today.strftime("%Y%m%d")

    _TYPES = [
        ("all",        "📋", "All",        "#1E3A7B", "#EFF6FF", "#DBEAFE"),
        ("pending",    "⏳", "Pending",    "#D97706", "#FFFBEB", "#FEF3C7"),
        ("dispatched", "🚚", "Dispatched", "#1D4ED8", "#EFF6FF", "#DBEAFE"),
        ("completed",  "✅", "Completed",  "#15803D", "#F0FDF4", "#DCFCE7"),
        ("returned",   "↩",  "Returned",  "#7C3AED", "#F5F3FF", "#EDE9FE"),
        ("cancelled",  "✕",  "Cancelled", "#DC2626", "#FEF2F2", "#FEE2E2"),
    ]

    def _get_cache(name, status):
        c = st.session_state.get(name)
        if c is None or (hasattr(c, "empty") and c.empty):
            return pd.DataFrame()
        cf = c.copy()
        if "status" not in cf.columns:
            cf["status"] = status
        return cf

    _type_dfs = {
        "pending":    _get_cache("pend_cache",  "Pending"),
        "dispatched": _get_cache("disp_cache",  "Dispatched"),
        "completed":  _get_cache("comp_cache",  "Completed"),
        "returned":   _get_cache("ret_cache",   "Returned"),
        "cancelled":  _get_cache("canc_cache",  "Cancelled"),
    }
    _all_parts = [v for v in _type_dfs.values() if not v.empty]
    _type_dfs["all"] = (
        pd.concat(_all_parts, ignore_index=True, sort=False).drop_duplicates(subset=["invoice_no"])
        if _all_parts else pd.DataFrame()
    )
    if all(v.empty for v in _type_dfs.values()):
        _no_data("No report data available — visit each tab to load data", "📊"); return

    rpt_active_key   = f"rpt_active{_sfx}"
    rpt_prev_key     = f"rpt_prev_type{_sfx}"
    if rpt_active_key not in st.session_state: st.session_state[rpt_active_key] = "all"
    active = st.session_state[rpt_active_key]
    # Reset committed filters when type changes so stale selections don't bleed across types
    if st.session_state.get(rpt_prev_key) != active:
        st.session_state.pop(f"rpt_committed{_sfx}", None)
        st.session_state.pop(f"rpt_trans{_sfx}", None)
        st.session_state.pop(f"rpt_cust{_sfx}", None)
        st.session_state.pop(f"rpt_town{_sfx}", None)
        st.session_state.pop(f"rpt_depot{_sfx}", None)
        st.session_state[rpt_prev_key] = active

    # Depot options for HQ filter
    _sess_deps_r = [d for d in st.session_state.get("depots", []) if d]
    _all_rpt = _type_dfs.get("all", pd.DataFrame())
    _data_deps_r = _all_rpt["depot"].dropna().replace("", pd.NA).dropna().unique().tolist() if "depot" in _all_rpt.columns and not _all_rpt.empty else []
    _dep_opts_r = (["All Depots"] + sorted(set(_sess_deps_r) | set(_data_deps_r))) if (read_only and (_sess_deps_r or _data_deps_r)) else []

    st.markdown(
        '<div style="background:#FFFFFF;border:1px solid #E2E8F0;border-radius:10px;padding:14px 16px 12px;margin-bottom:12px;">'
        f'<div style="font-size:11px;font-weight:700;color:#0F172A;margin-bottom:12px;">🔽 &nbsp;Filters'
        f'<span style="font-size:9px;font-weight:500;color:#94A3B8;"> — Showing: {active.capitalize()}</span></div>',
        unsafe_allow_html=True)

    if _dep_opts_r:
        fd0, f1, f2, f3, f4, f5 = st.columns([1.2, 1.3, 1.4, 1.5, 1.4, 1.1])
        with fd0:
            st.markdown('<div style="font-size:10px;font-weight:600;color:#64748B;margin-bottom:4px;">Depot (Werks)</div>', unsafe_allow_html=True)
            rpt_depot = st.selectbox("dp", _dep_opts_r, key=f"rpt_depot{_sfx}", label_visibility="collapsed")
    else:
        f1, f2, f3, f4, f5 = st.columns([1.3, 1.4, 1.5, 1.4, 1.1])
        rpt_depot = "All Depots"

    period_opts = ["All Time", "Today", "Last 7 Days", "Last 30 Days", "This Month", "Last Month"]
    with f1:
        st.markdown('<div style="font-size:10px;font-weight:600;color:#64748B;margin-bottom:4px;">Date Range</div>', unsafe_allow_html=True)
        rpt_period = st.selectbox("dr", period_opts, key=f"rpt_period{_sfx}", label_visibility="collapsed")

    _active_raw = _type_dfs.get(active, pd.DataFrame())
    _dated = _dfilter(_active_raw, rpt_period) if (rpt_period != "All Time" and not _active_raw.empty) else _active_raw.copy()
    if rpt_period == "Last Month" and "invoice_date" in _dated.columns:
        lm = today.replace(day=1) - datetime.timedelta(days=1)
        try:
            _dated = _dated[(_dated["invoice_date"].dt.month == lm.month) & (_dated["invoice_date"].dt.year == lm.year)]
        except Exception:
            pass
    _opt_src = _dated if not _dated.empty else _active_raw

    def _opts(col, all_label):
        if col not in _opt_src.columns: return [all_label]
        if col == "transporter":
            vals = sorted(set(_sv(v).split("  [")[0].strip() for v in _opt_src[col].dropna() if _sv(v)))
        else:
            vals = sorted(_opt_src[col].dropna().astype(str).unique().tolist())
        return [all_label] + vals[:100]

    _show_trans   = active in ("all", "dispatched", "completed")
    _show_ret_type = active == "returned"
    _show_delay   = active == "completed"

    with f2:
        if _show_trans:
            st.markdown('<div style="font-size:10px;font-weight:600;color:#64748B;margin-bottom:4px;">Transporter</div>', unsafe_allow_html=True)
            rpt_trans = st.selectbox("tr", _opts("transporter", "All Transporters"),
                                     key=f"rpt_trans{_sfx}", label_visibility="collapsed")
        elif _show_ret_type:
            st.markdown('<div style="font-size:10px;font-weight:600;color:#64748B;margin-bottom:4px;">Return Type</div>', unsafe_allow_html=True)
            rpt_trans = st.selectbox("tr", ["All Types", "Full Return", "Partial Refund"],
                                     key=f"rpt_trans{_sfx}", label_visibility="collapsed")
        else:
            st.markdown('<div style="font-size:10px;font-weight:600;color:#64748B;margin-bottom:4px;">Customer</div>', unsafe_allow_html=True)
            rpt_trans = st.selectbox("tr", _opts("customer_name", "All Customers"),
                                     key=f"rpt_trans{_sfx}", label_visibility="collapsed")

    with f3:
        if _show_delay:
            st.markdown('<div style="font-size:10px;font-weight:600;color:#64748B;margin-bottom:4px;">Delay Status</div>', unsafe_allow_html=True)
            rpt_cust = st.selectbox("cu", ["All", "On-time", "Delayed"],
                                    key=f"rpt_cust{_sfx}", label_visibility="collapsed")
        elif active in ("pending", "cancelled") and not _show_ret_type:
            st.markdown('<div style="font-size:10px;font-weight:600;color:#64748B;margin-bottom:4px;">Town</div>', unsafe_allow_html=True)
            rpt_cust = st.selectbox("cu", _opts("town", "All Towns"),
                                    key=f"rpt_cust{_sfx}", label_visibility="collapsed")
        else:
            st.markdown('<div style="font-size:10px;font-weight:600;color:#64748B;margin-bottom:4px;">Customer</div>', unsafe_allow_html=True)
            rpt_cust = st.selectbox("cu", _opts("customer_name", "All Customers"),
                                    key=f"rpt_cust{_sfx}", label_visibility="collapsed")

    with f4:
        if active in ("pending", "cancelled"):
            st.markdown('<div style="font-size:10px;font-weight:600;color:#64748B;">&nbsp;</div>', unsafe_allow_html=True)
            rpt_town = "All Towns"
        else:
            st.markdown('<div style="font-size:10px;font-weight:600;color:#64748B;margin-bottom:4px;">Town</div>', unsafe_allow_html=True)
            rpt_town = st.selectbox("tw", _opts("town", "All Towns"),
                                    key=f"rpt_town{_sfx}", label_visibility="collapsed")

    with f5:
        st.markdown('<div style="font-size:10px;font-weight:600;color:#64748B;">&nbsp;</div>', unsafe_allow_html=True)
        ba, bb = st.columns(2)
        with ba: apply_btn = st.button("✓  Apply", key=f"rpt_apply{_sfx}", use_container_width=True, type="primary")
        with bb: reset_btn = st.button("↺  Reset", key=f"rpt_reset{_sfx}", use_container_width=True)

    if reset_btn:
        for k in [f"rpt_period{_sfx}", f"rpt_trans{_sfx}", f"rpt_cust{_sfx}", f"rpt_town{_sfx}",
                  f"rpt_depot{_sfx}", f"rpt_committed{_sfx}"]:
            st.session_state.pop(k, None)
        st.rerun()
    if apply_btn:
        st.session_state[f"rpt_committed{_sfx}"] = {
            "period": rpt_period, "trans": rpt_trans, "cust": rpt_cust, "town": rpt_town, "depot": rpt_depot,
        }

    committed = st.session_state.get(f"rpt_committed{_sfx}", {})
    fp = committed.get("period", rpt_period); ft = committed.get("trans", rpt_trans)
    fc = committed.get("cust", rpt_cust);    fw = committed.get("town", rpt_town)
    fd = committed.get("depot", rpt_depot)

    chips = []
    if fd != "All Depots":  chips.append(("🏭", fd))
    if fp != "All Time":    chips.append(("📅", fp))
    if _show_trans and ft not in ("All Transporters", ""):        chips.append(("🚛", ft[:22]))
    elif _show_ret_type and ft not in ("All Types", ""):          chips.append(("↩", ft[:22]))
    elif not _show_trans and not _show_ret_type and ft not in ("All Customers", ""): chips.append(("👤", ft[:22]))
    if _show_delay and fc not in ("All", ""):                     chips.append(("⏱", fc))
    elif not _show_delay and active in ("pending","cancelled") and fc not in ("All Towns",""):  chips.append(("📍", fc[:18]))
    elif not _show_delay and active not in ("pending","cancelled") and fc not in ("All Customers",""):  chips.append(("👤", fc[:22]))
    if fw != "All Towns" and active not in ("pending", "cancelled"): chips.append(("📍", fw[:18]))
    if chips:
        chip_html = '<div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:10px;"><span style="font-size:10px;color:#64748B;font-weight:600;line-height:26px;">Active:</span>'
        for ico, txt in chips:
            chip_html += f'<span style="display:inline-flex;align-items:center;gap:5px;background:#EFF6FF;border:1px solid #BFDBFE;color:#1D4ED8;font-size:10px;font-weight:600;padding:3px 9px;border-radius:12px;">{ico} {txt}</span>'
        chip_html += '</div>'
        st.markdown(chip_html, unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

    def _apply_filters(src):
        d2 = src.copy()
        if fd != "All Depots" and "depot" in d2.columns:
            d2 = d2[d2["depot"] == fd]
        if fp != "All Time":
            if fp == "Last Month" and "invoice_date" in d2.columns:
                lm2 = today.replace(day=1) - datetime.timedelta(days=1)
                try:
                    d2 = d2[(d2["invoice_date"].dt.month == lm2.month) & (d2["invoice_date"].dt.year == lm2.year)]
                except Exception:
                    pass
            else:
                d2 = _dfilter(d2, fp)
        # f2 slot: transporter / return type / customer depending on status
        if _show_trans:
            if ft != "All Transporters" and "transporter" in d2.columns:
                d2 = d2[d2["transporter"].str.contains(ft, case=False, na=False, regex=False)]
        elif _show_ret_type:
            if ft == "Full Return" and "cancel_reason" in d2.columns:
                d2 = d2[d2["cancel_reason"].fillna("").str.startswith("FULL")]
            elif ft == "Partial Refund" and "cancel_reason" in d2.columns:
                d2 = d2[d2["cancel_reason"].fillna("").str.startswith("PARTIAL")]
        else:
            if ft not in ("All Customers", "") and "customer_name" in d2.columns:
                d2 = d2[d2["customer_name"] == ft]
        # f3 slot: delay status / town / customer depending on status
        if _show_delay:
            if fc == "On-time" and "total_delay" in d2.columns:
                d2 = d2[d2["total_delay"].fillna(0) <= 0]
            elif fc == "Delayed" and "total_delay" in d2.columns:
                d2 = d2[d2["total_delay"].fillna(0) > 0]
        elif active in ("pending", "cancelled"):
            if fc not in ("All Towns", "") and "town" in d2.columns:
                d2 = d2[d2["town"] == fc]
        else:
            if fc not in ("All Customers", "") and "customer_name" in d2.columns:
                d2 = d2[d2["customer_name"] == fc]
        # f4 slot: town (only for non-pending/cancelled)
        if fw != "All Towns" and active not in ("pending", "cancelled") and "town" in d2.columns:
            d2 = d2[d2["town"] == fw]
        return d2

    def _calc_edd_rpt(row):
        return _to_date(row.get("edd"))

    def _add_computed(src):
        if src.empty: return src
        src = src.copy()
        src["_edd"] = src.apply(_calc_edd_rpt, axis=1)
        def _delay(row):
            edd = row.get("_edd"); act = _to_date(row.get("actual_delivery_date"))
            if edd and act: return (act - edd).days
            return None
        src["_delay"] = src.apply(_delay, axis=1)
        return src

    _filt_dfs = {k: _add_computed(_apply_filters(v)) for k, v in _type_dfs.items()}

    st.markdown("<div style='height:2px'></div>", unsafe_allow_html=True)
    nav_cols = st.columns(len(_TYPES), gap="small")
    for ci, (key, icon, label, color, bg_light, bg_active) in enumerate(_TYPES):
        sub = _filt_dfs.get(key, pd.DataFrame()); cnt = len(sub)
        gsv_sub = float(sub["invoice_value"].fillna(0).sum()) if "invoice_value" in sub.columns else 0
        _act = (key == active)
        _shad = f"0 3px 16px {color}33" if _act else "0 1px 4px rgba(15,23,42,.06)"
        _bdr  = f"1.5px solid {color}" if _act else "1.5px solid #E2E8F0"
        _cbg  = bg_active if _act else "#FFFFFF"
        _btn_bg = color if _act else "#F8FAFF"; _btn_fc = "#FFFFFF" if _act else color
        with nav_cols[ci]:
            st.markdown(
                f'<div style="border:{_bdr};border-radius:10px;overflow:hidden;box-shadow:{_shad};margin-bottom:2px;">'
                f'<div style="background:{_cbg};padding:12px 13px 8px;">'
                f'<div style="height:3px;background:{color};border-radius:2px;margin:-12px -13px 10px;"></div>'
                f'<div style="font-size:18px;margin-bottom:4px;">{icon}</div>'
                f'<div style="font-size:9px;font-weight:700;color:#94A3B8;text-transform:uppercase;letter-spacing:.08em;">{label}</div>'
                f'<div style="font-size:22px;font-weight:900;color:{color};line-height:1.1;margin:3px 0 2px;">{cnt}</div>'
                f'<div style="font-size:10px;font-weight:600;color:#374151;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">{_gsv_fmt(gsv_sub)}</div>'
                f'</div></div>', unsafe_allow_html=True)
            _bid = f"rnv_{key}{_sfx}"
            st.markdown(f'<style>#{_bid} [data-testid="stButton"]>button{{background:{_btn_bg}!important;color:{_btn_fc}!important;border:1.5px solid {color}!important;border-radius:6px!important;font-size:10px!important;font-weight:700!important;height:30px!important;width:100%!important;margin-top:4px!important;}}</style><div id="{_bid}">', unsafe_allow_html=True)
            if st.button("✓  Viewing" if _act else "View Invoices", key=f"rnbtn_{key}{_sfx}", use_container_width=True):
                st.session_state[rpt_active_key] = key
                if read_only:
                    st.session_state["adm_active_tab"] = 2
                    st.session_state["_adm_goto_sub"]  = 6
                st.rerun()
            st.markdown('</div>', unsafe_allow_html=True)

    st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)

    _, a_icon, a_label, a_color, a_bg, a_light = next((k, i, l, c, b, g) for k, i, l, c, b, g in _TYPES if k == active)
    act_df = _filt_dfs.get(active, pd.DataFrame()); cnt = len(act_df)
    gsv_a  = float(act_df["invoice_value"].fillna(0).sum()) if "invoice_value" in act_df.columns else 0
    cases_a= float(act_df["no_of_cases"].fillna(0).sum()) if "no_of_cases" in act_df.columns else 0
    avg_v  = gsv_a / cnt if cnt else 0

    st.markdown(
        f'<div style="background:#FFFFFF;border:1px solid #E2E8F0;border-radius:10px;overflow:hidden;box-shadow:0 1px 5px rgba(15,23,42,.05);">'
        f'<div style="padding:10px 16px 9px;border-bottom:1px solid #EEF2F7;display:flex;align-items:center;justify-content:space-between;border-left:4px solid {a_color};">'
        f'<div><div style="font-size:14px;font-weight:800;color:#0F172A;">{a_icon}  {a_label} Report</div>'
        f'<div style="font-size:10px;color:#64748B;margin-top:1px;">{fp}{(" · "+ft) if ft!="All Transporters" else ""}{(" · "+fw) if fw!="All Towns" else ""}</div></div>'
        f'<span style="font-size:9px;font-weight:700;padding:3px 11px;border-radius:10px;background:{a_light};color:{a_color};border:1px solid {a_color}33;">{a_label.upper()}</span>'
        f'</div>'
        f'<div style="display:flex;gap:0;border-bottom:1px solid #EEF2F7;background:#FAFBFC;">'
        f'<div style="flex:1;padding:7px 12px;border-right:1px solid #EEF2F7;"><div style="font-size:8px;font-weight:700;color:#94A3B8;text-transform:uppercase;letter-spacing:.07em;margin-bottom:2px;">Records</div><div style="font-size:15px;font-weight:800;color:{a_color};">{cnt}</div></div>'
        f'<div style="flex:1;padding:7px 12px;border-right:1px solid #EEF2F7;"><div style="font-size:8px;font-weight:700;color:#94A3B8;text-transform:uppercase;letter-spacing:.07em;margin-bottom:2px;">Total Value</div><div style="font-size:15px;font-weight:800;color:#D97706;">{_finr(gsv_a)}</div></div>'
        f'<div style="flex:1;padding:7px 12px;border-right:1px solid #EEF2F7;"><div style="font-size:8px;font-weight:700;color:#94A3B8;text-transform:uppercase;letter-spacing:.07em;margin-bottom:2px;">Total Cases</div><div style="font-size:15px;font-weight:800;color:#0F172A;">{cases_a:.0f}</div></div>'
        f'<div style="flex:1;padding:7px 12px;"><div style="font-size:8px;font-weight:700;color:#94A3B8;text-transform:uppercase;letter-spacing:.07em;margin-bottom:2px;">Avg Value</div><div style="font-size:15px;font-weight:800;color:#0F172A;">{_finr(avg_v) if cnt else "—"}</div></div>'
        f'</div>', unsafe_allow_html=True)

    tb1, tb2, tb3 = st.columns([4, 1.2, 0.8])
    with tb1:
        rpt_srch = st.text_input("s", key=f"rpt_srch_{active}{_sfx}", label_visibility="collapsed",
                                 placeholder=f"🔍  Search invoices, customer, town, LR number…")
    with tb2:
        st.markdown(
            '<div style="display:flex;align-items:center;gap:6px;padding-top:4px;">'
            '<span style="font-size:10px;font-weight:600;color:#64748B;white-space:nowrap;">'
            'Rows per page:</span></div>',
            unsafe_allow_html=True)
    with tb3:
        _pgk = f"rpt_pgsz_{active}{_sfx}"
        if _pgk not in st.session_state: st.session_state[_pgk] = 25
        pgsz = st.selectbox("pgsz", [10, 25, 50, 100],
            index=[10, 25, 50, 100].index(st.session_state[_pgk]),
            key=f"rpt_pgsel_{active}{_sfx}", label_visibility="collapsed")
        st.session_state[_pgk] = pgsz

    if not act_df.empty:
        _EXPORT_FIELDS = {
            "pending":    ["invoice_no", "depot", "customer_name", "town", "invoice_date",
                           "order_receiving_date", "payment_receiving_date", "_edd",
                           "invoice_value", "no_of_cases", "gross_weight_kg", "division", "distance_km", "status"],
            "dispatched": ["invoice_no", "depot", "customer_name", "town", "division", "distance_km", "invoice_date",
                           "dispatch_date", "_edd", "invoice_value", "no_of_cases", "gross_weight_kg",
                           "lr_no", "transporter", "vehicle_no", "vehicle_type", "status"],
            "completed":  ["invoice_no", "depot", "customer_name", "town", "division", "distance_km", "invoice_date",
                           "dispatch_date", "actual_delivery_date", "_edd",
                           "invoice_value", "no_of_cases", "transporter", "total_delay", "_delay", "status"],
            "returned":   ["invoice_no", "depot", "customer_name", "town", "division", "distance_km", "invoice_date",
                           "actual_delivery_date", "receiving_date",
                           "invoice_value", "no_of_cases", "gross_weight_kg", "cancel_reason", "status"],
            "cancelled":  ["invoice_no", "depot", "customer_name", "town", "division", "distance_km", "invoice_date",
                           "invoice_value", "no_of_cases", "gross_weight_kg",
                           "cancel_date", "cancel_reason", "status"],
            "all":        ["invoice_no", "depot", "customer_name", "town", "division", "distance_km", "invoice_date",
                           "invoice_value", "no_of_cases", "status"],
        }
        BASE = _EXPORT_FIELDS.get(active, _EXPORT_FIELDS["all"])
        ec  = [c for c in BASE if c in act_df.columns]
        exp = act_df[ec].copy()

        # For returned: parse cancel_reason into individual columns
        if active == "returned" and "cancel_reason" in exp.columns:
            def _parse_ret_reason(v):
                s = str(v).strip() if v and str(v).strip().lower() not in ("nan", "none", "") else ""
                parts = {p.split(":", 1)[0].strip(): p.split(":", 1)[1].strip()
                         for p in s.split("|") if ":" in p}
                rt = ""
                if s.startswith("FULL"):    rt = "Full Return"
                elif s.startswith("PARTIAL"): rt = "Partial Return"
                return {
                    "return_type":    rt,
                    "credit_note":    parts.get("Credit", ""),
                    "sap_ret_date":   parts.get("SAP", ""),
                    "pieces_returned": parts.get("Pieces", ""),
                    "material_name":  parts.get("Mat", ""),
                }
            _ret_parsed = exp["cancel_reason"].apply(_parse_ret_reason).apply(pd.Series)
            exp = exp.drop(columns=["cancel_reason"])
            exp = pd.concat([exp, _ret_parsed], axis=1)
            # Fetch RetVal for each unique credit note
            _rv_exp = {}
            for _cn in exp["credit_note"].dropna().unique():
                if _cn and str(_cn).strip() not in ("", "—"):
                    try:
                        from sap import get_ret_val
                        _rv_exp[_cn] = get_ret_val(str(_cn).strip())
                    except Exception:
                        _rv_exp[_cn] = ""
            exp["ret_val"] = exp["credit_note"].map(lambda x: _rv_exp.get(str(x).strip(), "") if x else "")
        elif "cancel_reason" in exp.columns:
            def _clean_reason(v):
                s = str(v).strip() if v and str(v).strip().lower() not in ("nan", "none", "") else ""
                if not s: return ""
                if s.startswith("FULL"):    return "Full Return"
                if s.startswith("PARTIAL"): return "Partial Return"
                return s
            exp["cancel_reason"] = exp["cancel_reason"].apply(_clean_reason)
        if "distance_km" in exp.columns:
            exp["distance_km"] = exp["distance_km"].apply(
                lambda x: f'{int(x)} km' if x and float(x) > 0 else "—")
        exp.rename(columns={
            "invoice_no": "Invoice No", "depot": "Depot (Werks)", "customer_name": "Customer Name", "town": "Town",
            "invoice_date": "Invoice Date", "_edd": "Expected Delivery Date",
            "dispatch_date": "Dispatch Date", "actual_delivery_date": "Actual Delivery Date",
            "receiving_date": "Receiving Date", "no_of_cases": "No. of Cases",
            "gross_weight_kg": "Gross Weight (KG)", "distance_km": "Distance", "division": "Division",
            "invoice_value": "Invoice Value (₹)",
            "transporter": "Transporter", "vehicle_no": "Vehicle No", "vehicle_type": "Vehicle Type",
            "lr_no": "LR No", "order_receiving_date": "Order Date",
            "payment_receiving_date": "Payment Date",
            "total_delay": "Total Delay (Days)", "_delay": "Delay vs EDD (Days)",
            "status": "Status", "cancel_reason": "Reason", "cancel_date": "Cancel Date",
            "return_type": "Return Type", "credit_note": "Credit Note",
            "sap_ret_date": "SAP Return Date", "pieces_returned": "Pieces Returned",
            "material_name": "Material Name", "ret_val": "Return Value",
        }, inplace=True)
        for dc_ in ["Invoice Date", "Dispatch Date", "Actual Delivery Date", "Cancel Date",
                    "Receiving Date", "Order Date", "Payment Date"]:
            if dc_ in exp.columns: exp[dc_] = exp[dc_].apply(_fd)
        if "Expected Delivery Date" in exp.columns:
            exp["Expected Delivery Date"] = exp["Expected Delivery Date"].apply(lambda x: _fd(x) if x else "—")
        buf = io.BytesIO()
        exp.to_excel(buf, index=False, engine="openpyxl")
        buf.seek(0)
        st.markdown('<div style="text-align:right;padding:0 0 6px;">', unsafe_allow_html=True)
        st.download_button(f"↓ Export {a_label} ({cnt})", buf.getvalue(),
            f"{depot_no}_{active}_{dt_str}.xlsx",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            key=f"rpt_dl_{active}{_sfx}")
        st.markdown('</div>', unsafe_allow_html=True)

    disp_df = act_df.copy()
    if rpt_srch and not disp_df.empty:
        sl   = rpt_srch.lower()
        mask = pd.Series([False] * len(disp_df), index=disp_df.index)
        for sc_ in ["invoice_no", "depot", "customer_name", "town", "lr_no", "transporter"]:
            if sc_ in disp_df.columns: mask |= disp_df[sc_].astype(str).str.lower().str.contains(sl, na=False)
        disp_df = disp_df[mask]

    _rpk  = f"rpt_pg_{active}{_sfx}"
    if _rpk not in st.session_state: st.session_state[_rpk] = 1
    _rppg = max(1, (-(-len(disp_df) // pgsz)))
    if st.session_state[_rpk] > _rppg: st.session_state[_rpk] = 1
    _rs = (st.session_state[_rpk] - 1) * pgsz; _re = min(_rs + pgsz, len(disp_df))

    col_cfg = {
        "all":        (["invoice_no", "customer_name", "town", "division", "distance_km", "invoice_date", "invoice_value", "no_of_cases", "status"],
                       "1.2fr 1.6fr 0.9fr 0.8fr 0.75fr 0.9fr 1fr 0.7fr 1fr"),
        "pending":    (["invoice_no", "invoice_date", "customer_name", "town", "division", "distance_km", "invoice_value", "no_of_cases", "gross_weight_kg", "order_receiving_date", "payment_receiving_date"],
                       "1.1fr 0.9fr 1.5fr 0.9fr 0.8fr 0.75fr 0.95fr 0.65fr 0.8fr 1fr 1fr"),
        "dispatched": (["invoice_no", "customer_name", "town", "division", "distance_km", "no_of_cases", "gross_weight_kg", "invoice_value", "_edd", "lr_no", "dispatch_date", "transporter", "vehicle_no", "vehicle_type"],
                       "1.1fr 1.4fr 0.8fr 0.75fr 0.7fr 0.6fr 0.65fr 0.85fr 0.9fr 0.85fr 0.9fr 1.2fr 0.85fr 0.85fr"),
        "completed":  (["invoice_no", "invoice_date", "customer_name", "town", "division", "distance_km", "dispatch_date", "actual_delivery_date", "_edd", "invoice_value", "no_of_cases", "total_delay", "transporter"],
                       "1.1fr 0.85fr 1.4fr 0.8fr 0.75fr 0.7fr 0.9fr 1fr 0.9fr 0.95fr 0.6fr 0.65fr 1.2fr"),
        "returned":   (["invoice_no", "invoice_date", "customer_name", "town", "division", "distance_km", "no_of_cases", "gross_weight_kg", "invoice_value", "actual_delivery_date", "receiving_date", "cancel_reason"],
                       "1.1fr 0.85fr 1.4fr 0.8fr 0.75fr 0.7fr 0.65fr 0.65fr 0.9fr 0.95fr 0.95fr 1.5fr"),
        "cancelled":  (["invoice_no", "invoice_date", "customer_name", "town", "division", "distance_km", "no_of_cases", "gross_weight_kg", "invoice_value", "cancel_date", "cancel_reason"],
                       "1.1fr 0.85fr 1.4fr 0.8fr 0.75fr 0.7fr 0.65fr 0.65fr 0.9fr 0.9fr 1.4fr"),
    }
    LABELS = {
        "invoice_no": "Invoice No", "depot": "Depot", "customer_name": "Customer", "town": "Town",
        "invoice_date": "Inv Date", "dispatch_date": "Dispatch Date",
        "_edd": "Exp. Delivery", "actual_delivery_date": "Actual Delivery",
        "_delay": "Delay vs EDD", "total_delay": "Delay (Days)", "invoice_value": "Value (₹)",
        "transporter": "Transporter", "cancel_date": "Cancel Date",
        "cancel_reason": "Reason", "no_of_cases": "Cases", "lr_no": "LR No",
        "gross_weight_kg": "Gross WT (KG)", "receiving_date": "Receiving Date",
        "vehicle_no": "Vehicle No", "vehicle_type": "Vehicle Type",
        "order_receiving_date": "Order Date", "payment_receiving_date": "Payment Date",
        "division": "Division", "distance_km": "Distance (KM)",
        "status": "Status",
    }
    cols_show, _ = col_cfg.get(active, col_cfg["all"])
    # For HQ: inject depot column after invoice_no in every view
    if read_only and "depot" in disp_df.columns and "depot" not in cols_show:
        _ins = cols_show.index("invoice_no") + 1 if "invoice_no" in cols_show else 0
        cols_show = list(cols_show); cols_show.insert(_ins, "depot")
    cols_show = [c for c in cols_show if c in disp_df.columns]

    if disp_df.empty:
        st.markdown('<div style="text-align:center;padding:40px 20px;color:#94A3B8;font-size:12px;">📋 No records found<br><span style="font-size:10px;">Adjust filters or select a different date range</span></div>', unsafe_allow_html=True)
    else:
        hdr = f'<div style="overflow-x:auto;"><table style="width:100%;min-width:860px;border-collapse:collapse;"><thead><tr>'
        for c in cols_show:
            hdr += f'<th style="background:#F1F5F9;color:#475569;font-size:9px;font-weight:700;text-transform:uppercase;letter-spacing:.07em;padding:7px 14px;border-bottom:2px solid #E2E8F0;text-align:left;white-space:nowrap;">{LABELS.get(c, c)}</th>'
        hdr += '</tr></thead><tbody>'
        rows_html = ""
        for ri, (_, row) in enumerate(disp_df.iloc[_rs:_re].iterrows()):
            rows_html += f'<tr style="background:{"#fff" if ri%2==0 else "#FAFBFC"};border-bottom:1px solid #F1F5F9;">'
            for c in cols_show:
                raw = row.get(c, ""); val = _sv(str(raw)) if isinstance(raw, str) else (str(raw) if raw is not None else ""); val = val or "—"
                if c == "invoice_no":    rows_html += f'<td style="padding:8px 14px;"><b style="color:#1D4ED8;">{val}</b></td>'
                elif c == "depot":       rows_html += f'<td style="padding:8px 14px;"><span style="background:#EEF3FF;color:#1E3A7B;font-size:10px;font-weight:700;padding:2px 7px;border-radius:4px;">{val}</span></td>'
                elif c == "invoice_value": rows_html += f'<td style="padding:8px 14px;"><b style="color:#D97706;">{_finr(raw)}</b></td>'
                elif c == "cancel_reason": rows_html += f'<td style="padding:8px 14px;font-size:10px;color:#475569;min-width:200px;">{val}</td>'
                elif c == "_edd":
                    edd_d = raw if isinstance(raw, datetime.date) and not isinstance(raw, datetime.datetime) else (_to_date(raw) if raw else None)
                    if edd_d:
                        edd_str = _fd(edd_d)
                        edd_css = "color:#DC2626;font-weight:700;" if edd_d < today else ("color:#D97706;font-weight:700;" if edd_d == today else "color:#16A34A;font-weight:600;")
                        rows_html += f'<td style="padding:8px 14px;white-space:nowrap;{edd_css}">{edd_str}</td>'
                    else:
                        rows_html += '<td style="padding:8px 14px;color:#9CA3AF;">—</td>'
                elif c == "_delay":
                    if raw is not None and val != "—":
                        try:
                            _dv = int(float(raw))
                            _dc = "#16A34A" if _dv == 0 else ("#D97706" if _dv <= 1 else "#DC2626")
                            _ds = "On-time" if _dv == 0 else f"{_dv}d"
                            rows_html += f'<td style="padding:8px 14px;white-space:nowrap;font-weight:700;color:{_dc};">{_ds}</td>'
                        except Exception:
                            rows_html += '<td style="padding:8px 14px;color:#9CA3AF;">—</td>'
                    else:
                        rows_html += '<td style="padding:8px 14px;color:#9CA3AF;">—</td>'
                elif c == "total_delay":
                    if raw is not None and val != "—":
                        try:
                            _tdv = int(float(raw))
                            _tdc = "#16A34A" if _tdv == 0 else ("#D97706" if _tdv <= 1 else "#DC2626")
                            _tds = "On-time" if _tdv == 0 else f"{_tdv}d"
                            rows_html += f'<td style="padding:8px 14px;white-space:nowrap;font-weight:700;color:{_tdc};">{_tds}</td>'
                        except Exception:
                            rows_html += '<td style="padding:8px 14px;color:#9CA3AF;">—</td>'
                    else:
                        rows_html += '<td style="padding:8px 14px;color:#9CA3AF;">—</td>'
                elif c in ("invoice_date", "dispatch_date", "actual_delivery_date", "cancel_date",
                           "receiving_date", "order_receiving_date", "payment_receiving_date"):
                    rows_html += f'<td style="padding:8px 14px;color:#64748B;white-space:nowrap;">{_fd(_to_date(raw)) if raw and val!="—" else "—"}</td>'
                elif c == "distance_km":
                    try:
                        _dkm = float(raw) if raw not in (None, "", "None", "nan") else 0
                        rows_html += f'<td style="padding:8px 14px;color:#374151;">{"—" if _dkm == 0 else f"{int(_dkm)} km"}</td>'
                    except Exception:
                        rows_html += '<td style="padding:8px 14px;color:#9CA3AF;">—</td>'
                elif c == "customer_name": rows_html += f'<td style="padding:8px 14px;"><b style="color:#0F172A;">{val}</b></td>'
                else: rows_html += f'<td style="padding:8px 14px;color:#374151;">{val}</td>'
            rows_html += '</tr>'
        st.markdown(hdr + rows_html + '</tbody></table></div>', unsafe_allow_html=True)

    st.markdown(
        f'<div style="display:flex;align-items:center;justify-content:space-between;padding:8px 14px;border-top:1px solid #EEF2F7;background:#FAFBFC;">'
        f'<span style="font-size:11px;color:#64748B;">Showing <b>{_rs+1 if len(disp_df) else 0}–{_re}</b> of <b>{len(disp_df)}</b> &nbsp;·&nbsp; Page <b>{st.session_state[_rpk]}</b> of <b>{_rppg}</b></span></div>',
        unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

    def _rpt_rerun():
        if read_only:
            st.session_state["adm_active_tab"] = 2
            st.session_state["_adm_goto_sub"]  = 6
        st.rerun()

    if _rppg > 1:
        pc = st.columns([1, 1, 1.4, 1, 1])
        with pc[0]:
            if st.button("⇤ First", key=f"rf_{active}{_sfx}", use_container_width=True, disabled=st.session_state[_rpk] == 1):
                st.session_state[_rpk] = 1; _rpt_rerun()
        with pc[1]:
            if st.button("‹ Prev", key=f"rp_{active}{_sfx}", use_container_width=True, disabled=st.session_state[_rpk] == 1):
                st.session_state[_rpk] -= 1; _rpt_rerun()
        with pc[2]:
            jmp = st.number_input("Jump to page", min_value=1, max_value=_rppg,
                value=st.session_state[_rpk], key=f"rj_{active}{_sfx}", label_visibility="visible")
            if int(jmp) != st.session_state[_rpk]:
                st.session_state[_rpk] = int(jmp); _rpt_rerun()
        with pc[3]:
            if st.button("Next ›", key=f"rn_{active}{_sfx}", use_container_width=True, disabled=st.session_state[_rpk] >= _rppg):
                st.session_state[_rpk] += 1; _rpt_rerun()
        with pc[4]:
            if st.button("Last ⇥", key=f"rl_{active}{_sfx}", use_container_width=True, disabled=st.session_state[_rpk] >= _rppg):
                st.session_state[_rpk] = _rppg; _rpt_rerun()

    st.markdown("<div style='height:20px'></div>", unsafe_allow_html=True)








