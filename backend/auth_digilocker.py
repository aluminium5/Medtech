"""
Vruddha Saathi — DigiLocker (MeriPehchaan / API Setu) OAuth2 + OCR fallback.

Zero raw PII persistence:
  - Aadhaar / PAN are hashed (SHA-256) or masked before any return value
  - Uploaded document bytes are held in memory, parsed, then discarded
"""

from __future__ import annotations

import base64
import hashlib
import logging
import os
import re
import secrets
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timezone
from typing import Any, Optional
from urllib.parse import urlencode

import httpx
from pydantic import BaseModel, Field

logger = logging.getLogger("auth_digilocker")

# ---------------------------------------------------------------------------
# Config (set via env — never hard-code secrets in commits)
# ---------------------------------------------------------------------------

DIGILOCKER_AUTH_URL = os.getenv(
    "DIGILOCKER_AUTH_URL",
    "https://api.digitallocker.gov.in/public/oauth2/1/authorize",
)
DIGILOCKER_TOKEN_URL = os.getenv(
    "DIGILOCKER_TOKEN_URL",
    "https://api.digitallocker.gov.in/public/oauth2/1/token",
)
DIGILOCKER_API_BASE = os.getenv(
    "DIGILOCKER_API_BASE",
    "https://api.digitallocker.gov.in/public/oauth2/1",
)
CLIENT_ID = os.getenv("DIGILOCKER_CLIENT_ID", "")
CLIENT_SECRET = os.getenv("DIGILOCKER_CLIENT_SECRET", "")
REDIRECT_URI = os.getenv(
    "DIGILOCKER_REDIRECT_URI",
    "http://localhost:5173/auth/digilocker/callback",
)


# ---------------------------------------------------------------------------
# PII helpers
# ---------------------------------------------------------------------------

def sha256_hex(value: str) -> str:
    return hashlib.sha256(value.strip().encode("utf-8")).hexdigest()


def mask_aadhaar(aadhaar: str) -> str:
    digits = re.sub(r"\D", "", aadhaar)
    if len(digits) < 4:
        return "XXXX-XXXX-XXXX"
    return f"XXXX-XXXX-{digits[-4:]}"


def mask_pan(pan: str) -> str:
    pan = pan.strip().upper()
    if len(pan) < 4:
        return "XXXXX****"
    return f"{pan[:2]}XXX****{pan[-1]}"


def compute_age(dob: date, today: Optional[date] = None) -> int:
    today = today or date.today()
    years = today.year - dob.year
    if (today.month, today.day) < (dob.month, dob.day):
        years -= 1
    return years


# ---------------------------------------------------------------------------
# PKCE + OAuth2
# ---------------------------------------------------------------------------

@dataclass
class OAuthState:
    state: str
    code_verifier: str
    created_at: str


_pending_states: dict[str, OAuthState] = {}


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def create_pkce_pair() -> tuple[str, str]:
    verifier = _b64url(secrets.token_bytes(32))
    challenge = _b64url(hashlib.sha256(verifier.encode("ascii")).digest())
    return verifier, challenge


def build_authorize_url() -> dict[str, str]:
    """Start DigiLocker OAuth2 redirect with PKCE (code_challenge)."""
    if not CLIENT_ID:
        # Dev mode: return a mockable authorize payload
        state = secrets.token_urlsafe(16)
        verifier, challenge = create_pkce_pair()
        _pending_states[state] = OAuthState(
            state=state,
            code_verifier=verifier,
            created_at=datetime.now(timezone.utc).isoformat(),
        )
        return {
            "mode": "dev_mock",
            "authorize_url": f"/api/auth/digilocker/mock-login?state={state}",
            "state": state,
            "code_challenge": challenge,
            "message": "DIGILOCKER_CLIENT_ID not set — using local mock flow",
        }

    state = secrets.token_urlsafe(24)
    verifier, challenge = create_pkce_pair()
    _pending_states[state] = OAuthState(
        state=state,
        code_verifier=verifier,
        created_at=datetime.now(timezone.utc).isoformat(),
    )
    params = {
        "response_type": "code",
        "client_id": CLIENT_ID,
        "redirect_uri": REDIRECT_URI,
        "state": state,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
        "dl_flow": "signin",
    }
    return {
        "mode": "live",
        "authorize_url": f"{DIGILOCKER_AUTH_URL}?{urlencode(params)}",
        "state": state,
        "code_challenge": challenge,
    }


