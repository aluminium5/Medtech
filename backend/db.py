"""
Optional Supabase / Postgres connection.

If DATABASE_URL (or SUPABASE_DB_URL) is unset, the API keeps using
JSON masters + in-memory sessions — fully functional offline.
"""

from __future__ import annotations

import json
import logging
import os
from contextlib import contextmanager
from typing import Any, Generator, Optional

logger = logging.getLogger("db")

def _database_url() -> str:
    return (os.getenv("DATABASE_URL") or os.getenv("SUPABASE_DB_URL") or "").strip()


def _supabase_url() -> str:
    return os.getenv("SUPABASE_URL", "").strip()


def _supabase_key() -> str:
    return (
        os.getenv("SUPABASE_SERVICE_ROLE_KEY")
        or os.getenv("SUPABASE_ANON_KEY")
        or ""
    ).strip()


def supabase_configured() -> bool:
    return bool(_database_url()) or bool(_supabase_url() and _supabase_key())


def status() -> dict[str, Any]:
    url = _database_url()
    sb = _supabase_url()
    mode = "json_memory"
    if url:
        mode = "postgres"
    elif sb and _supabase_key():
        mode = "supabase_rest"
    return {
        "configured": supabase_configured(),
        "mode": mode,
        "has_database_url": bool(url),
        "has_supabase_url": bool(sb),
        "hint": (
            "Set DATABASE_URL from Supabase → Project Settings → Database → URI"
            if not supabase_configured()
            else "Supabase/Postgres ready"
        ),
    }


@contextmanager
def pg_conn() -> Generator[Any, None, None]:
    url = _database_url()
    if not url:
        raise RuntimeError("DATABASE_URL not set")
    try:
        import psycopg
    except ImportError as exc:
        raise RuntimeError("Install psycopg: pip install 'psycopg[binary]'") from exc

    conn = psycopg.connect(url)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def ping() -> dict[str, Any]:
    if not _database_url():
        return {"ok": False, "detail": "DATABASE_URL not set — using local JSON"}
    try:
        with pg_conn() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
                cur.fetchone()
        return {"ok": True, "detail": "Postgres reachable"}
    except Exception as exc:
        return {"ok": False, "detail": str(exc)}


def upsert_hbp_packages(rows: list[dict[str, Any]]) -> int:
    if not _database_url() or not rows:
        return 0
    sql = """
    INSERT INTO hbp_packages (
      package_code, package_name, specialty, procedure_type,
      tier1_rate_inr, tier2_rate_inr, tier3_rate_inr,
      state_scheme_code, includes_implants, is_unspecified_pkg, source_url, scraped_at
    ) VALUES (
      %(package_code)s, %(package_name)s, %(specialty)s, %(procedure_type)s,
      %(tier1_rate_inr)s, %(tier2_rate_inr)s, %(tier3_rate_inr)s,
      %(state_scheme_code)s, %(includes_implants)s, %(is_unspecified_pkg)s, %(source_url)s, now()
    )
    ON CONFLICT (package_code, state_scheme_code) DO UPDATE SET
      package_name = EXCLUDED.package_name,
      specialty = EXCLUDED.specialty,
      tier1_rate_inr = EXCLUDED.tier1_rate_inr,
      tier2_rate_inr = EXCLUDED.tier2_rate_inr,
      tier3_rate_inr = EXCLUDED.tier3_rate_inr,
      scraped_at = now()
    """
    with pg_conn() as conn:
        with conn.cursor() as cur:
            for row in rows:
                cur.execute(sql, {
                    "package_code": row.get("package_code"),
                    "package_name": row.get("package_name"),
                    "specialty": row.get("specialty", "General Medicine"),
                    "procedure_type": row.get("procedure_type", "medical"),
                    "tier1_rate_inr": row.get("tier1_rate_inr", 0),
                    "tier2_rate_inr": row.get("tier2_rate_inr", 0),
                    "tier3_rate_inr": row.get("tier3_rate_inr", 0),
                    "state_scheme_code": row.get("state_scheme_code", "PMJAY"),
                    "includes_implants": row.get("includes_implants", False),
                    "is_unspecified_pkg": row.get("is_unspecified_pkg", False),
                    "source_url": row.get("source_url"),
                })
    return len(rows)


