import re
import datetime
from .client import ENTITY, build_key, get_client, SAPODataError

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


_INVOICE_FIELDS = [
    "invoice_no", "depot", "depot_name", "zone", "channel", "division",
    "customer_id", "customer_name", "town", "route_code",
    "order_receiving_date", "invoice_date", "payment_receiving_date", "dispatch_date", "edd",
    "no_of_cases", "gross_weight_kg", "invoice_value",
    "vehicle_no", "vehicle_type", "transporter", "lr_no",
    "agreed_tat", "delay_dispatch", "delay_delivery", "total_delay",
    "status", "cancel_reason", "source",
]

class Invoice:
    invoice_no: str = "";       depot: str = "";          depot_name: str = ""
    zone: str = "";             channel: str = "";        division: str = ""
    customer_id: str = "";      customer_name: str = "";  town: str = ""
    route_code: str = "";       order_receiving_date = None; invoice_date = None
    payment_receiving_date = None; dispatch_date = None;   edd = None
    no_of_cases: float = 0.0
    gross_weight_kg: float = 0.0; invoice_value: float = 0.0
    vehicle_no: str = "";       vehicle_type: str = "";   transporter: str = ""
    lr_no: str = "";            agreed_tat: int = 0;      delay_dispatch: int = 0
    delay_delivery: int = 0;    total_delay: int = 0;     status: str = "Pending"
    cancel_reason: str = "";    source: str = ""

    def to_dict(self) -> dict:
        return {f: getattr(self, f) for f in _INVOICE_FIELDS}


def normalize(raw: dict) -> Invoice:
    r = Invoice()
    r.invoice_no           = raw.get("Vbeln")
    r.depot                = raw.get("Werks")
    r.depot_name           = raw.get("DepotName", "")
    r.zone                 = raw.get("Regio")
    r.channel              = raw.get("Vtweg")
    r.division             = raw.get("Spart")
    r.customer_id          = raw.get("Kunnr")
    r.customer_name        = raw.get("Name1")
    r.town                 = raw.get("Ort01")
    r.order_receiving_date   = _date(raw.get("OrdErdat"))
    r.invoice_date           = _date(raw.get("Fkdat"))
    r.payment_receiving_date = _date(raw.get("PayErdat"))
    r.dispatch_date          = _date(raw.get("DispatchDate"))
    r.edd                    = _date(raw.get("Edd"))
    r.no_of_cases            = float(raw.get("Fkimg") or 0)
    r.gross_weight_kg        = float(raw.get("GrossWt") or 0)
    r.invoice_value          = float(raw.get("Netwr") or 0)
    r.vehicle_no           = raw.get("VehicleNo", "")
    r.vehicle_type         = raw.get("VehicleType", "")
    r.transporter          = raw.get("Transporter", "")
    r.lr_no                = raw.get("LrNo", "")
    r.agreed_tat           = int(raw.get("Tat") or 0)
    r.route_code = raw.get("Route", "")
    r.delay_dispatch       = int(raw.get("DelayDispatch") or 0)
    r.delay_delivery       = int(raw.get("DelayDelivery") or 0)
    r.total_delay          = int(raw.get("TotalDelay") or 0)
    r.status               = raw.get("Status", "") or "Pending"
    r.cancel_reason        = raw.get("CancelReason", "")
    r.source               = raw.get("Source", "sap_live")

    return r


def get_invoices(depot: str, limit: int = 2000) -> list:
    raw = get_client().get(ENTITY["invoice"],
                           params={"$filter": f"Werks eq '{depot.upper()}'",
                                   "$top": str(limit)})
    results = raw.get("results", raw) if isinstance(raw, dict) else raw
    return [normalize(r) for r in results]


def update_invoice(invoice_no: str, depot: str, payload: dict) -> None:
    get_client().patch(ENTITY["invoice"],
                       key=build_key(InvoiceNo=invoice_no, Depot=depot.upper()),
                       payload=payload)


def bulk_create_invoices(records: list) -> dict:
    ok = skip = err = 0
    for rec in records:
        try:
            get_client().post(ENTITY["invoice"], payload={
                "InvoiceNo":    rec.get("invoice_no", ""),
                "Depot":        rec.get("depot", ""),
                "InvoiceDate":  str(rec.get("invoice_date", "") or ""),
                "CustomerName": rec.get("customer_name", ""),
                "Town":         rec.get("town", ""),
                "NoOfCases":    str(rec.get("no_of_cases") or 0),
                "InvoiceValue": str(rec.get("invoice_value") or 0),
                "Status":       rec.get("status", "Pending"),
                "Source":       rec.get("source", "sap_live"),
            })
            ok += 1
        except SAPODataError as e:
            if "duplicate" in str(e).lower() or "exist" in str(e).lower():
                skip += 1
            else:
                err += 1
    return {"imported": ok, "skipped": skip, "errors": err}
