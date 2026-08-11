from dataclasses import dataclass, field
from .client import ENTITY, build_key, get_client, SAPODataError
from .invoices import Invoice, normalize as normalize_invoice

_ROLE_MAP = {"D": "depot", "H": "hq"}



@dataclass
class LoginResult:
    email: str = ""
    role: str = "depot"
    name: str = ""
    depots: list = field(default_factory=list)
    depot_number: str = ""
    depot_name: str = ""
    zone: str = ""
    invoices: list[Invoice] = field(default_factory=list)
    sap_kpi: dict = field(default_factory=dict)


def normalize_login_response(raw: dict, fallback_email: str = "") -> LoginResult:
    if raw.get("Type", "").upper() == "E":
        raise SAPODataError(raw.get("Message", "SAP login failed"))

    inv_list = [
        normalize_invoice(r)
        for r in raw.get("NAV_LoginToInv", {}).get("results", [])
    ]

    werks_list = [
        entry.get("Werks", "")
        for entry in raw.get("NAV_LoginToDepot", {}).get("results", [])
        if entry.get("Werks")
    ]
    if not werks_list:
        werks_list = sorted({inv.depot for inv in inv_list if inv.depot})

    def _int_or_none(v):
        if v is None or str(v).strip() == "":
            return None
        try: return int(v)
        except (ValueError, TypeError):
            try: return int(float(v))
            except Exception: return None

    return LoginResult(
        email=raw.get("Email", fallback_email),
        role=_ROLE_MAP.get(raw.get("Role", ""), "depot"),
        name=raw.get("Name", ""),
        depots=werks_list,
        depot_number=werks_list[0] if werks_list else "",
        invoices=inv_list,
        sap_kpi={
            "pend_no": _int_or_none(raw.get("PendNo")),
            "disp_no": _int_or_none(raw.get("DispNo")),
            "comp_no": _int_or_none(raw.get("CompNo")),
            "canc_no": _int_or_none(raw.get("CancNo")),
            "ret_no":  _int_or_none(raw.get("RetNo")),
        },
    )


def refresh_invoices(email: str) -> list:
    payload = {
        "Email": email,
        "Otp": "",
        "Type": "",
        "Message": "",
        "Role": "",
        "Name": "",
        "NAV_LoginToDepot": {"results": [{"Werks": ""}]},
        "NAV_LoginToInv": {
            "results": [{
                "Vbeln": "", "Fkdat": None, "Werks": "", "Regio": "",
                "Vtweg": "", "Spart": "", "Kunnr": "", "Name1": "",
                "Bzirk": "", "OrdErdat": None, "OrdErzet": None,
                "PayErdat": None, "PayErzet": None,
                "Fkimg": None, "Netwr": None, "GrossWt": None,
            }]
        },
    }
    raw = get_client().post(ENTITY["login"], payload, csrf=False)
    return [
        normalize_invoice(r)
        for r in raw.get("NAV_LoginToInv", {}).get("results", [])
    ]


def send_otp(email: str) -> None:
    raw = get_client().get(
        ENTITY["otp"],
        key=build_key(Email=email),
    )
    if raw.get("Type", "").upper() == "E":
        raise SAPODataError(raw.get("Message", "Failed to send OTP"))


def validate_otp(email: str, otp: str) -> LoginResult:
    payload = {
        "Email": email,
        "Otp": otp,
        "Type": "",
        "Message": "",
        "Role": "",
        "Name": "",
        "PendNo": "",
        "RetNo": "",
        "CompNo": "",
        "CancNo": "",
        "DispNo": "",
        "NAV_LoginToDepot": {"results": [{"Werks": ""}]},
        "NAV_LoginToInv": {
            "results": [{
                "Vbeln": "",
                "Fkdat": None,
                "Werks": "",
                "Regio": "",
                "Vtweg": "",
                "Spart": "",
                "Kunnr": "",
                "Name1": "",
                "Bzirk": "",
                "OrdErdat": None,
                "OrdErzet": None,
                "PayErdat": None,
                "PayErzet": None,
                "Fkimg": None,
                "Netwr": None,
                "GrossWt":None
            }]
        },
    }

    raw = get_client().post(ENTITY["login"], payload, csrf=False)
    return normalize_login_response(raw, fallback_email=email)





