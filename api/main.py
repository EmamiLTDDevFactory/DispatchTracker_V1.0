"""REST API for the Emami Dispatch Intelligence System mobile app.

This is a thin HTTP wrapper around streamlit_app/sap/*.py — the exact
same SAP OData client, entity sets, normalize() functions, and computed
fields (e.g. total_delay) used by the Streamlit app. No SAP business
logic lives here; every endpoint just calls the existing sap.* function
and returns its result as JSON. See streamlit_app/sap/__init__.py for
the underlying functions.
"""
import sys
from pathlib import Path

_STREAMLIT_APP_DIR = str(Path(__file__).resolve().parent.parent / "streamlit_app")
if _STREAMLIT_APP_DIR not in sys.path:
    sys.path.insert(0, _STREAMLIT_APP_DIR)

from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

from typing import Optional

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import sap
from security import Session, get_session, issue_token, require_depot_role

app = FastAPI(title="Emami DIS API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def _sap_error(e: sap.SAPODataError) -> HTTPException:
    return HTTPException(status_code=e.status_code or 502, detail=str(e))


# ── Auth ─────────────────────────────────────────────────────────────────

class OtpRequest(BaseModel):
    email: str


class LoginRequest(BaseModel):
    email: str
    otp: str


@app.post("/auth/otp")
def send_otp(body: OtpRequest):
    try:
        sap.send_otp(body.email.strip())
    except sap.SAPODataError as e:
        raise _sap_error(e)
    return {"sent": True}


@app.post("/auth/login")
def login(body: LoginRequest):
    try:
        result = sap.validate_otp(body.email.strip(), body.otp.strip())
    except sap.SAPODataError as e:
        raise _sap_error(e)

    token = issue_token(result.email, result.role, result.depot_number, result.depots)
    return {
        "token": token,
        "email": result.email,
        "role": result.role,
        "name": result.name,
        "depots": result.depots,
        "depot_number": result.depot_number,
        "depot_name": result.depot_name,
        "sap_kpi": result.sap_kpi,
        "invoices": [inv.to_dict() for inv in result.invoices],
    }


@app.get("/auth/session")
def whoami(session: Session = Depends(get_session)):
    return {
        "email": session.email,
        "role": session.role,
        "depot_number": session.depot_number,
        "depots": session.depots,
        "read_only": session.read_only,
    }


# ── Invoice status caches (Dashboard fetches all 5 in parallel per README) ─

@app.get("/invoices/pending")
def invoices_pending(session: Session = Depends(get_session)):
    try:
        return [r.to_dict() for r in sap.get_pending(session.email)]
    except sap.SAPODataError as e:
        raise _sap_error(e)


@app.get("/invoices/dispatched")
def invoices_dispatched(session: Session = Depends(get_session)):
    try:
        return [r.to_dict() for r in sap.get_dispatch_details(session.email)]
    except sap.SAPODataError as e:
        raise _sap_error(e)


@app.get("/invoices/completed")
def invoices_completed(session: Session = Depends(get_session)):
    try:
        return [r.to_dict() for r in sap.get_completed(session.email)]
    except sap.SAPODataError as e:
        raise _sap_error(e)


@app.get("/invoices/returned")
def invoices_returned(session: Session = Depends(get_session)):
    try:
        return [r.to_dict() for r in sap.get_returned(session.email)]
    except sap.SAPODataError as e:
        raise _sap_error(e)


@app.get("/invoices/cancelled")
def invoices_cancelled(session: Session = Depends(get_session)):
    try:
        return [r.to_dict() for r in sap.get_cancelled(session.email)]
    except sap.SAPODataError as e:
        raise _sap_error(e)


@app.get("/invoices/refresh")
def invoices_refresh(session: Session = Depends(get_session)):
    """Mirrors sap.auth.refresh_invoices — re-pulls the initial invoice list via LoginSet."""
    try:
        return [inv.to_dict() for inv in sap.refresh_invoices(session.email)]
    except sap.SAPODataError as e:
        raise _sap_error(e)


@app.get("/invoices/all")
def invoices_all(depot: str, limit: int = 2000, session: Session = Depends(get_session)):
    try:
        return [inv.to_dict() for inv in sap.get_invoices(depot, limit)]
    except sap.SAPODataError as e:
        raise _sap_error(e)


class UpdateInvoiceRequest(BaseModel):
    depot: str
    payload: dict


@app.patch("/invoices/{invoice_no}")
def update_invoice(invoice_no: str, body: UpdateInvoiceRequest, session: Session = Depends(get_session)):
    try:
        sap.update_invoice(invoice_no, body.depot, body.payload)
    except sap.SAPODataError as e:
        raise _sap_error(e)
    return {"ok": True}


class BulkCreateRequest(BaseModel):
    records: list[dict]


@app.post("/invoices/bulk")
def bulk_create_invoices(body: BulkCreateRequest, session: Session = Depends(get_session)):
    try:
        return sap.bulk_create_invoices(body.records)
    except sap.SAPODataError as e:
        raise _sap_error(e)


# ── Actions (Depot role only — mirrors README's Data Flow "Actions" block) ─

class DispatchRequest(BaseModel):
    invoice_no: str
    werks: str
    row_data: dict
    dispatch_date: str
    lr_no: str
    vehicle_no: str
    vehicle_type: str
    transporter: str
    cases: float


@app.post("/actions/dispatch")
def dispatch_invoice(body: DispatchRequest, session: Session = Depends(get_session)):
    require_depot_role(session)
    try:
        sap.post_dispatch(
            body.invoice_no, body.werks, body.row_data, body.dispatch_date,
            body.lr_no, body.vehicle_no, body.vehicle_type, body.transporter, body.cases,
        )
    except sap.SAPODataError as e:
        raise _sap_error(e)
    return {"ok": True}


class CompleteRequest(BaseModel):
    invoice_no: str
    werks: str
    row_data: dict
    actual_delivery_date: str


@app.post("/actions/complete")
def complete_invoice(body: CompleteRequest, session: Session = Depends(get_session)):
    require_depot_role(session)
    try:
        sap.post_completed(body.invoice_no, body.werks, body.row_data, body.actual_delivery_date)
    except sap.SAPODataError as e:
        raise _sap_error(e)
    return {"ok": True}


class ReturnRequest(BaseModel):
    invoice_no: str
    werks: str
    row_data: dict
    receiving_date: str
    cancel_reason: str


@app.post("/actions/return")
def return_invoice(body: ReturnRequest, session: Session = Depends(get_session)):
    require_depot_role(session)
    try:
        sap.post_returned(body.invoice_no, body.werks, body.row_data, body.receiving_date, body.cancel_reason)
    except sap.SAPODataError as e:
        raise _sap_error(e)
    return {"ok": True}


class CancelRequest(BaseModel):
    invoice_no: str
    werks: str
    row_data: dict
    cancel_date: str
    cancel_reason: str


@app.post("/actions/cancel")
def cancel_invoice(body: CancelRequest, session: Session = Depends(get_session)):
    require_depot_role(session)
    try:
        sap.post_cancel(body.invoice_no, body.werks, body.row_data, body.cancel_date, body.cancel_reason)
    except sap.SAPODataError as e:
        raise _sap_error(e)
    return {"ok": True}


# ── Lookups ──────────────────────────────────────────────────────────────

@app.get("/transport")
def transport(route_code: str, session: Session = Depends(get_session)):
    try:
        return sap.get_transporters(route_code)
    except sap.SAPODataError as e:
        raise _sap_error(e)


@app.get("/credit/{credit_note}")
def credit(credit_note: str, session: Session = Depends(get_session)):
    try:
        return {"ret_val": sap.get_ret_val(credit_note)}
    except sap.SAPODataError as e:
        raise _sap_error(e)


@app.get("/health")
def health():
    return {"status": "ok"}


# Lambda adapter for AWS API Gateway + Lambda
# When deployed with AWS SAM / Lambda, AWS looks for the handler
# named `main.handler` (module.function). Mangum adapts ASGI apps
# (FastAPI) to the Lambda event model.
try:
    from mangum import Mangum
    handler = Mangum(app)
except Exception:
    # Mangum won't be available in local dev unless installed; ignore.
    handler = None