async def exchange_code_for_token(code: str, state: str) -> dict[str, Any]:
    oauth = _pending_states.pop(state, None)
    if oauth is None:
        raise ValueError("Invalid or expired OAuth state")

    if not CLIENT_ID:
        # Dev mock token
        return {
            "access_token": f"mock_token_{secrets.token_hex(8)}",
            "token_type": "Bearer",
            "expires_in": 3600,
            "mode": "dev_mock",
        }

    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(
            DIGILOCKER_TOKEN_URL,
            data={
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": REDIRECT_URI,
                "client_id": CLIENT_ID,
                "client_secret": CLIENT_SECRET,
                "code_verifier": oauth.code_verifier,
            },
        )
        resp.raise_for_status()
        return resp.json()


# ---------------------------------------------------------------------------
# Verified demographic payload (safe to hold in session)
# ---------------------------------------------------------------------------

@dataclass
class VerifiedProfile:
    age_years: int
    dob: str  # ISO date
    gender: str
    state_code: str
    district_code: str
    masked_aadhaar: str
    aadhaar_hash: str
    ration_category: str = "UNKNOWN"
    has_pmjay: bool = False
    has_abha: bool = False
    pmjay_id_masked: Optional[str] = None
    pan_status: Optional[str] = None
    pan_masked: Optional[str] = None
    exclusion_type: str = "NONE"  # CGHS | ECHS | CAPF | NONE
    welfare_flags: list[str] = field(default_factory=list)
    verification_method: str = "DIGILOCKER"
    documents_pulled: list[str] = field(default_factory=list)


class DigiLockerDocumentBundle(BaseModel):
    """Normalized docs pulled from DigiLocker XML/JSON."""
    e_aadhaar: Optional[dict[str, Any]] = None
    pan: Optional[dict[str, Any]] = None
    ration_card: Optional[dict[str, Any]] = None
    abha_or_ayushman: Optional[dict[str, Any]] = None


async def pull_verified_documents(access_token: str) -> DigiLockerDocumentBundle:
    """Pull UIDAI e-Aadhaar, PANCR, PDS ration, ABHA/Ayushman wallet."""
    if access_token.startswith("mock_token_"):
        return DigiLockerDocumentBundle(
            e_aadhaar={
                "dob": "1952-06-15",
                "gender": "M",
                "state": "MH",
                "district": "Pune",
                "uid": "XXXXXXXX1234",
            },
            pan={"status": "ACTIVE", "name_match": True, "pan": "ABCPX1234D"},
            ration_card={"category": "ORANGE", "state": "MH"},
            abha_or_ayushman={"has_abha": True, "has_pmjay": False, "pmjay_id": None},
        )

    headers = {"Authorization": f"Bearer {access_token}"}
    bundle = DigiLockerDocumentBundle()
    async with httpx.AsyncClient(timeout=30.0, headers=headers) as client:
        # Issued documents list
        try:
            docs = await client.get(f"{DIGILOCKER_API_BASE}/files/issued")
            docs.raise_for_status()
            issued = docs.json()
        except Exception as exc:
            logger.warning("issued docs fetch failed: %s", exc)
            issued = {}

        # Pull known doctype URIs if present (implementation depends on partner URI map)
        for item in issued.get("items", issued.get("documents", [])):
            doctype = str(item.get("doctype", item.get("type", ""))).upper()
            uri = item.get("uri") or item.get("id")
            if not uri:
                continue
            try:
                file_resp = await client.get(f"{DIGILOCKER_API_BASE}/file/{uri}")
                file_resp.raise_for_status()
                payload = file_resp.json() if "json" in file_resp.headers.get("content-type", "") else {"raw": file_resp.text}
            except Exception:
                continue
            if "ADHAR" in doctype or "AADHAAR" in doctype:
                bundle.e_aadhaar = payload
            elif "PANCR" in doctype or "PAN" in doctype:
                bundle.pan = payload
            elif "RATION" in doctype or "NFSA" in doctype or "PDS" in doctype:
                bundle.ration_card = payload
            elif "ABHA" in doctype or "AYUSHMAN" in doctype or "PMJAY" in doctype:
                bundle.abha_or_ayushman = payload

    return bundle


