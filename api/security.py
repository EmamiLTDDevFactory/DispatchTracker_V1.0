"""Session tokens for the mobile API boundary.

The Streamlit app has no per-request auth beyond its server-side
st.session_state — the browser session IS the session. A stateless REST
API has no equivalent, so this issues a short-lived signed token after
OTP validation (sap.validate_otp) and requires it on every subsequent
call. It carries exactly the fields Streamlit already stores in
session_state (email, role, depot_number, depots) — no new business
logic, just a way to carry that same state across HTTP requests.
"""
import os
import time
from typing import Optional

import jwt
from fastapi import Header, HTTPException

SECRET_KEY = os.environ.get("API_SECRET_KEY", "")
TOKEN_TTL_SECONDS = int(os.environ.get("API_TOKEN_TTL_SECONDS", 60 * 60 * 12))
ALGORITHM = "HS256"


class Session:
    def __init__(self, email: str, role: str, depot_number: str, depots: list):
        self.email = email
        self.role = role
        self.depot_number = depot_number
        self.depots = depots

    @property
    def read_only(self) -> bool:
        return self.role == "hq"


def issue_token(email: str, role: str, depot_number: str, depots: list) -> str:
    if not SECRET_KEY:
        raise RuntimeError("API_SECRET_KEY is not configured.")
    payload = {
        "email": email,
        "role": role,
        "depot_number": depot_number,
        "depots": depots,
        "iat": int(time.time()),
        "exp": int(time.time()) + TOKEN_TTL_SECONDS,
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def _decode(token: str) -> dict:
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired session token.")


def get_session(authorization: Optional[str] = Header(default=None)) -> Session:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Missing bearer token.")
    token = authorization.split(" ", 1)[1].strip()
    payload = _decode(token)
    return Session(
        email=payload.get("email", ""),
        role=payload.get("role", "depot"),
        depot_number=payload.get("depot_number", ""),
        depots=payload.get("depots", []),
    )


def require_depot_role(session: Session) -> None:
    """Mirrors the Streamlit UI's `read_only` gate: HQ role cannot act, only view."""
    if session.read_only:
        raise HTTPException(status_code=403, detail="HQ role is read-only; depot actions are not permitted.")