def upsert_hospitals(rows: list[dict[str, Any]]) -> int:
    if not _database_url() or not rows:
        return 0
    sql = """
    INSERT INTO empanelled_hospitals (
      hospital_id, hospital_name, state_code, district, hospital_type,
      nabh_accredited, active_specialties, address, pincode, schemes, active, source_url, scraped_at
    ) VALUES (
      %(hospital_id)s, %(hospital_name)s, %(state_code)s, %(district)s, %(hospital_type)s::hospital_type,
      %(nabh_accredited)s, %(active_specialties)s, %(address)s, %(pincode)s, %(schemes)s,
      %(active)s, %(source_url)s, now()
    )
    ON CONFLICT (hospital_id, state_code) DO UPDATE SET
      hospital_name = EXCLUDED.hospital_name,
      district = EXCLUDED.district,
      active_specialties = EXCLUDED.active_specialties,
      schemes = EXCLUDED.schemes,
      scraped_at = now()
    """
    with pg_conn() as conn:
        with conn.cursor() as cur:
            for row in rows:
                cur.execute(sql, {
                    "hospital_id": row.get("hospital_id"),
                    "hospital_name": row.get("hospital_name"),
                    "state_code": row.get("state_code"),
                    "district": row.get("district"),
                    "hospital_type": row.get("hospital_type", "PUBLIC"),
                    "nabh_accredited": row.get("nabh_accredited", False),
                    "active_specialties": row.get("active_specialties", []),
                    "address": row.get("address"),
                    "pincode": row.get("pincode"),
                    "schemes": row.get("schemes", ["PMJAY"]),
                    "active": row.get("active", True),
                    "source_url": row.get("source_url"),
                })
    return len(rows)


def save_eligibility_session(session_token_hash: str, profile: dict[str, Any]) -> Optional[str]:
    """Persist session when Postgres is available. Returns UUID string or None."""
    if not _database_url():
        return None
    sql = """
    INSERT INTO eligibility_sessions (
      session_token_hash, age_years, state_code, district_code, gender,
      ration_category, has_pmjay, has_abha, exclusion_type, welfare_flags,
      secc_eligible, private_policies, verification_method
    ) VALUES (
      %s, %s, %s, %s, %s,
      %s::ration_card_category, %s, %s, %s::central_exclusion_type, %s,
      %s, %s::jsonb, %s::verification_method
    )
    RETURNING id::text
    """
    ration = str(profile.get("ration_category", "UNKNOWN")).upper()
    if ration not in {"AAY", "PHH", "YELLOW", "ORANGE", "WHITE", "NONE", "UNKNOWN"}:
        ration = "UNKNOWN"
    exclusion = str(profile.get("exclusion_type", "NONE")).upper()
    if exclusion not in {"CGHS", "ECHS", "CAPF", "NONE"}:
        exclusion = "NONE"
    method = str(profile.get("verification_method", "MANUAL")).upper()
    if method not in {"DIGILOCKER", "OCR_FALLBACK", "MANUAL"}:
        method = "MANUAL"

    with pg_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                sql,
                (
                    session_token_hash,
                    int(profile.get("age_years", 60)),
                    str(profile.get("state_code", "MH"))[:2].upper(),
                    str(profile.get("district_code") or profile.get("district") or "")[:6] or None,
                    str(profile.get("gender") or "O")[0].upper(),
                    ration,
                    bool(profile.get("has_pmjay", False)),
                    bool(profile.get("has_abha", False)),
                    exclusion,
                    list(profile.get("welfare_flags") or []),
                    bool(profile.get("secc_eligible", False)),
                    json.dumps(profile.get("private_policies") or []),
                    method,
                ),
            )
            row = cur.fetchone()
            return row[0] if row else None


def count_table(table: str) -> Optional[int]:
    if not _database_url():
        return None
    try:
        with pg_conn() as conn:
            with conn.cursor() as cur:
                cur.execute(f"SELECT COUNT(*) FROM {table}")  # noqa: S608 — fixed table names only
                row = cur.fetchone()
                return int(row[0]) if row else 0
    except Exception as exc:
        logger.warning("count %s failed: %s", table, exc)
        return None