def normalize_verified_profile(bundle: DigiLockerDocumentBundle) -> VerifiedProfile:
    """Convert DigiLocker docs → session-safe VerifiedProfile (no raw PII)."""
    ea = bundle.e_aadhaar or {}
    dob_raw = ea.get("dob") or ea.get("dateOfBirth") or "1960-01-01"
    if isinstance(dob_raw, str) and "/" in dob_raw:
        # DD/MM/YYYY
        parts = dob_raw.split("/")
        dob = date(int(parts[2]), int(parts[1]), int(parts[0]))
    else:
        dob = date.fromisoformat(str(dob_raw)[:10])

    uid = str(ea.get("uid") or ea.get("aadhaar") or ea.get("masked_aadhaar") or "000000000000")
    gender = str(ea.get("gender") or "O")[0].upper()
    state = str(ea.get("state") or ea.get("state_code") or "MH")[:2].upper()
    district = str(ea.get("district") or ea.get("district_code") or "UNK")[:6]

    ration = (bundle.ration_card or {}).get("category") or "UNKNOWN"
    ration = str(ration).upper()
    if ration in ("Y", "YELLOW CARD"):
        ration = "YELLOW"
    elif ration in ("O", "ORANGE CARD"):
        ration = "ORANGE"
    elif ration in ("W", "WHITE CARD"):
        ration = "WHITE"

    pan = bundle.pan or {}
    ay = bundle.abha_or_ayushman or {}

    docs = []
    if bundle.e_aadhaar:
        docs.append("UIDAI_E_AADHAAR")
    if bundle.pan:
        docs.append("PANCR")
    if bundle.ration_card:
        docs.append("PDS_RATION")
    if bundle.abha_or_ayushman:
        docs.append("ABHA_AYUSHMAN")

    return VerifiedProfile(
        age_years=compute_age(dob),
        dob=dob.isoformat(),
        gender=gender,
        state_code=state,
        district_code=district,
        masked_aadhaar=mask_aadhaar(uid),
        aadhaar_hash=sha256_hex(re.sub(r"\D", "", uid) or uid),
        ration_category=ration,
        has_pmjay=bool(ay.get("has_pmjay")),
        has_abha=bool(ay.get("has_abha")),
        pmjay_id_masked=(str(ay["pmjay_id"])[-4:].rjust(8, "X") if ay.get("pmjay_id") else None),
        pan_status=pan.get("status"),
        pan_masked=mask_pan(str(pan.get("pan"))) if pan.get("pan") else None,
        verification_method="DIGILOCKER",
        documents_pulled=docs,
    )


# ---------------------------------------------------------------------------
# OCR / Vision fallback — in-memory only
# ---------------------------------------------------------------------------

class OCRExtractRequest(BaseModel):
    document_type: str = Field(
        ...,
        description="RATION_CARD | AADHAAR | CGHS | ECHS | CAPF | PRIVATE_POLICY | PAN",
    )
    # Client may send base64; server never writes the file to disk
    file_base64: str
    filename: str = "upload.bin"
    mime_type: str = "application/octet-stream"


class OCRExtractResult(BaseModel):
    document_type: str
    extracted: dict[str, Any]
    purged: bool = True
    verification_method: str = "OCR_FALLBACK"
    ocr_engine: str = "none"
    warnings: list[str] = Field(default_factory=list)


