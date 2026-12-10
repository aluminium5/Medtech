"""
Vruddha Saathi API — FastAPI entrypoint.
Primary auth: guided eligibility walkthrough (DigiLocker optional / disabled by default).
"""

from __future__ import annotations

import hashlib
import os
import secrets
from pathlib import Path
from typing import Any, Optional

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

load_dotenv(Path(__file__).resolve().parent / ".env")

from auth_digilocker import (
    OCRExtractRequest,
    extract_document_in_memory,
    merge_ocr_into_profile,
    profile_to_dict,
)
from db import ping as db_ping
from db import save_eligibility_session, status as db_status
from db import upsert_hbp_packages, upsert_hospitals
from metrics_service import dashboard_metrics
from optimizer_engine import (
    evaluate_govt_eligibility,
    load_cis,
    load_hospitals,
    load_packages,
    optimize_from_dict,
    EligibilityInput,
)
from scraper_pipeline import run_all_scrapers, seed_all_state_hospitals
from india_states import ALL_STATE_CODES, INDIA_STATES

app = FastAPI(
    title="Vruddha Saathi API",
    description="Scheme & insurance pathway engine — walkthrough auth, scrapers, optimizer",
    version="0.3.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:4173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_SESSIONS: dict[str, dict[str, Any]] = {}
# session_id → list of private policies
_POLICIES: dict[str, list[dict[str, Any]]] = {}


class OptimizeRequest(BaseModel):
    age_years: int = Field(..., ge=60, le=120)
    state_code: str = Field("MH", min_length=2, max_length=2)
    district: str = ""
    ration_category: str = "UNKNOWN"
    exclusion_type: str = "NONE"
    welfare_flags: list[str] = Field(default_factory=list)
    secc_eligible: bool = False
    has_pmjay: bool = False
    vay_vandana_already_opted: bool = False
    ailment_query: str = Field(..., min_length=2)
    estimated_bill_inr: Optional[int] = Field(None, ge=0)
    room_rent_per_day: int = 5000
    los_days: int = 5
    hospital_tier: int = 1
    hospital_empanelled: bool = True
    private_policies: list[dict[str, Any]] = Field(default_factory=list)
    session_id: Optional[str] = None


class WalkthroughRequest(BaseModel):
    """Guided login — closest to live eligibility without DigiLocker."""
    age_years: int = Field(..., ge=60, le=120)
    state_code: str = Field(..., min_length=2, max_length=2)
    district: str = ""
    gender: str = "O"
    ration_category: str = "UNKNOWN"
    exclusion_type: str = "NONE"
    has_pmjay: bool = False
    has_abha: bool = False
    secc_eligible: bool = False
    welfare_flags: list[str] = Field(default_factory=list)
    private_policies: list[dict[str, Any]] = Field(default_factory=list)
    document_extractions: list[dict[str, Any]] = Field(default_factory=list)


class SessionFromOCR(BaseModel):
    extractions: list[dict[str, Any]] = Field(default_factory=list)
    age_years: Optional[int] = None
    state_code: Optional[str] = None
    ration_category: Optional[str] = None
    exclusion_type: Optional[str] = None


class PolicyIn(BaseModel):
    insurer_name: str
    product_name: str
    sum_insured_inr: int = Field(..., ge=0)
    senior_copay_pct: float = 0
    room_rent_cap_inr: Optional[int] = None
    room_rent_pct_si: Optional[float] = None
    ped_waiting_months: int = 0
    ped_months_elapsed: int = 999
    is_super_topup: bool = False
    deductible_inr: int = 0
    is_corporate_retiree: bool = False
    zero_copay: bool = False


def _new_session(profile: dict[str, Any]) -> str:
    session_id = secrets.token_urlsafe(16)
    profile = dict(profile)
    profile.setdefault("private_policies", [])
    _SESSIONS[session_id] = profile
    _POLICIES[session_id] = list(profile.get("private_policies") or [])
    token_hash = hashlib.sha256(session_id.encode()).hexdigest()
    try:
        db_id = save_eligibility_session(token_hash, profile)
        if db_id:
            profile["db_session_id"] = db_id
            _SESSIONS[session_id] = profile
    except Exception:
        pass
    return session_id


def _eligibility_snapshot(profile: dict[str, Any]) -> dict[str, Any]:
    user = EligibilityInput(
        age_years=int(profile.get("age_years", 60)),
        state_code=str(profile.get("state_code", "MH")),
        district=str(profile.get("district") or profile.get("district_code") or ""),
        ration_category=str(profile.get("ration_category", "UNKNOWN")),
        exclusion_type=str(profile.get("exclusion_type", "NONE")),
        welfare_flags=list(profile.get("welfare_flags") or []),
        secc_eligible=bool(profile.get("secc_eligible", False)),
        has_pmjay=bool(profile.get("has_pmjay", False)),
    )
    return evaluate_govt_eligibility(user)


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {"status": "ok", "service": "vruddha-saathi", "db": db_status()}


@app.get("/api/db/status")
def database_status() -> dict[str, Any]:
    st = db_status()
    st["ping"] = db_ping()
    return st


@app.get("/api/metrics/dashboard")
def metrics_dashboard() -> dict[str, Any]:
    return dashboard_metrics()


@app.get("/api/states")
def list_states() -> dict[str, Any]:
    return {
        "count": len(ALL_STATE_CODES),
        "items": [
            {"code": code, "name": INDIA_STATES[code][0], "scheme": INDIA_STATES[code][2]}
            for code in ALL_STATE_CODES
        ],
    }


@app.post("/api/scrapers/run")
async def scrapers_run(state_code: str = "MH") -> dict[str, Any]:
    summary = await run_all_scrapers(state_code.upper())
    # Best-effort upsert into Supabase when configured
    try:
        pkgs = load_packages()
        hospitals = load_hospitals(state_code.upper())
        summary["supabase_upsert"] = {
            "hbp": upsert_hbp_packages(pkgs),
            "hospitals": upsert_hospitals(hospitals),
        }
    except Exception as exc:
        summary["supabase_upsert"] = {"error": str(exc)}
    return summary


@app.post("/api/scrapers/seed-all-states")
async def scrapers_seed_all_states() -> dict[str, Any]:
    """Seed empanelled hospital directories for all States & UTs."""
    summary = await seed_all_state_hospitals()
    # Also refresh HBP + CIS once
    base = await run_all_scrapers("MH")
    summary["hbp_cis"] = base.get("results")
    try:
        all_hospitals: list[dict[str, Any]] = []
        for code in ALL_STATE_CODES:
            all_hospitals.extend(load_hospitals(code))
        summary["supabase_upsert"] = {
            "hbp": upsert_hbp_packages(load_packages()),
            "hospitals": upsert_hospitals(all_hospitals),
        }
    except Exception as exc:
        summary["supabase_upsert"] = {"error": str(exc)}
    return summary


@app.get("/api/packages")
def list_packages(q: Optional[str] = None) -> dict[str, Any]:
    rows = load_packages()
    if q:
        ql = q.lower()
        rows = [
            r
            for r in rows
            if ql in str(r.get("package_name", "")).lower()
            or ql in str(r.get("specialty", "")).lower()
        ]
    return {"count": len(rows), "items": rows}


@app.get("/api/hospitals")
def list_hospitals(
    state_code: str = "ALL",
    district: Optional[str] = None,
    specialty: Optional[str] = None,
    q: Optional[str] = None,
    hospital_type: Optional[str] = None,
    nabh_only: bool = False,
    limit: int = 500,
    offset: int = 0,
) -> dict[str, Any]:
    rows = load_hospitals(state_code.upper())
    if district:
        rows = [h for h in rows if h.get("district", "").lower() == district.lower()]
    if specialty:
        sl = specialty.lower()
        rows = [
            h
            for h in rows
            if any(sl in s.lower() for s in h.get("active_specialties", []))
        ]
    if hospital_type:
        ht = hospital_type.upper()
        rows = [h for h in rows if str(h.get("hospital_type", "")).upper() == ht]
    if nabh_only:
        rows = [h for h in rows if h.get("nabh_accredited")]
    if q:
        ql = q.lower()
        rows = [
            h
            for h in rows
            if ql in str(h.get("hospital_name", "")).lower()
            or ql in str(h.get("district", "")).lower()
            or ql in str(h.get("state_code", "")).lower()
        ]
    total = len(rows)
    page = rows[offset : offset + max(1, min(limit, 2000))]
    return {
        "count": total,
        "offset": offset,
        "limit": limit,
        "items": page,
        "coverage": "platform_directory",
        "note": "Curated pan-India empanelled directory for routing — confirm live status on hospitals.pmjay.gov.in",
    }


@app.get("/api/policies/cis")
def list_cis() -> dict[str, Any]:
    rows = load_cis()
    return {"count": len(rows), "items": rows}


# ---------------------------------------------------------------------------
# Guided walkthrough (primary auth — no DigiLocker)
# ---------------------------------------------------------------------------

@app.post("/api/auth/walkthrough")
def auth_walkthrough(body: WalkthroughRequest) -> dict[str, Any]:
    from auth_digilocker import OCRExtractResult

    profile: dict[str, Any] = {
        "age_years": body.age_years,
        "state_code": body.state_code.upper(),
        "district": body.district,
        "district_code": (body.district or "UNK")[:6],
        "gender": (body.gender or "O")[0].upper(),
        "ration_category": body.ration_category.upper(),
        "exclusion_type": body.exclusion_type.upper(),
        "has_pmjay": body.has_pmjay,
        "has_abha": body.has_abha,
        "secc_eligible": body.secc_eligible,
        "welfare_flags": body.welfare_flags,
        "private_policies": body.private_policies,
        "verification_method": "MANUAL",
        "masked_aadhaar": "XXXX-XXXX-XXXX",
        "documents_pulled": [],
    }

    if body.document_extractions:
        results = [
            OCRExtractResult(
                document_type=e.get("document_type", "UNKNOWN"),
                extracted=e.get("extracted", e),
                warnings=e.get("warnings", []),
            )
            for e in body.document_extractions
        ]
        merged = merge_ocr_into_profile(None, results)
        base = profile_to_dict(merged)
        # Walkthrough answers win over OCR guesses when provided
        for k, v in profile.items():
            if v not in (None, "", [], "UNKNOWN", "NONE", "XXXX-XXXX-XXXX") or k not in base:
                base[k] = v
        base["verification_method"] = "OCR_FALLBACK" if body.document_extractions else "MANUAL"
        base["private_policies"] = body.private_policies
        profile = base

    session_id = _new_session(profile)
    eligibility = _eligibility_snapshot(profile)
    return {
        "session_id": session_id,
        "profile": _SESSIONS[session_id],
        "eligibility": eligibility,
        "next_steps": [
            "Review scheme eligibility on your dashboard",
            "Add private insurance policies to unlock Pathway A stacking",
            "Run Assess for an ailment to see Pathway A vs B",
        ],
    }


@app.get("/api/auth/ocr/status")
def ocr_status() -> dict[str, Any]:
    try:
        from ocr_paddle import paddle_status

        return paddle_status()
    except Exception as exc:
        return {"engine": "paddleocr", "available": False, "detail": str(exc)}


@app.post("/api/auth/ocr")
def ocr_extract(body: OCRExtractRequest) -> dict[str, Any]:
    result = extract_document_in_memory(body)
    return result.model_dump()


@app.post("/api/auth/session/from-ocr")
def session_from_ocr(body: SessionFromOCR) -> dict[str, Any]:
    from auth_digilocker import OCRExtractResult

    results = [
        OCRExtractResult(
            document_type=e.get("document_type", "UNKNOWN"),
            extracted=e.get("extracted", e),
            warnings=e.get("warnings", []),
        )
        for e in body.extractions
    ]
    profile = profile_to_dict(merge_ocr_into_profile(None, results))
    if body.age_years:
        profile["age_years"] = body.age_years
    if body.state_code:
        profile["state_code"] = body.state_code.upper()
    if body.ration_category:
        profile["ration_category"] = body.ration_category.upper()
    if body.exclusion_type:
        profile["exclusion_type"] = body.exclusion_type.upper()
    session_id = _new_session(profile)
    return {
        "session_id": session_id,
        "profile": _SESSIONS[session_id],
        "eligibility": _eligibility_snapshot(profile),
    }


@app.get("/api/auth/session/{session_id}")
def get_session(session_id: str) -> dict[str, Any]:
    if session_id not in _SESSIONS:
        raise HTTPException(status_code=404, detail="Session not found or expired")
    profile = _SESSIONS[session_id]
    return {
        "session_id": session_id,
        "profile": profile,
        "eligibility": _eligibility_snapshot(profile),
        "private_policies": _POLICIES.get(session_id, []),
    }


# ---------------------------------------------------------------------------
# Private insurance workspace
# ---------------------------------------------------------------------------

@app.get("/api/session/{session_id}/policies")
def get_policies(session_id: str) -> dict[str, Any]:
    if session_id not in _SESSIONS:
        raise HTTPException(status_code=404, detail="Session not found")
    items = _POLICIES.get(session_id, [])
    return {"count": len(items), "items": items}


@app.put("/api/session/{session_id}/policies")
def replace_policies(session_id: str, body: list[PolicyIn]) -> dict[str, Any]:
    if session_id not in _SESSIONS:
        raise HTTPException(status_code=404, detail="Session not found")
    items = [p.model_dump() for p in body]
    _POLICIES[session_id] = items
    _SESSIONS[session_id]["private_policies"] = items
    return {"count": len(items), "items": items}


@app.post("/api/session/{session_id}/policies")
def add_policy(session_id: str, body: PolicyIn) -> dict[str, Any]:
    if session_id not in _SESSIONS:
        raise HTTPException(status_code=404, detail="Session not found")
    items = _POLICIES.setdefault(session_id, [])
    items.append(body.model_dump())
    _SESSIONS[session_id]["private_policies"] = items
    return {"count": len(items), "items": items}


@app.delete("/api/session/{session_id}/policies/{index}")
def delete_policy(session_id: str, index: int) -> dict[str, Any]:
    if session_id not in _SESSIONS:
        raise HTTPException(status_code=404, detail="Session not found")
    items = _POLICIES.get(session_id, [])
    if index < 0 or index >= len(items):
        raise HTTPException(status_code=404, detail="Policy index not found")
    items.pop(index)
    _SESSIONS[session_id]["private_policies"] = items
    return {"count": len(items), "items": items}


@app.post("/api/optimize")
def optimize(body: OptimizeRequest) -> dict[str, Any]:
    payload = body.model_dump()
    if body.session_id and body.session_id in _SESSIONS:
        sess = _SESSIONS[body.session_id]
        payload["age_years"] = sess.get("age_years", payload["age_years"])
        payload["state_code"] = sess.get("state_code", payload["state_code"])
        if payload.get("ration_category") in (None, "", "UNKNOWN") and sess.get("ration_category"):
            payload["ration_category"] = sess["ration_category"]
        if payload.get("exclusion_type") in (None, "", "NONE") and sess.get("exclusion_type"):
            payload["exclusion_type"] = sess["exclusion_type"]
        for key in ("has_pmjay", "secc_eligible", "welfare_flags"):
            if key in sess:
                payload[key] = sess[key]
        # Prefer session-stored policies when request list empty
        if not payload.get("private_policies"):
            payload["private_policies"] = _POLICIES.get(body.session_id) or sess.get("private_policies") or []

    return optimize_from_dict(payload)


@app.on_event("startup")
async def startup_seed() -> None:
    os.environ.setdefault("SCRAPER_ALLOW_SEED", "1")
    pkgs = load_packages()
    if not pkgs:
        await run_all_scrapers("MH")
    # Ensure all-state hospital files exist for directory + metrics
    from pathlib import Path

    data = Path(__file__).resolve().parent / "data"
    missing = [c for c in ALL_STATE_CODES if not (data / f"hospitals_{c}.json").exists()]
    if missing:
        await seed_all_state_hospitals()
