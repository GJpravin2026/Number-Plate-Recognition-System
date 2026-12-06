"""
validator.py
------------
Rule-based (non-AI) validation of Indian vehicle registration plates.

Standard Indian plate format:
    XX 00 XX 0000        (e.g. "TN 01 AB 1234")
    - 2 letters : State/UT code
    - 1-2 digits: RTO district code
    - 1-3 letters: Series code (sometimes omitted on older/BH-series plates)
    - 1-4 digits: Unique registration number

This module never claims to be exhaustive of every real-world edge case
(temporary plates, diplomatic plates, BH-series, VIP plates, etc.) —
it validates against the common civilian format and recognises official
state/UT codes.
"""

import re

# Official Indian state and union territory RTO codes (as of current records).
INDIAN_STATE_CODES = {
    "AN": "Andaman and Nicobar Islands", "AP": "Andhra Pradesh", "AR": "Arunachal Pradesh",
    "AS": "Assam", "BR": "Bihar", "CH": "Chandigarh", "CG": "Chhattisgarh",
    "DD": "Daman and Diu", "DL": "Delhi", "DN": "Dadra and Nagar Haveli",
    "GA": "Goa", "GJ": "Gujarat", "HR": "Haryana", "HP": "Himachal Pradesh",
    "JH": "Jharkhand", "JK": "Jammu and Kashmir", "KA": "Karnataka", "KL": "Kerala",
    "LA": "Ladakh", "LD": "Lakshadweep", "MH": "Maharashtra", "ML": "Meghalaya",
    "MN": "Manipur", "MP": "Madhya Pradesh", "MZ": "Mizoram", "NL": "Nagaland",
    "OD": "Odisha", "OR": "Odisha", "PB": "Punjab", "PY": "Puducherry",
    "RJ": "Rajasthan", "SK": "Sikkim", "TN": "Tamil Nadu", "TR": "Tripura",
    "TS": "Telangana", "UK": "Uttarakhand", "UP": "Uttar Pradesh",
    "WB": "West Bengal", "TN": "Tamil Nadu",
}

# Standard civilian plate: 2 letters, 1-2 digits, 1-3 letters, 1-4 digits
STANDARD_PLATE_REGEX = re.compile(r"^([A-Z]{2})\s*(\d{1,2})\s*([A-Z]{1,3})\s*(\d{1,4})$")

# BH-series (Bharat series) format: YY BH #### XX  e.g. "22 BH 1234 AB"
BH_SERIES_REGEX = re.compile(r"^(\d{2})\s*BH\s*(\d{4})\s*([A-Z]{1,2})$")


def clean_plate_text(raw_text: str) -> str:
    """
    Normalise OCR output before validation:
    - Uppercase
    - Strip anything that isn't A-Z or 0-9
    - Collapse whitespace
    """
    if not raw_text:
        return ""
    text = raw_text.upper()
    text = re.sub(r"[^A-Z0-9]", "", text)
    return text.strip()


def format_plate_display(clean_text: str) -> str:
    """
    Try to re-insert spaces into a cleaned plate string for a readable
    display format, e.g. 'TN01AB1234' -> 'TN 01 AB 1234'.
    Falls back to returning the string unmodified if it doesn't match
    the expected pattern.
    """
    match = re.match(r"^([A-Z]{2})(\d{1,2})([A-Z]{1,3})(\d{1,4})$", clean_text)
    if match:
        return " ".join(match.groups())
    return clean_text


def validate_indian_plate(raw_text: str) -> dict:
    """
    Validate OCR text against Indian plate formatting rules.

    Returns a dict:
        {
            "clean_text": "TN01AB1234",
            "display_text": "TN 01 AB 1234",
            "is_valid": True/False,
            "state_code": "TN",
            "state_name": "Tamil Nadu",
            "plate_type": "standard" | "bh_series" | "unknown"
        }
    """
    clean_text = clean_plate_text(raw_text)
    result = {
        "clean_text": clean_text,
        "display_text": clean_text,
        "is_valid": False,
        "state_code": "",
        "state_name": "",
        "plate_type": "unknown",
    }

    if not clean_text:
        return result

    # Try standard format first
    match = STANDARD_PLATE_REGEX.match(clean_text)
    if match:
        state_code = match.group(1)
        if state_code in INDIAN_STATE_CODES:
            result.update({
                "is_valid": True,
                "state_code": state_code,
                "state_name": INDIAN_STATE_CODES[state_code],
                "plate_type": "standard",
                "display_text": format_plate_display(clean_text),
            })
            return result

    # Try BH-series format
    bh_match = BH_SERIES_REGEX.match(clean_text)
    if bh_match:
        result.update({
            "is_valid": True,
            "state_code": "BH",
            "state_name": "Bharat Series (All-India)",
            "plate_type": "bh_series",
            "display_text": clean_text,
        })
        return result

    # Not a recognised format
    # Still try to surface a state code if the first 2 letters match one,
    # even though full validation failed (helps partial/noisy OCR reads).
    if len(clean_text) >= 2 and clean_text[:2] in INDIAN_STATE_CODES:
        result["state_code"] = clean_text[:2]
        result["state_name"] = INDIAN_STATE_CODES[clean_text[:2]]

    return result