# Field extractors applied to OCR / decoded text
_DOB_RE = re.compile(r"(?:DOB|Date of Birth|जन्म\s*तिथि|जन्म)[:\s]*([0-3]?\d[/\-.][01]?\d[/\-.]\d{4})", re.I)
_AADHAAR_RE = re.compile(r"\b(\d{4}\s?\d{4}\s?\d{4})\b")
_PAN_RE = re.compile(r"\b([A-Z]{5}\d{4}[A-Z])\b")
_RATION_CAT_RE = re.compile(r"\b(AAY|PHH|YELLOW|ORANGE|WHITE|ANTYODAYA|PRIORITY)\b", re.I)
_STATE_RE = re.compile(
    r"\b("
    r"Andhra Pradesh|Arunachal Pradesh|Assam|Bihar|Chhattisgarh|Goa|Gujarat|Haryana|"
    r"Himachal Pradesh|Jharkhand|Karnataka|Kerala|Madhya Pradesh|Maharashtra|Manipur|"
    r"Meghalaya|Mizoram|Nagaland|Odisha|Punjab|Rajasthan|Sikkim|Tamil Nadu|Telangana|"
    r"Tripura|Uttar Pradesh|Uttarakhand|West Bengal|Delhi|Chandigarh|Puducherry|"
    r"Jammu and Kashmir|Ladakh|AN|AP|AR|AS|BR|CH|CT|DH|DL|GA|GJ|HR|HP|JK|JH|KA|KL|"
    r"LA|LD|MP|MH|MN|ML|MZ|NL|OD|PY|PB|RJ|SK|TN|TS|TR|UP|UK|WB"
    r")\b",
    re.I,
)
_CGHS_RE = re.compile(r"\b(CGHS|ECHS|CAPF)\b", re.I)
_COPAY_RE = re.compile(r"(?:co-?pay|copayment)[^\d%]{0,30}(\d{1,2})\s*%", re.I)
_SI_RE = re.compile(r"(?:sum\s*insured|SI)[^\d₹]{0,20}(?:₹|Rs\.?\s*)?([\d,]+)", re.I)


STATE_MAP = {
    "andhra pradesh": "AP", "ap": "AP",
    "arunachal pradesh": "AR", "ar": "AR",
    "assam": "AS", "as": "AS",
    "bihar": "BR", "br": "BR",
    "chhattisgarh": "CT", "ct": "CT",
    "goa": "GA", "ga": "GA",
    "gujarat": "GJ", "gj": "GJ",
    "haryana": "HR", "hr": "HR",
    "himachal pradesh": "HP", "hp": "HP",
    "jharkhand": "JH", "jh": "JH",
    "karnataka": "KA", "ka": "KA",
    "kerala": "KL", "kl": "KL",
    "madhya pradesh": "MP", "mp": "MP",
    "maharashtra": "MH", "mh": "MH",
    "manipur": "MN", "mn": "MN",
    "meghalaya": "ML", "ml": "ML",
    "mizoram": "MZ", "mz": "MZ",
    "nagaland": "NL", "nl": "NL",
    "odisha": "OD", "od": "OD",
    "punjab": "PB", "pb": "PB",
    "rajasthan": "RJ", "rj": "RJ",
    "sikkim": "SK", "sk": "SK",
    "tamil nadu": "TN", "tn": "TN",
    "telangana": "TS", "ts": "TS",
    "tripura": "TR", "tr": "TR",
    "uttar pradesh": "UP", "up": "UP",
    "uttarakhand": "UK", "uk": "UK",
    "west bengal": "WB", "wb": "WB",
    "delhi": "DL", "dl": "DL",
    "chandigarh": "CH", "ch": "CH",
    "puducherry": "PY", "py": "PY",
    "jammu and kashmir": "JK", "jk": "JK",
    "ladakh": "LA", "la": "LA",
}


def _decode_upload(file_base64: str) -> bytes:
    raw = file_base64
    if "," in raw and raw.strip().startswith("data:"):
        raw = raw.split(",", 1)[1]
    return base64.b64decode(raw)


