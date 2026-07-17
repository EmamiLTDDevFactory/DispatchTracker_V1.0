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


_COMP_FIELDS = [
    "invoice_no", "depot", "customer_name", "town",
    "no_of_cases", "gross_weight_kg", "invoice_value",
    "invoice_date", "dispatch_date", "actual_delivery_date",
    "transporter", "agreed_tat", "total_delay",
    "edd", "status",
]


class CompletedInvoice:
    invoice_no: str = "";            depot: str = "";              customer_name: str = "";     town: str = ""
    no_of_cases: float = 0.0;       gross_weight_kg: float = 0.0; invoice_value: float = 0.0
    invoice_date = None;             dispatch_date = None;         actual_delivery_date = None
    transporter: str = "";           agreed_tat: int = 0;          total_delay: int = 0
    edd = None;                      status: str = "Completed"

    def to_dict(self) -> dict:
        return {f: getattr(self, f) for f in _COMP_FIELDS}


def normalize(raw: dict) -> CompletedInvoice:
    c = CompletedInvoice()
    c.invoice_no          = raw.get("Vbeln", "")
    c.depot               = raw.get("Werks", "")
    c.customer_name       = raw.get("Name1", "")
    c.town                = raw.get("Ort01", "")
    c.no_of_cases         = float(raw.get("Fkimg") or 0)
    c.gross_weight_kg     = float(raw.get("GrossWt") or 0)
    c.invoice_value       = float(raw.get("Netwr") or 0)
    c.invoice_date        = _date(raw.get("Fkdat"))
    c.dispatch_date        = _date(raw.get("DispatchDate") or raw.get("Disptdat") or raw.get("Dispdat") or raw.get("Wadat_ist"))
    c.actual_delivery_date = _date(raw.get("ActDelDate"))
    c.transporter          = (raw.get("Transporter") or raw.get("Tdname") or
                               raw.get("CarrName") or raw.get("Lifex") or raw.get("ForwardAgent") or "")
    c.agreed_tat           = int(float(raw.get("AgreedTat") or 0))
    c.edd                  = _date(raw.get("Edd"))
    if c.actual_delivery_date and c.edd:
        c.total_delay = (c.actual_delivery_date - c.edd).days
    else:
        c.total_delay = 0
    c.status               = raw.get("Status", "") or "Completed"
    return c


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


def post_completed(invoice_no: str, werks: str, row_data: dict,
                   actual_delivery_date: str) -> None:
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
        "ActDelDate": _odata_date(actual_delivery_date),
        "Transporter":_s(row_data.get("transporter")),
    }
    for _key, _src in (("Fkdat", row_data.get("invoice_date")),
                       ("DispatchDate", row_data.get("dispatch_date"))):
        _val = _d(_src)
        if _val:
            payload[_key] = _val
    get_client().post(ENTITY["invoice_comp"], payload=payload)

def get_completed(email: str) -> list[CompletedInvoice]:
    raw     = get_client().get(ENTITY["invoice_comp"], params={"$filter": f"Email eq '{email}'"})
    records = raw.get("results", raw) if isinstance(raw, dict) else raw
    return [normalize(r) for r in (records if isinstance(records, list) else [])]

