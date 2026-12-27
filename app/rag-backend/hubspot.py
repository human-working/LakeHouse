"""
Read companies, contacts and deals from your HubSpot account with a private app token.

No login handshake (unlike Xero): every request just carries the token.
  /api/hubspot/status      checks the token works
  /api/hubspot/companies   etc. return the records
  /api/hubspot/snapshot    saves everything to data/hubspot_live/<date>/ (your bronze layer)

Needs the environment variable HUBSPOT_TOKEN (from Settings > Integrations > Private Apps).
"""

import json
import os
from datetime import date
from pathlib import Path

import httpx
from fastapi import APIRouter, HTTPException

router = APIRouter()

API_BASE = "https://api.hubapi.com/crm/v3/objects"
SNAPSHOT_DIR = Path(__file__).resolve().parent.parent / "data" / "hubspot_live"

# Which fields to ask for (HubSpot only returns a few by default).
PROPERTIES = {
    "companies": ["name", "domain", "city", "industry", "createdate"],
    "contacts": ["firstname", "lastname", "email", "company", "createdate"],
    "deals": ["dealname", "amount", "pipeline", "dealstage", "closedate", "createdate"],
}
# Deals also bring back which company and contact they belong to.
ASSOCIATIONS = {"deals": ["companies", "contacts"], "contacts": ["companies"]}


def _headers() -> dict:
    token = os.environ.get("HUBSPOT_TOKEN", "")
    if not token:
        raise HTTPException(500, "Set HUBSPOT_TOKEN in the terminal that runs the server")
    return {"Authorization": f"Bearer {token}"}


def hubspot_get_all(obj: str) -> list:
    """HubSpot pages with a cursor: keep following paging.next.after until there is none."""
    rows, after = [], None
    while True:
        params = {"limit": 100, "properties": ",".join(PROPERTIES[obj])}
        if obj in ASSOCIATIONS:
            params["associations"] = ",".join(ASSOCIATIONS[obj])
        if after:
            params["after"] = after
        resp = httpx.get(f"{API_BASE}/{obj}", params=params, headers=_headers(), timeout=30)
        if resp.status_code != 200:
            raise HTTPException(resp.status_code, f"HubSpot API error on {obj}: {resp.text[:500]}")
        data = resp.json()
        rows.extend(data.get("results", []))
        after = data.get("paging", {}).get("next", {}).get("after")
        if not after:
            return rows


@router.get("/api/hubspot/status")
def status():
    resp = httpx.get(f"{API_BASE}/companies", params={"limit": 1}, headers=_headers(), timeout=30)
    if resp.status_code == 401:
        return {"connected": False, "reason": "Token rejected. Copy it again from your private app"}
    if resp.status_code == 403:
        return {"connected": False, "reason": "Token is missing a scope (crm.objects.*.read)"}
    return {"connected": resp.status_code == 200}


@router.get("/api/hubspot/companies")
def companies():
    return {"companies": hubspot_get_all("companies")}


@router.get("/api/hubspot/contacts")
def contacts():
    return {"contacts": hubspot_get_all("contacts")}


@router.get("/api/hubspot/deals")
def deals():
    return {"deals": hubspot_get_all("deals")}


@router.post("/api/hubspot/snapshot")

@router.get("/api/hubspot/snapshot")
def snapshot():
    """Save today's copy of the CRM: this folder is your bronze layer."""
    out = SNAPSHOT_DIR / date.today().isoformat()
    out.mkdir(parents=True, exist_ok=True)
    counts = {}
    for obj in ["companies", "contacts", "deals"]:
        rows = hubspot_get_all(obj)
        (out / f"{obj}.json").write_text(json.dumps({obj: rows}, indent=2), encoding="utf-8")
        counts[obj] = len(rows)
    return {"saved_to": str(out), "counts": counts}