def _bytes_to_text(
    data: bytes,
    filename: str = "",
    mime_type: str = "",
) -> tuple[str, str, list[str]]:
    """
    Extract text from upload bytes.
    Order: PaddleOCR → optional VLM endpoint → raw decode heuristic.
    Returns (text, engine_name, warnings).
    """
    warnings: list[str] = []

    # 1) PaddleOCR (images + PDF pages)
    try:
        from ocr_paddle import run_paddle_ocr

        text, ocr_warns = run_paddle_ocr(data, filename=filename, mime_type=mime_type)
        warnings.extend(ocr_warns)
        if text.strip():
            return text, "paddleocr", warnings
        if ocr_warns and "not installed" not in " ".join(ocr_warns).lower():
            warnings.append("PaddleOCR returned empty text — trying fallbacks")
    except Exception as exc:
        warnings.append(f"PaddleOCR unavailable: {exc}")
        logger.warning("PaddleOCR path failed: %s", exc)

    # 2) Optional remote vision endpoint
    endpoint = os.getenv("VS_VLM_ENDPOINT")
    api_key = os.getenv("VS_VLM_API_KEY")
    if endpoint and api_key:
        try:
            import httpx as _httpx

            resp = _httpx.post(
                endpoint,
                headers={"Authorization": f"Bearer {api_key}"},
                json={
                    "model": os.getenv("VS_VLM_MODEL", "vision"),
                    "image_b64": base64.b64encode(data).decode("ascii"),
                    "prompt": (
                        "Extract JSON with keys: dob, gender, state, district, "
                        "aadhaar_masked, ration_category, exclusion_type, "
                        "copay_pct, sum_insured, ped_waiting_months, insurer, product_name"
                    ),
                },
                timeout=60.0,
            )
            if resp.status_code == 200 and resp.text.strip():
                return resp.text, "vlm", warnings
        except Exception as exc:
            warnings.append(f"VLM endpoint failed: {exc}")
            logger.warning("VLM endpoint failed, falling back: %s", exc)

    # 3) Raw text decode (works for text PDFs / plain embeds only)
    try:
        raw = data.decode("utf-8", errors="ignore")
    except Exception:
        raw = data.decode("latin-1", errors="ignore")
    warnings.append(
        "Used heuristic text decode (no usable PaddleOCR output). "
        "Install paddlepaddle + paddleocr for image/PDF OCR."
    )
    return raw, "heuristic", warnings


