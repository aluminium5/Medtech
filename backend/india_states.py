"""All Indian States & Union Territories (ISO 3166-2:IN style codes)."""

from __future__ import annotations

# code → (name, capital/HQ used for seed hospitals, typical state scheme code or None)
INDIA_STATES: dict[str, tuple[str, str, str | None]] = {
    "AN": ("Andaman and Nicobar Islands", "Port Blair", None),
    "AP": ("Andhra Pradesh", "Amaravati", "DR_YSR"),
    "AR": ("Arunachal Pradesh", "Itanagar", None),
    "AS": ("Assam", "Guwahati", "AJJSS"),
    "BR": ("Bihar", "Patna", None),
    "CH": ("Chandigarh", "Chandigarh", None),
    "CT": ("Chhattisgarh", "Raipur", "DR_KHS"),
    "DH": ("Dadra and Nagar Haveli and Daman and Diu", "Daman", None),
    "DL": ("Delhi", "New Delhi", None),
    "GA": ("Goa", "Panaji", None),
    "GJ": ("Gujarat", "Gandhinagar", "MAA"),
    "HR": ("Haryana", "Chandigarh", None),
    "HP": ("Himachal Pradesh", "Shimla", None),
    "JK": ("Jammu and Kashmir", "Srinagar", None),
    "JH": ("Jharkhand", "Ranchi", None),
    "KA": ("Karnataka", "Bengaluru", "YESHASVINI"),
    "KL": ("Kerala", "Thiruvananthapuram", "KARUNYA"),
    "LA": ("Ladakh", "Leh", None),
    "LD": ("Lakshadweep", "Kavaratti", None),
    "MP": ("Madhya Pradesh", "Bhopal", "Niramayam"),
    "MH": ("Maharashtra", "Mumbai", "MJPJAY"),
    "MN": ("Manipur", "Imphal", None),
    "ML": ("Meghalaya", "Shillong", None),
    "MZ": ("Mizoram", "Aizawl", None),
    "NL": ("Nagaland", "Kohima", None),
    "OD": ("Odisha", "Bhubaneswar", "BSKY"),
    "PY": ("Puducherry", "Puducherry", None),
    "PB": ("Punjab", "Chandigarh", "Sarbat"),
    "RJ": ("Rajasthan", "Jaipur", "CHIRANJEEVI"),
    "SK": ("Sikkim", "Gangtok", None),
    "TN": ("Tamil Nadu", "Chennai", "CMCHIS"),
    "TS": ("Telangana", "Hyderabad", "AAROGYASRI"),
    "TR": ("Tripura", "Agartala", None),
    "UP": ("Uttar Pradesh", "Lucknow", None),
    "UK": ("Uttarakhand", "Dehradun", "Atal"),
    "WB": ("West Bengal", "Kolkata", "Swasthya_Sathi"),
}

ALL_STATE_CODES: list[str] = sorted(INDIA_STATES.keys())


def state_name(code: str) -> str:
    row = INDIA_STATES.get(code.upper())
    return row[0] if row else code


def state_hq(code: str) -> str:
    row = INDIA_STATES.get(code.upper())
    return row[1] if row else "HQ"


def state_scheme(code: str) -> str | None:
    row = INDIA_STATES.get(code.upper())
    return row[2] if row else None
