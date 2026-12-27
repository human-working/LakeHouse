"""
API Connection to your Xero organisation (e.g. the Demo Company) with OAuth2.

Flow:
  1. Browser -> /auth/xero/login       redirects you to Xero's login page
  2. You log in, pick "Demo Company", click Allow access
  3. Xero -> /auth/xero/callback       we swap the code for tokens and remember the org
  4. /api/xero/invoices etc.           call the Xero API with those tokens
  5. /api/xero/snapshot                save everything to data/xero_live/<date>/ (your bronze layer)


"""

import json
import os
import secrets
import time
from datetime import date
from pathlib import Path
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, HTTPException
from fastapi.responses import RedirectResponse

router = APIRouter()

CLIENT_ID = os.environ.get("XERO_CLIENT_ID", "")
CLIENT_SECRET = os.environ.get("XERO_CLIENT_SECRET", "")
REDIRECT_URI = os.environ.get("XERO_REDIRECT_URI", "http://localhost:8000/auth/xero/callback")
SCOPES = os.environ.get(
    "XERO_SCOPES",
    "openid profile email offline_access accounting.transactions.read accounting.contacts.read",
)

AUTH_URL = "https://login.xero.com/identity/connect/authorize"
TOKEN_URL = "https://identity.xero.com/connect/token"
CONNECTIONS_URL = "https://api.xero.com/connections"
API_BASE = "https://api.xero.com/api.xro/2.0"

SNAPSHOT_DIR = Path(__file__).resolve().parent.parent / "data" / "xero_live"

# Dev only: kept in memory, so a server restart means logging in again.
store = {"state": None, "tokens": None, "tenant_id": None, "tenant_name": None}


def _require_credentials():
    if not CLIENT_ID or not CLIENT_SECRET:
        raise HTTPException(
            500, "Set XERO_CLIENT_ID and XERO_CLIENT_SECRET in the terminal that runs the server"
        )


def _save_tokens(tokens: dict):
    tokens["expires_at"] = time.time() + tokens["expires_in"]
    store["tokens"] = tokens


@router.get("/auth/xero/login")
def login():
    _require_credentials()
    store["state"] = secrets.token_urlsafe(16) 
    params = {
        "response_type": "code",
        "client_id": CLIENT_ID,
        "redirect_uri": REDIRECT_URI,
        "scope": SCOPES,
        "state": store["state"],
    }
    return RedirectResponse(f"{AUTH_URL}?{urlencode(params)}")


@router.get("/auth/xero/callback")
def callback(code: str | None = None, state: str | None = None, error: str | None = None):
    if error:
        raise HTTPException(400, f"Xero returned an error: {error}")
    if not code or state != store["state"]:
        raise HTTPException(400, "Missing code or state mismatch. Start again at /auth/xero/login")

    resp = httpx.post(
        TOKEN_URL,
        auth=(CLIENT_ID, CLIENT_SECRET),
        data={"grant_type": "authorization_code", "code": code, "redirect_uri": REDIRECT_URI},
    )
    if resp.status_code != 200:
        raise HTTPException(400, f"Token exchange failed: {resp.text}")
    _save_tokens(resp.json())

    conns = httpx.get(
        CONNECTIONS_URL, headers={"Authorization": f"Bearer {store['tokens']['access_token']}"}
    ).json()
    if not conns:
        raise HTTPException(400, "No organisations connected. Pick the Demo Company when asked")

    org = next((c for c in conns if "demo" in c["tenantName"].lower()), conns[0])
    store["tenant_id"], store["tenant_name"] = org["tenantId"], org["tenantName"]
    return {
        "connected_to": org["tenantName"],
        "all_connected_orgs": [c["tenantName"] for c in conns],
        "next": "Open /api/xero/invoices or /api/xero/snapshot",
    }


@router.get("/auth/xero/status")
def status():
    return {"connected": store["tokens"] is not None, "organisation": store["tenant_name"]}


def _access_token() -> str:
    tokens = store["tokens"]
    if not tokens:
        raise HTTPException(401, "Not connected. Visit /auth/xero/login first")
    if time.time() > tokens["expires_at"] - 60:  # access tokens last 30 minutes
        resp = httpx.post(
            TOKEN_URL,
            auth=(CLIENT_ID, CLIENT_SECRET),
            data={"grant_type": "refresh_token", "refresh_token": tokens["refresh_token"]},
        )
        if resp.status_code != 200:
            store["tokens"] = None
            raise HTTPException(401, "Session expired. Visit /auth/xero/login again")
        _save_tokens(resp.json())
    return store["tokens"]["access_token"]


def xero_get(endpoint: str, params: dict | None = None) -> dict:
    resp = httpx.get(
        f"{API_BASE}/{endpoint}",
        params=params,
        headers={
            "Authorization": f"Bearer {_access_token()}",
            "xero-tenant-id": store["tenant_id"],
            "Accept": "application/json",
        },
        timeout=30,
    )
    if resp.status_code != 200:
        raise HTTPException(resp.status_code, f"Xero API error on {endpoint}: {resp.text[:500]}")
    return resp.json()


def xero_get_all(endpoint: str, key: str) -> list:
    """Xero returns 100 records per page; keep asking until a page comes back short."""
    rows, page = [], 1
    while True:
        batch = xero_get(endpoint, {"page": page}).get(key, [])
        rows.extend(batch)
        if len(batch) < 100:
            return rows
        page += 1


@router.get("/api/xero/organisation")
def organisation():
    return xero_get("Organisation")


@router.get("/api/xero/invoices")
def invoices():
    return {"Invoices": xero_get_all("Invoices", "Invoices")}


@router.get("/api/xero/contacts")
def contacts():
    return {"Contacts": xero_get_all("Contacts", "Contacts")}


@router.get("/api/xero/payments")
def payments():
    return {"Payments": xero_get_all("Payments", "Payments")}


@router.post("/api/xero/snapshot")

@router.get("/api/xero/snapshot")
def snapshot():
    """Save today's copy of the data: this folder is your bronze layer."""
    out = SNAPSHOT_DIR / date.today().isoformat()
    out.mkdir(parents=True, exist_ok=True)
    counts = {}
    for endpoint in ["Contacts", "Invoices", "Payments"]:
        rows = xero_get_all(endpoint, endpoint)
        (out / f"{endpoint.lower()}.json").write_text(
            json.dumps({endpoint: rows}, indent=2), encoding="utf-8"
        )
        counts[endpoint] = len(rows)
    return {"saved_to": str(out), "counts": counts, "organisation": store["tenant_name"]}