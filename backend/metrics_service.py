"""
Public dashboard metrics — national reference + platform-live counts.
National figures are labeled indicative (NHA public reporting bands).
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from optimizer_engine import load_cis, load_hospitals, load_packages

DATA_DIR = Path(__file__).resolve().parent / "data"

# Indicative national bands commonly cited from NHA / PM-JAY public materials.
# Always shown with source disclaimer — not a live NHA API pull.
NATIONAL_REFERENCE = {
    "hospital_admissions_label": "7.5+ crore",
    "hospital_admissions_numeric_crore": 7.5,
    "states_and_uts": 36,
    "empanelled_hospitals_label": "30,000+",
    "empanelled_hospitals_numeric": 30000,
    "beneficiary_families_label": "12+ crore families (eligible universe)",
    "cover_per_family_inr": 500000,
    "source": "Indicative figures from NHA / PM-JAY public dashboards & reports — confirm on pmjay.gov.in",
    "as_of": "Reference band 2024–25",
}


def _states_in_local_directory() -> list[str]:
    states: set[str] = set()
    for path in DATA_DIR.glob("hospitals_*.json"):
        # hospitals_MH.json → MH
        code = path.stem.replace("hospitals_", "")
        if len(code) == 2:
            states.add(code.upper())
    if not states:
        for h in load_hospitals("MH"):
            if h.get("state_code"):
                states.add(str(h["state_code"]).upper())
    return sorted(states)


def platform_live() -> dict[str, Any]:
    packages = load_packages()
    cis = load_cis()
    states = _states_in_local_directory()
    hospitals = []
    for st in states or ["MH"]:
        hospitals.extend(load_hospitals(st))
    # dedupe by hospital_id+state
    seen: set[str] = set()
    unique_hospitals = []
    for h in hospitals:
        key = f"{h.get('hospital_id')}|{h.get('state_code')}"
        if key in seen:
            continue
        seen.add(key)
        unique_hospitals.append(h)

    specialties: set[str] = set()
    for p in packages:
        if p.get("specialty"):
            specialties.add(str(p["specialty"]))

    public_count = sum(1 for h in unique_hospitals if h.get("hospital_type") == "PUBLIC")
    private_count = sum(1 for h in unique_hospitals if h.get("hospital_type") == "PRIVATE")
    nabh = sum(1 for h in unique_hospitals if h.get("nabh_accredited"))

    return {
        "hbp_packages": len(packages),
        "specialties_mapped": len(specialties),
        "hospitals_in_directory": len(unique_hospitals),
        "hospitals_public": public_count,
        "hospitals_private": private_count,
        "hospitals_nabh": nabh,
        "states_in_directory": len(states) or (1 if unique_hospitals else 0),
        "state_codes": states or (["MH"] if unique_hospitals else []),
        "cis_products": len(cis),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }


def dashboard_metrics() -> dict[str, Any]:
    live = platform_live()
    return {
        "national_reference": NATIONAL_REFERENCE,
        "platform_live": live,
        "highlights": [
            {
                "id": "admissions",
                "label": "Hospital admissions under PM-JAY",
                "value": NATIONAL_REFERENCE["hospital_admissions_label"],
                "hint": "National reference (NHA public reporting)",
            },
            {
                "id": "states",
                "label": "States & UTs covered",
                "value": str(NATIONAL_REFERENCE["states_and_uts"]),
                "hint": "All Indian States and Union Territories",
            },
            {
                "id": "hospitals_national",
                "label": "Empanelled hospitals (national)",
                "value": NATIONAL_REFERENCE["empanelled_hospitals_label"],
                "hint": "Across public & private facilities",
            },
            {
                "id": "cover",
                "label": "Cover per eligible family",
                "value": "₹5 lakh",
                "hint": "PM-JAY / Ayushman Vay Vandana inpatient cap",
            },
            {
                "id": "packages_live",
                "label": "HBP packages on this platform",
                "value": str(live["hbp_packages"]),
                "hint": "From scraper / seed master",
            },
            {
                "id": "hospitals_live",
                "label": "Hospitals in local directory",
                "value": str(live["hospitals_in_directory"]),
                "hint": f"States loaded: {', '.join(live['state_codes']) or '—'}",
            },
        ],
    }
