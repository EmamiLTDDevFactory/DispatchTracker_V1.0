import re
import datetime
from .client import ENTITY, get_client

_ODATA_DATE = re.compile(r'/Date\((-?\d+)\)/')


def _date(val):
    if not val:
        return None
    s = str(val)
    m = _ODATA_DATE.match(s)
    if m:
        return datetime.date.fromtimestamp(int(m.group(1)) / 1000)
    try:
        return datetime.date.fromisoformat(s[:10])
    except ValueError:
        return None


_RET_FIELDS = [
    "invoice_no", "depot", "customer_name", "town",
    "no_of_cases", "gross_weight_kg", "invoice_value",
    "invoice_date", "actual_delivery_date",
    "cancel_reason", "receiving_date",
    "status",
]


class ReturnedInvoice:
    invoice_no: str = "";          depot: str = "";             customer_name: str = "";     town: str = ""
    no_of_cases: float = 0.0;     gross_weight_kg: float = 0.0; invoice_value: float = 0.0
    invoice_date = None;           actual_delivery_date = None
    cancel_reason: str = "";       receiving_date: str = ""
    status: str = "Returned"

    def to_dict(self) -> dict:
        return {f: getattr(self, f) for f in _RET_FIELDS}


def normalize(raw: dict) -> ReturnedInvoice:
    r = ReturnedInvoice()
    r.invoice_no           = raw.get("Vbeln", "")
    r.depot                = raw.get("Werks", "")
    r.customer_name        = raw.get("Name1", "")
    r.town                 = raw.get("Ort01", "")
    r.no_of_cases          = float(raw.get("Fkimg") or 0)
    r.gross_weight_kg      = float(raw.get("GrossWt") or 0)
    r.invoice_value        = float(raw.get("Netwr") or 0)
    r.invoice_date         = _date(raw.get("Fkdat"))
    r.actual_delivery_date = _date(raw.get("ActDelDate"))
    r.cancel_reason  = raw.get("CanRsn", "")
    r.receiving_date = _date(raw.get("RecDate"))
    r.status               = raw.get("Status", "") or "Returned"
    return r


def _odata_date(val) -> str:
    if not val:
        return ""
    try:
        if isinstance(val, str):
            d = datetime.date.fromisoformat(val[:10])
        elif isinstance(val, datetime.datetime):
            d = val.date()
        elif isinstance(val, datetime.date):
            d = val
        else:
            return ""
        ms = int(datetime.datetime(d.year, d.month, d.day,
                                   tzinfo=datetime.timezone.utc).timestamp() * 1000)
        return f"/Date({ms})/"
    except Exception:
        return ""


def post_returned(invoice_no: str, werks: str, row_data: dict,
                  receiving_date: str, cancel_reason: str) -> None:
    def _s(v): return str(v) if v is not None else ""
    def _n(v): return str(v) if v not in (None, "", "None", "nan") and str(v).strip() not in ("", "nan") else "0"
    def _d(v): return _odata_date(v) or None
    payload = {
        "Vbeln":      invoice_no,
        "Werks":      werks,
        "Name1":      _s(row_data.get("customer_name")),
        "Ort01":      _s(row_data.get("town")),
        "Fkimg":      _n(row_data.get("no_of_cases")),
        "GrossWt":    _n(row_data.get("gross_weight_kg")),
        "Netwr":      _n(row_data.get("invoice_value")),
        "CanRsn":     cancel_reason,
        "Fkdat":      _d(row_data.get("invoice_date")),
        "ActDelDate": _d(row_data.get("actual_delivery_date")),
        "RecDate":    _d(receiving_date),
    }
    get_client().post(ENTITY["invoice_ret"], payload=payload)
def get_returned(email: str) -> list[ReturnedInvoice]:
    raw     = get_client().get(ENTITY["invoice_ret"], params={"$filter": f"Email eq '{email}'"})
    records = raw.get("results", raw) if isinstance(raw, dict) else raw
    return [normalize(r) for r in (records if isinstance(records, list) else [])]
