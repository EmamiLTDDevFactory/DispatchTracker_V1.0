from .client import ENTITY, get_client

_TRSP_FIELDS = ["route_code", "transporter_name"]


class Transporter:
    route_code: str = ""
    transporter_name: str = ""

    def to_dict(self) -> dict:
        return {f: getattr(self, f) for f in _TRSP_FIELDS}


def normalize(raw: dict) -> Transporter:
    t = Transporter()
    t.route_code       = raw.get("Route", "")
    t.transporter_name = (raw.get("Transporter") or "").strip()
    return t


def get_transporters(route_code: str) -> list:
    """Return transporter name list for a route code."""
    if not route_code or str(route_code).strip() == "":
        return []

    raw = get_client().get(ENTITY["transport"],
                           params={"$filter": f"Route eq '{str(route_code).strip()}'"})

    records = raw.get("results") or raw.get("value") or [] if isinstance(raw, dict) else raw if isinstance(raw, list) else []

    names = set()
    for r in records:
        if isinstance(r, dict):
            name = normalize(r).transporter_name
            if name:
                names.add(name)
    return sorted(names)
