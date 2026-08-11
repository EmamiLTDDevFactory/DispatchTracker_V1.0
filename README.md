# Emami Dispatch Intelligence System (DIS)

Enterprise logistics dispatch management platform for Emami Limited. Tracks invoices end-to-end — from SAP through pending, dispatch, delivery, returns, and cancellations — across all depots nationwide.

**Stack:** Python 3.12 · Streamlit · SAP OData · Plotly · pandas

---

## Table of Contents

- [Project Structure](#project-structure)
- [Quick Start](#quick-start)
- [Environment Variables](#environment-variables)
- [Authentication Flow](#authentication-flow)
- [Roles & Permissions](#roles--permissions)
- [Panel Overview](#panel-overview)
- [SAP Integration](#sap-integration)
- [Data Flow](#data-flow)

---

## Project Structure

```
emami_dis_dispatch/
├── streamlit_app/
│   ├── app.py                      Gateway router — login, session, page routing
│   ├── main_panel.py               Main panel — all tabs, top bar, data loading
│   ├── dis_shared_components.py    Shared render functions (all tab UIs)
│   └── sap/
│       ├── client.py               SAP OData HTTP client (CSRF, auth, retry)
│       ├── auth.py                 OTP login — OtpGenSet + LoginSet
│       ├── invoices.py             InvoiceSet — read, update, bulk create
│       ├── invoices_pend.py        InvoicePendSet — pending invoices (division, distance_km)
│       ├── invoices_disp.py        InvoiceDispSet — dispatch records
│       ├── invoices_comp.py        InvoiceCompSet — completed deliveries (total_delay computed)
│       ├── invoices_ret.py         InvoiceRetSet — returned invoices
│       ├── invoices_canc.py        InvoiceCanSet — cancelled invoices
│       ├── transport.py            TransportSet — transporter list by route code
│       └── credit.py               CreditSet — credit note → RetVal lookup
├── .streamlit/
│   └── config.toml                 Streamlit theme config
├── requirements.txt
├── .env.example                    Environment variable template
└── start.sh                        One-command startup script
```

---

## Quick Start

### 1. Prerequisites

- Python 3.12+
- SAP OData service `ZIT_DISP_INTL_ANALYTICS_SRV` accessible from the host

### 2. Create virtual environment & install dependencies

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Configure environment

```bash
cp .env.example .env
# Edit .env — set SAP_ODATA_URL, SAP_USERNAME, SAP_PASSWORD
```

### 4. Start the app

```bash
chmod +x start.sh && ./start.sh
```

Or directly:

```bash
streamlit run streamlit_app/app.py
```

### 5. Access

| Service     | URL                    |
|-------------|------------------------|
| DIS Gateway | http://localhost:8500  |

---

## Environment Variables

Copy `.env.example` to `.env` and fill in values. The `.env` file must never be committed.

| Variable        | Required | Description                                                                 |
|-----------------|----------|-----------------------------------------------------------------------------|
| `SAP_BASE_URL` | Yes | Dispatch OData base URL (e.g. `http://emamidev.emami.local:8080/sap/opu/odata/sap/ZIT_DISP_INTL_ANALYTICS_SRV`) |
| `AZURE_OAUTH_TOKEN_URL` | Yes | Entra tenant OAuth v2 token endpoint |
| `AZURE_CLIENT_ID` | Yes | Application (client) ID for this DIS app |
| `AZURE_CLIENT_SECRET` | Yes | Client secret for this DIS app; keep only in `.env`/Streamlit Secrets |
| `AZURE_SCOPE` | Yes | SAP API resource scope, normally `api://<sap-api-app-id>/.default` |
| `SAP_ODATA_URL` | No | Legacy alias for `SAP_BASE_URL`; used only if `SAP_BASE_URL` is unset |
| `SAP_USERNAME` / `SAP_PASSWORD` | No | Legacy Basic Auth fallback; leave blank for OAuth |
| `SAP_TIMEOUT`   | No       | HTTP request timeout in seconds (default: `30`)                             |
| `SAP_CSRF_ENABLED` | No | Set `false` for an OAuth API gateway that does not expose SAP CSRF tokens |

`python-dotenv` loads `.env` for local development. In Streamlit Community Cloud,
set the same values as root-level entries in the app's Secrets settings; do not upload
or commit a `.env` file.

---

## Authentication Flow

Login is OTP-based via SAP — no passwords are stored in DIS.

1. User enters their registered email → app calls `OtpGenSet` to trigger OTP delivery
2. User enters the OTP → app calls `LoginSet` to authenticate
3. SAP returns role, depot codes, KPI counts, and an initial invoice list
4. Session is established and the panel loads automatically

---

## Roles & Permissions

Both roles share the same panel (`main_panel.py`). Role determines visibility and whether actions are enabled.

| Role | Access |
|------|--------|
| `D` — Depot | Own depot only. Full action controls: dispatch, deliver, return, cancel. |
| `H` — HQ | All depots. Read-only with depot filter and depot-wise overview on dashboard. |

---

## Panel Overview

| Tab           | Depot (D)                                                   | HQ (H)                                          |
|---------------|-------------------------------------------------------------|-------------------------------------------------|
| **Dashboard** | 12 KPI cards, charts, business insights, SLA analysis       | Same + depot-wise table, top towns/customers    |
| **Pending**   | View and dispatch invoices (division, distance shown)       | Read-only with depot filter                     |
| **Dispatched**| Mark delivered, return, or cancel                           | Read-only with depot filter                     |
| **Completed** | Expanded card view, upload/view POD, initiate return        | Full-width expanded card (8 columns)            |
| **Returned**  | View return log with credit note & RetVal                   | Read-only with depot filter                     |
| **Cancelled** | View cancelled invoices                                     | Read-only with depot filter                     |
| **Reports**   | Filter, search, export Excel — division & distance in all   | Same + depot filter                             |

### Dashboard KPIs (3 rows × 4)

| Row | Cards |
|-----|-------|
| 1 | Total Invoices · Pending · Dispatched · Delivered |
| 2 | Returned · Cancelled · Total GSV · Total Cases |
| 3 | On-Time % · Avg Delay · Return Rate · Cancel Rate |

### Dashboard — HQ Analytics

- **Business Insights:** Best Depot · Highest GSV Customer · Highest Volume Town · Worst Depot
- **SLA Analysis:** Best vs Worst Depots by avg delay · Orders vs SLA Breach Severity · Delay Severity table
- **Depot-wise Best & Worst Transporter:** ranked by on-time %, tiebreak by avg delay
- **Depot Overview table:** per-depot counts (Pending/Dispatched/Completed/Returned/Cancelled), GSV, Cases
- **Charts:** Top Towns · Top Customers

---

## SAP Integration

All data flows through SAP OData service `ZIT_DISP_INTL_ANALYTICS_SRV`.

| Entity Set       | Purpose                                                         |
|------------------|-----------------------------------------------------------------|
| `OtpGenSet`      | Trigger OTP email                                               |
| `LoginSet`       | Authenticate; returns KPI counts and invoice list               |
| `InvoiceSet`     | Read all invoices, update, bulk create                          |
| `InvoicePendSet` | Pending invoices — includes `Spart` (division), `Distz` (km)   |
| `InvoiceDispSet` | Dispatched invoices — includes EDD, LR No, vehicle info         |
| `InvoiceCompSet` | Completed deliveries — `total_delay` computed from EDD vs actual|
| `InvoiceRetSet`  | Returned invoices — receiving date, cancel reason               |
| `InvoiceCanSet`  | Cancelled invoices — cancel date, cancel reason                 |
| `DepotSet`       | Depot lookup                                                    |
| `TransportSet`   | Transporter list filtered by route code                         |
| `CreditSet`      | Credit note → RetVal lookup (key: `CreditNote`)                 |

### Key Computed Fields

| Field | Source | Logic |
|-------|--------|-------|
| `total_delay` | `InvoiceCompSet` | `actual_delivery_date − edd` in days (0 if either missing) |
| `_edd` | `InvoiceDispSet` / `InvoiceCompSet` | EDD from SAP, colour-coded red/amber/green |
| `division` | `InvoicePendSet` | SAP field `Spart` |
| `distance_km` | `InvoicePendSet` | SAP field `Distz` |

---

## Data Flow

```
SAP Login (OTP)
    └── LoginSet → role, depot codes, KPI counts, initial invoice list

Dashboard load
    └── Fetches all 5 status caches in parallel:
        ├── InvoicePendSet  → pend_cache
        ├── InvoiceDispSet  → disp_cache
        ├── InvoiceCompSet  → comp_cache
        ├── InvoiceRetSet   → ret_cache
        └── InvoiceCanSet   → canc_cache

Actions (Depot role only)
    ├── Dispatch  → POST InvoiceDispSet  (LR No, vehicle, transporter, EDD)
    ├── Deliver   → POST InvoiceCompSet  (actual delivery date)
    ├── Return    → POST InvoiceRetSet   (credit note, RetVal, return type)
    └── Cancel    → POST InvoiceCanSet   (cancel reason, cancel date)

Lookups
    ├── Transporter list  → GET TransportSet?$filter=Route eq '...'
    └── RetVal            → GET CreditSet(CreditNote='...')
```

---

© 2026 Emami Limited · Dispatch Intelligence System
