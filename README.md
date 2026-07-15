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
│       ├── invoices_pend.py        InvoicePendSet — pending invoices
│       ├── invoices_disp.py        InvoiceDispSet — dispatch records
│       ├── invoices_comp.py        InvoiceCompSet — completed deliveries
│       ├── invoices_ret.py         InvoiceRetSet — returned invoices
│       └── invoices_canc.py        InvoiceCancSet — cancelled invoices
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
| DIS Gateway | http://localhost:8501  |

---

## Environment Variables

Copy `.env.example` to `.env` and fill in values. The `.env` file must never be committed.

| Variable        | Required | Description                                                                 |
|-----------------|----------|-----------------------------------------------------------------------------|
| `SAP_ODATA_URL` | Yes      | SAP OData base URL (e.g. `https://host/sap/opu/odata/sap/ZIT_DISP_INTL_ANALYTICS_SRV`) |
| `SAP_USERNAME`  | Yes      | SAP technical user                                                          |
| `SAP_PASSWORD`  | Yes      | SAP technical user password                                                 |
| `SAP_TIMEOUT`   | No       | HTTP request timeout in seconds (default: `30`)                             |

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

| Tab           | Depot (D)                                      | HQ (H)                                  |
|---------------|------------------------------------------------|-----------------------------------------|
| **Dashboard** | KPI cards, charts, business insights           | Same + depot-wise breakdown and charts  |
| **Pending**   | View and dispatch invoices                     | Read-only                               |
| **Dispatched**| Mark delivered, return, or cancel              | Read-only with depot filter             |
| **Completed** | View delivered invoices, upload/view POD       | Read-only with depot filter             |
| **Returned**  | View return log                                | Read-only with depot filter             |
| **Cancelled** | View cancelled invoices                        | Read-only with depot filter             |
| **Reports**   | Filter, search, export Excel across all statuses | Same + depot filter                   |

---

## SAP Integration

All data flows through SAP OData service `ZIT_DISP_INTL_ANALYTICS_SRV`.

| Entity Set       | Purpose                                              |
|------------------|------------------------------------------------------|
| `OtpGenSet`      | Trigger OTP email                                    |
| `LoginSet`       | Authenticate; returns KPI counts and invoice list    |
| `InvoiceSet`     | Read all invoices, update, bulk create               |
| `InvoicePendSet` | Pending invoices tab                                 |
| `InvoiceDispSet` | Dispatched invoices tab (includes EDD from SAP)      |
| `InvoiceCompSet` | Completed deliveries tab (includes EDD from SAP)     |
| `InvoiceRetSet`  | Returned invoices tab                                |
| `InvoiceCancSet` | Cancelled invoices tab                               |
| `DepotSet`       | Depot lookup                                         |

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
        └── InvoiceCancSet  → canc_cache

Actions (Depot role only)
    ├── Dispatch  → POST InvoiceDispSet
    ├── Deliver   → POST InvoiceCompSet
    ├── Return    → POST InvoiceRetSet
    └── Cancel    → POST InvoiceCancSet
```

---

© 2026 Emami Limited · Dispatch Intelligence System