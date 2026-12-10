"""
Vruddha Saathi — Deterministic dual-pathway optimizer.

NO LLM financial math. All co-pay, room-rent proportionate deductions,
Super Top-Up deductible triggers, and dual-claim splits run in pure Python.
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Optional

DATA_DIR = Path(__file__).resolve().parent / "data"

# ---------------------------------------------------------------------------
# Domain models
# ---------------------------------------------------------------------------

CENTRAL_EXCLUSIONS = frozenset({"CGHS", "ECHS", "CAPF"})

# Maharashtra: Yellow/Orange/White unlock universal MJPJAY + PM-JAY
MH_UNIVERSAL_CARDS = frozenset({"AAY", "PHH", "YELLOW", "ORANGE", "WHITE"})

AYUSHMAN_VAY_VANDANA_AGE = 70
PMJAY_COVER_INR = 500_000  # ₹5 lakh


@dataclass
class UserPolicy:
    insurer_name: str
    product_name: str
    sum_insured_inr: int
    senior_copay_pct: float = 0.0
    room_rent_cap_inr: Optional[int] = None
    room_rent_pct_si: Optional[float] = None
    ped_waiting_months: int = 0
    ped_months_elapsed: int = 999  # default: waiting done
    is_super_topup: bool = False
    deductible_inr: int = 0
    is_corporate_retiree: bool = False
    zero_copay: bool = False


@dataclass
class EligibilityInput:
    age_years: int
    state_code: str
    district: str = ""
    ration_category: str = "UNKNOWN"
    exclusion_type: str = "NONE"  # CGHS | ECHS | CAPF | NONE
    welfare_flags: list[str] = field(default_factory=list)
    secc_eligible: bool = False
    has_pmjay: bool = False
    private_policies: list[UserPolicy] = field(default_factory=list)
    vay_vandana_already_opted: bool = False


@dataclass
class ProcedureContext:
    ailment_query: str
    estimated_bill_inr: int
    preferred_room_rent_per_day: int = 5000
    length_of_stay_days: int = 5
    hospital_tier: int = 1  # 1/2/3 for HBP rates
    hospital_empanelled: bool = True
    specialty: str = ""
    package_code: Optional[str] = None
    package_name: Optional[str] = None
    package_rate_inr: Optional[int] = None


@dataclass
class LineItem:
    label: str
    amount_inr: int
    meta: dict[str, Any] = field(default_factory=dict)


@dataclass
class PathwayResult:
    pathway: str  # A_OPTIMAL | B_GOVT_FALLBACK
    title: str
    summary: str
    total_bill_inr: int
    govt_payout_inr: int
    private_payout_inr: int
    patient_oop_inr: int
    line_items: list[LineItem]
    steps: list[str]
    hospitals: list[dict[str, Any]]
    warnings: list[str]
    blocked: bool = False
    block_reason: Optional[str] = None


@dataclass
class OptimizationOutput:
    ailment_query: str
    matched_package: Optional[dict[str, Any]]
    eligibility: dict[str, Any]
    pathway_a: dict[str, Any]
    pathway_b: dict[str, Any]
    recommended: str
    veto_messages: list[str]


# ---------------------------------------------------------------------------
# Data loaders
# ---------------------------------------------------------------------------

def _load_json(name: str) -> list[dict[str, Any]]:
    path = DATA_DIR / name
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def load_packages() -> list[dict[str, Any]]:
    return _load_json("hbp_packages.json")


def load_hospitals(state_code: str) -> list[dict[str, Any]]:
    code = (state_code or "").upper()
    if code in {"", "ALL", "*"}:
        master = _load_json("hospitals_ALL.json")
        if master:
            return master
        # merge per-state files
        merged: list[dict[str, Any]] = []
        seen: set[str] = set()
        for p in sorted(DATA_DIR.glob("hospitals_*.json")):
            if p.name in {"hospitals_ALL.json", "hospitals_all_states_seed.json"}:
                continue
            for row in json.loads(p.read_text(encoding="utf-8")):
                key = f"{row.get('hospital_id')}|{row.get('state_code')}"
                if key in seen:
                    continue
                seen.add(key)
                merged.append(row)
        return merged

    rows = _load_json(f"hospitals_{code}.json")
    if rows:
        return rows
    for p in DATA_DIR.glob("hospitals_*.json"):
        if p.name.startswith("hospitals_ALL"):
            continue
        return json.loads(p.read_text(encoding="utf-8"))
    return []


def load_cis() -> list[dict[str, Any]]:
    return _load_json("private_cis.json")


# ---------------------------------------------------------------------------
# Eligibility rules (pan-India)
# ---------------------------------------------------------------------------

def evaluate_govt_eligibility(user: EligibilityInput) -> dict[str, Any]:
    """
    Returns scheme flags + CGHS/ECHS/CAPF hard veto for Ayushman Vay Vandana.
    """
    state = user.state_code.upper()
    cat = user.ration_category.upper()
    age = user.age_years
    exclusion = user.exclusion_type.upper() if user.exclusion_type else "NONE"

    eligible_pmjay = False
    eligible_state = False
    eligible_vay_vandana = False
    state_scheme_code: Optional[str] = None
    reasons: list[str] = []
    veto_messages: list[str] = []

    # --- Age ≥ 70 → Ayushman Vay Vandana universal (subject to forfeiture veto)
    if age >= AYUSHMAN_VAY_VANDANA_AGE:
        eligible_vay_vandana = True
        reasons.append(f"Age {age} ≥ 70 → Ayushman Vay Vandana universal eligibility")

    # --- State PDS / NFSA mappings
    try:
        from india_states import state_name, state_scheme
    except ImportError:
        state_name = lambda c: c  # noqa: E731
        state_scheme = lambda c: None  # noqa: E731

    if state == "MH" and cat in MH_UNIVERSAL_CARDS:
        eligible_pmjay = True
        eligible_state = True
        state_scheme_code = "MJPJAY"
        reasons.append(f"Maharashtra {cat} ration card unlocks PM-JAY + MJPJAY")
    elif cat in {"AAY", "PHH"}:
        eligible_pmjay = True
        scheme = state_scheme(state)
        if scheme:
            eligible_state = True
            state_scheme_code = scheme
            reasons.append(
                f"{state_name(state)} {cat} → PM-JAY"
                + (f" + {scheme}" if scheme else "")
            )
        else:
            reasons.append(f"{cat} NFSA category → PM-JAY eligible ({state_name(state)})")
    elif cat in {"YELLOW", "ORANGE", "WHITE"} and state == "MH":
        eligible_pmjay = True
        eligible_state = True
        state_scheme_code = "MJPJAY"
        reasons.append(f"Maharashtra {cat} ration card unlocks PM-JAY + MJPJAY")

    # SECC / welfare for 60–69
    if 60 <= age < 70:
        if user.secc_eligible:
            eligible_pmjay = True
            reasons.append("SECC deprivation / urban occupation flag → PM-JAY")
        if set(user.welfare_flags) & {"BOCW", "ESHRAM", "ASHA", "ANGANWADI"}:
            eligible_pmjay = True
            reasons.append("Welfare labour registry flag → PM-JAY pathway")

    if user.has_pmjay:
        eligible_pmjay = True
        reasons.append("Existing PM-JAY / ABHA wallet flag")

    # ESIC stacks freely (not a forfeiture trigger)
    if "ESIC" in user.welfare_flags:
        reasons.append("ESIC present — stacks with schemes; no forfeiture")

    # --- CRITICAL VETO: CGHS / ECHS / CAPF ↔ Ayushman Vay Vandana
    protect_central = exclusion in CENTRAL_EXCLUSIONS
    block_vay_vandana_switch = False
    if protect_central and eligible_vay_vandana and not user.vay_vandana_already_opted:
        block_vay_vandana_switch = True
        veto_messages.append(
            "HARD VETO — CGHS/ECHS/CAPF one-time choice: switching to Ayushman Vay Vandana "
            "permanently forfeits unlimited annual hospitalization and free lifelong OPD/medicines "
            "in exchange for a capped ₹5 lakh inpatient-only policy. Engine will NOT auto-switch. "
            "Private insurance and ESIC do NOT trigger forfeiture and may stack."
        )
        # Keep Vay Vandana flagged as available only with explicit human override (not auto)
        eligible_vay_vandana = False
        reasons.append("Ayushman Vay Vandana auto-enrol blocked by central scheme forfeiture guardrail")

    # Superior plan protection
    superior_central = protect_central

    return {
        "eligible_pmjay": eligible_pmjay,
        "eligible_state_scheme": eligible_state,
        "state_scheme_code": state_scheme_code,
        "eligible_vay_vandana": eligible_vay_vandana,
        "block_vay_vandana_switch": block_vay_vandana_switch,
        "protect_central_scheme": superior_central,
        "exclusion_type": exclusion,
        "cover_cap_inr": PMJAY_COVER_INR,
        "reasons": reasons,
        "veto_messages": veto_messages,
        # PED: govt schemes cover PED from Day 1
        "govt_ped_waiting_months": 0,
    }


# ---------------------------------------------------------------------------
# Package matching
# ---------------------------------------------------------------------------

def match_hbp_package(query: str, packages: Optional[list[dict[str, Any]]] = None) -> Optional[dict[str, Any]]:
    packages = packages or load_packages()
    if not packages:
        return None

    q = query.lower()
    tokens = [t for t in re.split(r"[^a-z0-9]+", q) if len(t) > 2]

    best: Optional[dict[str, Any]] = None
    best_score = 0
    for pkg in packages:
        name = str(pkg.get("package_name", "")).lower()
        spec = str(pkg.get("specialty", "")).lower()
        code = str(pkg.get("package_code", "")).lower()
        score = 0
        for t in tokens:
            if t in name:
                score += 3
            if t in spec:
                score += 2
            if t in code:
                score += 1
        # Keyword boosts
        boosts = {
            "knee": ["knee", "tkr"],
            "hip": ["hip", "thr"],
            "heart": ["cabg", "ptca", "cardiac", "stent", "angio"],
            "cataract": ["cataract", "iol", "phaco"],
            "dialysis": ["dialy", "haemo"],
            "cancer": ["chemo", "onco"],
            "stroke": ["stroke", "thrombolysis"],
        }
        for key, words in boosts.items():
            if key in q and any(w in name or w in spec for w in words):
                score += 5
        if score > best_score:
            best_score = score
            best = pkg

    if best is None or best_score == 0:
        # Unspecified surgical fallback
        for pkg in packages:
            if pkg.get("is_unspecified_pkg"):
                return pkg
        return packages[-1] if packages else None
    return best


def package_rate(pkg: dict[str, Any], tier: int = 1) -> int:
    key = {1: "tier1_rate_inr", 2: "tier2_rate_inr", 3: "tier3_rate_inr"}.get(tier, "tier1_rate_inr")
    return int(pkg.get(key) or pkg.get("tier1_rate_inr") or 0)


# ---------------------------------------------------------------------------
# Deterministic financial calculators
# ---------------------------------------------------------------------------

def calc_senior_copay(covered_amount: int, copay_pct: float) -> tuple[int, int]:
    """Returns (insurer_pays, patient_copay)."""
    if copay_pct <= 0:
        return covered_amount, 0
    patient = int(round(covered_amount * (copay_pct / 100.0)))
    insurer = covered_amount - patient
    return insurer, patient


def calc_room_rent_proportionate(
    bill_inr: int,
    actual_room_per_day: int,
    allowed_room_per_day: int,
) -> tuple[int, int]:
    """
    Proportionate deduction: admissible = bill * (allowed / actual) when actual > allowed.
    Returns (admissible_bill, deduction).
    """
    if allowed_room_per_day <= 0 or actual_room_per_day <= allowed_room_per_day:
        return bill_inr, 0
    ratio = allowed_room_per_day / actual_room_per_day
    admissible = int(round(bill_inr * ratio))
    return admissible, bill_inr - admissible


def calc_super_topup(excess_over_deductible: int, deductible: int, already_paid_by_primary: int) -> int:
    """
    Super Top-Up pays after deductible is satisfied.
    If primary (govt/private) payout already meets deductible, STU covers the remainder.
    """
    remaining_deductible = max(0, deductible - already_paid_by_primary)
    claimable = max(0, excess_over_deductible - remaining_deductible)
    return claimable


def private_policy_admissible(
    bill: int,
    policy: UserPolicy,
    room_per_day: int,
) -> dict[str, Any]:
    """Apply room-rent + co-pay traps deterministically."""
    warnings: list[str] = []
    working = bill

    # PED waiting
    ped_active = policy.ped_months_elapsed < policy.ped_waiting_months
    if ped_active:
        return {
            "admissible": 0,
            "insurer_pays": 0,
            "patient_pays": bill,
            "ped_blocked": True,
            "warnings": [
                f"PED waiting active: {policy.ped_waiting_months - policy.ped_months_elapsed} months remaining "
                f"on {policy.product_name}"
            ],
        }

    # Room rent cap / proportionate
    if policy.room_rent_cap_inr:
        admissible, ded = calc_room_rent_proportionate(working, room_per_day, policy.room_rent_cap_inr)
        if ded:
            warnings.append(
                f"Room-rent cap ₹{policy.room_rent_cap_inr}/day → proportionate deduction ₹{ded:,}"
            )
        working = admissible
    elif policy.room_rent_pct_si:
        allowed = int(policy.sum_insured_inr * (policy.room_rent_pct_si / 100.0))
        # interpret % SI as daily room allowance approximation when cap missing
        admissible, ded = calc_room_rent_proportionate(working, room_per_day, max(allowed, 1))
        if ded:
            warnings.append(
                f"Room rent {policy.room_rent_pct_si}% of SI → proportionate deduction ₹{ded:,}"
            )
        working = admissible

    # Cap at SI
    working = min(working, policy.sum_insured_inr)

    copay_pct = 0.0 if policy.zero_copay else policy.senior_copay_pct
    insurer, patient_copay = calc_senior_copay(working, copay_pct)
    if patient_copay:
        warnings.append(f"Senior co-pay {copay_pct:g}% → patient ₹{patient_copay:,}")

    patient_total = (bill - working) + patient_copay
    return {
        "admissible": working,
        "insurer_pays": insurer,
        "patient_pays": patient_total,
        "patient_copay": patient_copay,
        "ped_blocked": False,
        "warnings": warnings,
    }


# ---------------------------------------------------------------------------
# Pathway builders
# ---------------------------------------------------------------------------

def select_hospitals(
    state_code: str,
    specialty: str,
    schemes: list[str],
    limit: int = 5,
) -> list[dict[str, Any]]:
    rows = load_hospitals(state_code)
    specialty_l = specialty.lower()
    filtered = []
    for h in rows:
        if not h.get("active", True):
            continue
        specs = [s.lower() for s in h.get("active_specialties", [])]
        if specialty_l and specialty_l not in " ".join(specs) and not any(specialty_l[:5] in s for s in specs):
            # soft match: keep general hospitals
            if "general" not in " ".join(specs):
                continue
        hosp_schemes = [s.upper() for s in h.get("schemes", [])]
        if schemes and not any(s.upper() in hosp_schemes for s in schemes):
            continue
        filtered.append(h)
    # Prefer NABH + public for Pathway B
    filtered.sort(key=lambda x: (not x.get("nabh_accredited", False), x.get("hospital_type") != "PUBLIC"))
    return filtered[:limit]


def build_pathway_a(
    user: EligibilityInput,
    elig: dict[str, Any],
    ctx: ProcedureContext,
) -> PathwayResult:
    """
    Pathway A — Optimal / Maximum Benefit:
      - Protect CGHS/ECHS/CAPF or 0% co-pay ₹10L+ corporate retiree
      - Dual-claim: Govt first (0% co-pay, preserve NCB) → private / STU for excess
    """
    bill = ctx.estimated_bill_inr
    lines: list[LineItem] = [LineItem("Estimated hospital bill", bill)]
    warnings: list[str] = []
    steps: list[str] = []
    govt_pay = 0
    private_pay = 0
    oop = 0

    # 1. Protect superior central schemes
    if elig["protect_central_scheme"]:
        steps.append(
            f"Retain {elig['exclusion_type']} as primary — do NOT switch to Ayushman Vay Vandana"
        )
        # Model central cover as near-full hospitalization (unlimited annual — treat bill as covered)
        govt_pay = bill
        lines.append(LineItem(f"{elig['exclusion_type']} hospitalization cover", -bill))
        oop = 0
        warnings.extend(elig.get("veto_messages", []))
        hospitals = select_hospitals(user.state_code, ctx.specialty, ["CGHS", "ECHS", "CAPF", "PMJAY"])
        return PathwayResult(
            pathway="A_OPTIMAL",
            title="Pathway A — Protect central scheme (maximum benefit)",
            summary=(
                f"Keep {elig['exclusion_type']} primary. Unlimited hospitalization preserved. "
                f"Estimated OOP ₹{oop:,}."
            ),
            total_bill_inr=bill,
            govt_payout_inr=govt_pay,
            private_payout_inr=0,
            patient_oop_inr=oop,
            line_items=lines,
            steps=steps + [
                "Present central scheme card at empaneled / CGHS-panel hospital",
                "Cashless or reimbursement per scheme rules",
                "Stack private policy only for non-covered upgrades if needed",
            ],
            hospitals=hospitals,
            warnings=warnings,
        )

    # 2. Corporate retiree 0% co-pay ₹10L+
    corporate = [
        p for p in user.private_policies
        if p.is_corporate_retiree and (p.zero_copay or p.senior_copay_pct == 0) and p.sum_insured_inr >= 1_000_000
    ]
    if corporate:
        pol = corporate[0]
        steps.append(f"Use corporate retiree plan {pol.product_name} (0% co-pay, SI ₹{pol.sum_insured_inr:,})")
        covered = min(bill, pol.sum_insured_inr)
        private_pay = covered
        oop = bill - covered
        lines.append(LineItem(f"{pol.insurer_name} — {pol.product_name}", -covered))
        if oop:
            lines.append(LineItem("Patient OOP (above SI)", oop))
        return PathwayResult(
            pathway="A_OPTIMAL",
            title="Pathway A — Corporate retiree primary",
            summary=f"0% co-pay corporate plan covers ₹{covered:,}. OOP ₹{oop:,}.",
            total_bill_inr=bill,
            govt_payout_inr=0,
            private_payout_inr=private_pay,
            patient_oop_inr=oop,
            line_items=lines,
            steps=steps + ["File cashless with TPA", "Preserve NCB by avoiding unnecessary claims elsewhere"],
            hospitals=select_hospitals(user.state_code, ctx.specialty, ["PMJAY"]),
            warnings=warnings,
        )

    # 3. Dual-claim stacking: Govt scheme first → private / STU second
    remaining = bill
    schemes_for_hosp = []

    if elig["eligible_pmjay"] or elig["eligible_state_scheme"] or elig["eligible_vay_vandana"]:
        package_cover = ctx.package_rate_inr or min(bill, elig["cover_cap_inr"])
        # Empanelled cashless at package rate; excess may remain
        if ctx.hospital_empanelled:
            govt_pay = min(remaining, package_cover, elig["cover_cap_inr"])
        else:
            govt_pay = 0
            warnings.append("Hospital not empanelled — govt cashless unavailable; private primary")

        if govt_pay:
            scheme_label = elig.get("state_scheme_code") or (
                "Ayushman Vay Vandana" if elig["eligible_vay_vandana"] else "PM-JAY"
            )
            lines.append(LineItem(f"{scheme_label} package payout (0% co-pay)", -govt_pay))
            steps.append(f"Primary billing via {scheme_label} at empaneled hospital (preserves private NCB)")
            schemes_for_hosp = [scheme_label, "PMJAY"]
            if elig.get("state_scheme_code"):
                schemes_for_hosp.append(elig["state_scheme_code"])
            remaining -= govt_pay

    # Apply private policies to remaining (and upgrades)
    primary_private = [p for p in user.private_policies if not p.is_super_topup]
    topups = [p for p in user.private_policies if p.is_super_topup]

    for pol in primary_private:
        if remaining <= 0:
            break
        result = private_policy_admissible(remaining, pol, ctx.preferred_room_rent_per_day)
        warnings.extend(result["warnings"])
        if result["ped_blocked"]:
            continue
        private_pay += result["insurer_pays"]
        oop += result["patient_pays"] - max(0, remaining - result["admissible"])
        # Clarify: patient pays deduction + copay on this slice
        slice_oop = remaining - result["insurer_pays"]
        lines.append(
            LineItem(
                f"{pol.insurer_name} {pol.product_name} (after co-pay/room rules)",
                -result["insurer_pays"],
                meta={"patient_slice_oop": slice_oop},
            )
        )
        steps.append(f"Secondary claim: {pol.product_name} for residual / upgrades")
        remaining = slice_oop

    # Super Top-Up — deductible satisfied by govt + primary private payout
    primary_paid = govt_pay + private_pay
    for stu in topups:
        if remaining <= 0:
            break
        claimable = calc_super_topup(remaining + primary_paid, stu.deductible_inr, primary_paid)
        claimable = min(claimable, remaining, stu.sum_insured_inr)
        if claimable <= 0:
            warnings.append(
                f"Super Top-Up {stu.product_name}: deductible ₹{stu.deductible_inr:,} not met "
                f"(primary paid ₹{primary_paid:,})"
            )
            continue
        # Still apply copay if any
        insurer, patient_copay = calc_senior_copay(claimable, stu.senior_copay_pct)
        private_pay += insurer
        oop += patient_copay
        remaining -= claimable
        remaining += patient_copay  # copay returns to OOP bucket conceptually
        lines.append(LineItem(f"Super Top-Up {stu.product_name}", -insurer))
        steps.append(
            f"Super Top-Up triggered — govt/primary ₹{primary_paid:,} satisfies deductible ₹{stu.deductible_inr:,}"
        )

    oop = max(oop, remaining)
    if remaining > 0 and remaining == oop:
        lines.append(LineItem("Patient out-of-pocket (uncovered)", remaining))

    # Recompute clean OOP
    oop = bill - govt_pay - private_pay
    if oop < 0:
        oop = 0

    hospitals = select_hospitals(
        user.state_code,
        ctx.specialty,
        schemes_for_hosp or ["PMJAY"],
    )

    if not user.private_policies and not (elig["eligible_pmjay"] or elig["eligible_state_scheme"] or elig["eligible_vay_vandana"]):
        warnings.append("No govt eligibility and no private policies on file — Pathway A is self-pay")
        oop = bill

    return PathwayResult(
        pathway="A_OPTIMAL",
        title="Pathway A — Optimal dual-claim stack",
        summary=(
            f"Govt ₹{govt_pay:,} + Private ₹{private_pay:,} → Patient OOP ₹{oop:,}. "
            "Govt billed first to protect private NCB."
        ),
        total_bill_inr=bill,
        govt_payout_inr=govt_pay,
        private_payout_inr=private_pay,
        patient_oop_inr=oop,
        line_items=lines,
        steps=steps or ["Self-pay — add eligibility documents or policy CIS"],
        hospitals=hospitals,
        warnings=warnings,
    )


def build_pathway_b(
    user: EligibilityInput,
    elig: dict[str, Any],
    ctx: ProcedureContext,
) -> PathwayResult:
    """
    Pathway B — Pure government end-to-end cashless (₹0 OOP when empanelled + eligible).
    """
    bill = ctx.estimated_bill_inr
    warnings: list[str] = list(elig.get("veto_messages", []))
    lines: list[LineItem] = [LineItem("Estimated market bill (reference)", bill)]

    can_govt = elig["eligible_pmjay"] or elig["eligible_state_scheme"] or elig["eligible_vay_vandana"]

    if elig["protect_central_scheme"]:
        # Pathway B still available via central scheme hospital workflow
        return PathwayResult(
            pathway="B_GOVT_FALLBACK",
            title="Pathway B — Central scheme cashless workflow",
            summary=f"Use {elig['exclusion_type']} panel hospital end-to-end. Estimated OOP ₹0.",
            total_bill_inr=bill,
            govt_payout_inr=bill,
            private_payout_inr=0,
            patient_oop_inr=0,
            line_items=lines + [LineItem(f"{elig['exclusion_type']} cover", -bill)],
            steps=[
                f"Select {elig['exclusion_type']}-empanelled hospital",
                "Card verification at scheme desk",
                "Pre-authorization per scheme rules",
                "Cashless admission → discharge",
            ],
            hospitals=select_hospitals(user.state_code, ctx.specialty, [elig["exclusion_type"], "PMJAY"]),
            warnings=warnings,
        )

    if not can_govt:
        return PathwayResult(
            pathway="B_GOVT_FALLBACK",
            title="Pathway B — Government route unavailable",
            summary="No PM-JAY / state scheme / Vay Vandana eligibility detected.",
            total_bill_inr=bill,
            govt_payout_inr=0,
            private_payout_inr=0,
            patient_oop_inr=bill,
            line_items=lines,
            steps=[
                "Verify ration card category via DigiLocker",
                "Check SECC / e-Shram / BOCW flags if age 60–69",
                "If age ≥ 70, confirm Ayushman Vay Vandana enrolment (respect CGHS veto)",
            ],
            hospitals=[],
            warnings=warnings + ["Not eligible for cashless govt pathway with current profile"],
            blocked=True,
            block_reason="No qualifying government scheme eligibility",
        )

    scheme = elig.get("state_scheme_code") or (
        "Ayushman Vay Vandana" if elig["eligible_vay_vandana"] else "PM-JAY"
    )
    pkg_rate = ctx.package_rate_inr or min(bill, PMJAY_COVER_INR)
    # At empaneled hospital, package is cashless → ₹0 OOP for covered procedure
    # Unlisted life-saving → Unspecified Surgical Package
    oop = 0
    govt_pay = pkg_rate
    if bill > pkg_rate and not ctx.hospital_empanelled:
        oop = bill - pkg_rate
        warnings.append("Non-empanelled facility may leave residual OOP")

    lines.append(LineItem(f"{scheme} HBP package {ctx.package_code or ''}".strip(), -govt_pay))
    if ctx.package_name and "unspecified" in ctx.package_name.lower():
        warnings.append(
            "Mapped to Unspecified Surgical Package (up to ₹1 lakh; higher with SHA clinical approval). "
            "PED covered Day 1 under PM-JAY / MJPJAY / Vay Vandana."
        )

    hospitals = select_hospitals(
        user.state_code,
        ctx.specialty,
        [scheme, "PMJAY", elig.get("state_scheme_code") or "PMJAY"],
    )

    steps = [
        "Empanelled Hospital Selection (match specialty + active empanelment)",
        "Ayushman Mitra Desk — Biometric / Face e-KYC",
        "TMS Pre-Authorization Approval",
        "Cashless Admission",
        "Discharge + 15-Day Free Medicines (package bundled)",
    ]

    return PathwayResult(
        pathway="B_GOVT_FALLBACK",
        title="Pathway B — Government cashless end-to-end",
        summary=f"{scheme} package ₹{govt_pay:,} at empaneled hospital. Target OOP ₹{oop:,}.",
        total_bill_inr=bill,
        govt_payout_inr=govt_pay,
        private_payout_inr=0,
        patient_oop_inr=oop,
        line_items=lines,
        steps=steps,
        hospitals=hospitals,
        warnings=warnings,
    )


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def pathway_to_dict(p: PathwayResult) -> dict[str, Any]:
    d = asdict(p)
    return d


def optimize(
    user: EligibilityInput,
    ailment_query: str,
    estimated_bill_inr: Optional[int] = None,
    room_rent_per_day: int = 5000,
    los_days: int = 5,
    hospital_tier: int = 1,
    hospital_empanelled: bool = True,
) -> OptimizationOutput:
    elig = evaluate_govt_eligibility(user)
    pkg = match_hbp_package(ailment_query)
    specialty = (pkg or {}).get("specialty", "General Medicine")
    pkg_rate = package_rate(pkg, hospital_tier) if pkg else None
    bill = estimated_bill_inr or pkg_rate or 100_000

    ctx = ProcedureContext(
        ailment_query=ailment_query,
        estimated_bill_inr=bill,
        preferred_room_rent_per_day=room_rent_per_day,
        length_of_stay_days=los_days,
        hospital_tier=hospital_tier,
        hospital_empanelled=hospital_empanelled,
        specialty=specialty,
        package_code=(pkg or {}).get("package_code"),
        package_name=(pkg or {}).get("package_name"),
        package_rate_inr=pkg_rate,
    )

    path_a = build_pathway_a(user, elig, ctx)
    path_b = build_pathway_b(user, elig, ctx)

    # Recommend B when A leaves unaffordable OOP or private PED blocked
    ped_blocked = any("PED waiting" in w for w in path_a.warnings)
    unaffordable = path_a.patient_oop_inr > max(25_000, int(bill * 0.15))

    if path_a.patient_oop_inr == 0 and not path_a.blocked:
        recommended = "A_OPTIMAL"
    elif (unaffordable or ped_blocked) and not path_b.blocked:
        recommended = "B_GOVT_FALLBACK"
    elif path_a.patient_oop_inr <= path_b.patient_oop_inr:
        recommended = "A_OPTIMAL"
    else:
        recommended = "B_GOVT_FALLBACK"

    return OptimizationOutput(
        ailment_query=ailment_query,
        matched_package=pkg,
        eligibility=elig,
        pathway_a=pathway_to_dict(path_a),
        pathway_b=pathway_to_dict(path_b),
        recommended=recommended,
        veto_messages=list(elig.get("veto_messages", [])),
    )


def optimize_from_dict(payload: dict[str, Any]) -> dict[str, Any]:
    policies = [
        UserPolicy(**p) if not isinstance(p, UserPolicy) else p
        for p in payload.get("private_policies", [])
    ]
    user = EligibilityInput(
        age_years=int(payload["age_years"]),
        state_code=str(payload.get("state_code", "MH")),
        district=str(payload.get("district", "")),
        ration_category=str(payload.get("ration_category", "UNKNOWN")),
        exclusion_type=str(payload.get("exclusion_type", "NONE")),
        welfare_flags=list(payload.get("welfare_flags", [])),
        secc_eligible=bool(payload.get("secc_eligible", False)),
        has_pmjay=bool(payload.get("has_pmjay", False)),
        private_policies=policies,
        vay_vandana_already_opted=bool(payload.get("vay_vandana_already_opted", False)),
    )
    result = optimize(
        user=user,
        ailment_query=str(payload.get("ailment_query", "")),
        estimated_bill_inr=payload.get("estimated_bill_inr"),
        room_rent_per_day=int(payload.get("room_rent_per_day", 5000)),
        los_days=int(payload.get("los_days", 5)),
        hospital_tier=int(payload.get("hospital_tier", 1)),
        hospital_empanelled=bool(payload.get("hospital_empanelled", True)),
    )
    return asdict(result)


if __name__ == "__main__":
    # Ensure scrapers have seeded data
    from scraper_pipeline import run_all_scrapers
    import asyncio

    asyncio.run(run_all_scrapers("MH"))

    demo = optimize_from_dict(
        {
            "age_years": 72,
            "state_code": "MH",
            "ration_category": "ORANGE",
            "exclusion_type": "NONE",
            "ailment_query": "total knee replacement",
            "estimated_bill_inr": 250000,
            "private_policies": [
                {
                    "insurer_name": "Star Health",
                    "product_name": "Red Carpet",
                    "sum_insured_inr": 500000,
                    "senior_copay_pct": 30.0,
                    "room_rent_pct_si": 1.0,
                    "ped_waiting_months": 24,
                    "ped_months_elapsed": 6,
                }
            ],
        }
    )
    print(json.dumps(demo, indent=2))
