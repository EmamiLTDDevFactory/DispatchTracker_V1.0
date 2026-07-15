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


_DISP_FIELDS = [
    "invoice_no", "depot", "customer_name", "town",
    "no_of_cases", "gross_weight_kg", "invoice_value",
    "edd", "lr_no", "dispatch_date",
    "transporter", "vehicle_no", "vehicle_type",
    "status", "cancel_reason",
    "invoice_date",
    "order_receiving_date", "payment_receiving_date",
]


class DispatchDetail:
    invoice_no: str = "";          depot: str = "";               customer_name: str = "";      town: str = ""
    no_of_cases: float = 0.0;     gross_weight_kg: float = 0.0; invoice_value: float = 0.0
    edd = None;                    lr_no: str = "";               dispatch_date = None
    transporter: str = "";         vehicle_no: str = "";          vehicle_type: str = ""
    status: str = "Dispatched";   cancel_reason: str = ""
    invoice_date = None
    order_receiving_date = None;   payment_receiving_date = None

    def to_dict(self) -> dict:
        return {f: getattr(self, f) for f in _DISP_FIELDS}


def normalize(raw: dict) -> DispatchDetail:
    d = DispatchDetail()
    d.invoice_no             = raw.get("Vbeln", "")
    d.depot                  = raw.get("Werks", "")
    d.customer_name          = raw.get("Name1", "")
    d.town                   = raw.get("Ort01", "")
    d.no_of_cases            = float(raw.get("Fkimg") or 0)
    d.gross_weight_kg        = float(raw.get("GrossWt") or 0)
    d.invoice_value          = float(raw.get("Netwr") or 0)
    d.edd                    = _date(raw.get("Edd"))
    d.lr_no                  = raw.get("LrNo", "")
    d.dispatch_date          = _date(raw.get("DispatchDate"))
    d.transporter            = raw.get("Transporter", "")
    d.vehicle_no             = raw.get("VehicleNo", "")
    d.vehicle_type           = raw.get("VehicleType", "")
    d.status                 = raw.get("Status", "") or "Dispatched"
    d.cancel_reason          = raw.get("CancelReason", "")
    d.invoice_date           = _date(raw.get("Fkdat"))
    d.order_receiving_date   = _date(raw.get("OrdErdat"))
    d.payment_receiving_date = _date(raw.get("PayErdat"))
    return d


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


def get_dispatch_details(email: str) -> list[DispatchDetail]:
    raw     = get_client().get(ENTITY["invoice_disp"], params={"$filter": f"Email eq '{email}'"})
    records = raw.get("results", raw) if isinstance(raw, dict) else raw
    return [normalize(r) for r in (records if isinstance(records, list) else [])]


def post_dispatch(invoice_no: str, werks: str, row_data: dict,
                  dispatch_date: str, lr_no: str, vehicle_no: str,
                  vehicle_type: str, transporter: str, cases: float) -> None:
    def _s(v): return str(v) if v is not None else ""
    def _n(v): return str(v) if v not in (None, "", "None", "nan") and str(v).strip() not in ("", "nan") else "0"
    def _d(v): return _odata_date(v) or None
    payload = {
        "Vbeln":       invoice_no,
        "Werks":       werks,
        "Name1":       _s(row_data.get("customer_name")),
        "Ort01":       _s(row_data.get("town")),
        "Fkimg":       _n(cases),
        "GrossWt":     _n(row_data.get("gross_weight_kg")),
        "Netwr":       _n(row_data.get("invoice_value")),
        "LrNo":        lr_no,
        "VehicleNo":   vehicle_no,
        "VehicleType": vehicle_type,
        "Transporter": transporter,
    }
    for _key, _src in (("Fkdat",        row_data.get("invoice_date")),
                       ("OrdErdat",     row_data.get("order_receiving_date")),
                       ("PayErdat",     row_data.get("payment_receiving_date")),
                       ("DispatchDate", dispatch_date)):
        _val = _d(_src)
        if _val:
            payload[_key] = _val
    get_client().post(ENTITY["invoice_disp"], payload=payload)

