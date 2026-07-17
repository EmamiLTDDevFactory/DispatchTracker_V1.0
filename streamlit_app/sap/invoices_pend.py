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


_PEND_FIELDS = [
    "invoice_no", "depot", "zone", "channel", "division",
    "customer_id", "customer_name", "town", "route_code",
    "order_receiving_date", "invoice_date", "payment_receiving_date",
    "no_of_cases", "gross_weight_kg", "invoice_value",
    "agreed_tat", "delay_dispatch", "distance_km",
    "edd", "status",
]


class PendingInvoice:
    invoice_no: str = "";        depot: str = "";             zone: str = ""
    channel: str = "";           division: str = "";          customer_id: str = ""
    customer_name: str = "";     town: str = "";              route_code: str = ""
    order_receiving_date = None; invoice_date = None;         payment_receiving_date = None
    no_of_cases: float = 0.0;   gross_weight_kg: float = 0.0; invoice_value: float = 0.0
    agreed_tat: int = 0;         delay_dispatch: int = 0;     distance_km: float = 0.0
    edd = None;                  status: str = "Pending"

    def to_dict(self) -> dict:
        return {f: getattr(self, f) for f in _PEND_FIELDS}


def normalize(raw: dict) -> PendingInvoice:
    p = PendingInvoice()
    p.invoice_no             = raw.get("Vbeln", "")
    p.depot                  = raw.get("Werks", "")
    p.zone                   = raw.get("Regio", "")
    p.channel                = raw.get("Vtweg", "")
    p.division               = raw.get("Spart", "")
    p.customer_id            = raw.get("Kunnr", "")
    p.customer_name          = raw.get("Name1", "")
    p.town                   = raw.get("Ort01", "")
    p.route_code             = raw.get("Route", "")
    p.order_receiving_date   = _date(raw.get("OrdErdat"))
    p.invoice_date           = _date(raw.get("Fkdat"))
    p.payment_receiving_date = _date(raw.get("PayErdat"))
    p.no_of_cases            = float(raw.get("Fkimg") or 0)
    p.gross_weight_kg        = float(raw.get("GrossWt") or 0)
    p.invoice_value          = float(raw.get("Netwr") or 0)
    p.agreed_tat             = int(raw.get("Tat") or 0)
    p.distance_km            = float(raw.get("Distz") or 0)
    p.edd                    = _date(raw.get("Edd"))
    p.status                 = raw.get("Status", "") or "Pending"
    return p

def get_pending(email: str) -> list[PendingInvoice]:
    raw     = get_client().get(ENTITY["invoice_pend"], params={"$filter": f"Email eq '{email}'"})
    records = raw.get("results", raw) if isinstance(raw, dict) else raw
    return [normalize(r) for r in (records if isinstance(records, list) else [])]


