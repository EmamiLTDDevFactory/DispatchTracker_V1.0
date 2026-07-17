from .client import ENTITY, get_client, build_key

_CREDIT_FIELDS = ["credit_note", "ret_val"]


class Credit:
    credit_note: str = ""
    ret_val: str = ""

    def to_dict(self) -> dict:
        return {f: getattr(self, f) for f in _CREDIT_FIELDS}


def normalize(raw: dict) -> Credit:
    c = Credit()
    c.credit_note = (raw.get("CreditNote") or "").strip()
    c.ret_val     = (raw.get("RetVal") or "").strip()
    return c


def get_ret_val(credit_note: str) -> str:
    """Return RetVal for a given credit note number."""
    if not credit_note or str(credit_note).strip() == "":
        return ""

    key = build_key(CreditNote=str(credit_note).strip())
    raw = get_client().get(ENTITY["credit"], key=key)

    if isinstance(raw, dict):
        return normalize(raw).ret_val
    return ""