def extract_document_in_memory(req: OCRExtractRequest) -> OCRExtractResult:
    """Parse upload in RAM → JSON → purge bytes (no durable raw file store)."""
    data = _decode_upload(req.file_base64)
    text, engine, warnings = _bytes_to_text(data, req.filename, req.mime_type)
    del data

    extracted: dict[str, Any] = {"document_type": req.document_type, "ocr_engine": engine}
    dtype = req.document_type.upper()

    if dtype in ("AADHAAR", "RATION_CARD", "PAN"):
        m = _DOB_RE.search(text)
        if m:
            raw = m.group(1).replace("-", "/").replace(".", "/")
            d, mo, y = raw.split("/")
            extracted["dob"] = f"{int(y):04d}-{int(mo):02d}-{int(d):02d}"
        else:
            warnings.append("DOB not confidently detected")

        m = _AADHAAR_RE.search(text)
        if m:
            extracted["masked_aadhaar"] = mask_aadhaar(m.group(1))
            extracted["aadhaar_hash"] = sha256_hex(re.sub(r"\D", "", m.group(1)))

        m = _PAN_RE.search(text)
        if m:
            extracted["pan_masked"] = mask_pan(m.group(1))
            extracted["pan_hash"] = sha256_hex(m.group(1))

        m = _STATE_RE.search(text)
        if m:
            extracted["state_code"] = STATE_MAP.get(m.group(1).lower(), m.group(1)[:2].upper())

    if dtype == "RATION_CARD":
        m = _RATION_CAT_RE.search(text)
        if m:
            cat = m.group(1).upper()
            if cat.startswith("ANTY"):
                cat = "AAY"
            elif cat.startswith("PRIOR"):
                cat = "PHH"
            extracted["ration_category"] = cat
        else:
            warnings.append("Ration category not detected — default UNKNOWN")
            extracted["ration_category"] = "UNKNOWN"

    if dtype in ("CGHS", "ECHS", "CAPF"):
        m = _CGHS_RE.search(text) or re.search(dtype, text, re.I)
        extracted["exclusion_type"] = (m.group(1).upper() if m else dtype)
        extracted["active"] = True

    if dtype == "PRIVATE_POLICY":
        m = _COPAY_RE.search(text)
        extracted["senior_copay_pct"] = float(m.group(1)) if m else 0.0
        m = _SI_RE.search(text)
        extracted["sum_insured"] = int(re.sub(r"\D", "", m.group(1))) if m else None
        ped = re.search(r"(?:PED|pre-?existing)[^\d]{0,30}(\d{1,2})\s*(months?|years?)", text, re.I)
        if ped:
            val = int(ped.group(1))
            extracted["ped_waiting_months"] = val * 12 if "year" in ped.group(2).lower() else val
        insurer = re.search(r"(Star Health|Niva Bupa|Care|HDFC ERGO|ICICI Lombard)", text, re.I)
        if insurer:
            extracted["insurer_name"] = insurer.group(1)

    # Ensure no full Aadhaar/PAN ever leaves this function unmasked
    for key in list(extracted.keys()):
        if key in ("aadhaar", "uid", "pan") and isinstance(extracted[key], str):
            if key.startswith("pan"):
                extracted["pan_masked"] = mask_pan(extracted.pop(key))
            else:
                extracted["masked_aadhaar"] = mask_aadhaar(extracted.pop(key))

    if engine == "paddleocr":
        extracted["text_chars"] = len(text)
    elif not any(k for k in extracted if k not in {"document_type", "ocr_engine"}):
        warnings.append("No structured fields extracted from document text")

    return OCRExtractResult(
        document_type=dtype,
        extracted=extracted,
        purged=True,
        ocr_engine=engine,
        warnings=warnings,
    )


def merge_ocr_into_profile(
    base: Optional[VerifiedProfile],
    ocr_results: list[OCRExtractResult],
) -> VerifiedProfile:
    """Fold OCR extracts into a VerifiedProfile for the rules engine."""
    profile = base or VerifiedProfile(
        age_years=60,
        dob="1960-01-01",
        gender="O",
        state_code="MH",
        district_code="UNK",
        masked_aadhaar="XXXX-XXXX-XXXX",
        aadhaar_hash=sha256_hex("unknown"),
        verification_method="OCR_FALLBACK",
    )
    profile.verification_method = "OCR_FALLBACK"

    for res in ocr_results:
        ex = res.extracted
        if ex.get("dob"):
            dob = date.fromisoformat(ex["dob"])
            profile.dob = dob.isoformat()
            profile.age_years = compute_age(dob)
        if ex.get("state_code"):
            profile.state_code = ex["state_code"]
        if ex.get("masked_aadhaar"):
            profile.masked_aadhaar = ex["masked_aadhaar"]
        if ex.get("aadhaar_hash"):
            profile.aadhaar_hash = ex["aadhaar_hash"]
        if ex.get("ration_category"):
            profile.ration_category = ex["ration_category"]
        if ex.get("exclusion_type"):
            profile.exclusion_type = ex["exclusion_type"]
        if ex.get("pan_masked"):
            profile.pan_masked = ex["pan_masked"]
        if res.document_type == "PRIVATE_POLICY":
            # Stashed for optimizer via session private_policies
            pass
        profile.documents_pulled.append(res.document_type)

    return profile


def profile_to_dict(profile: VerifiedProfile) -> dict[str, Any]:
    return asdict(profile)
