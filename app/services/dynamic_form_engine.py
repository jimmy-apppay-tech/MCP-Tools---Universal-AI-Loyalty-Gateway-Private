"""
Dynamic Conversational Form Engine (Centralized Form Handler)
All-in-One Form Submissions & Direct Profile Updates.

Features:
  - Single-reply registration: Sends the required format once, user replies with comma/newline/labelled values.
  - Supports comma-separated format: e.g. "Jimmy Tan, 1995-10-25, Selangor, Male"
  - Supports labelled format: e.g. "Name: Jimmy, Birthday: 1995-10-25, State: Selangor, Gender: Male"
  - Direct profile updates in 1 shot: "Change my name to Jimmy Tan" or "Update state to Penang"
  - Removes tedious step-by-step sequential questioning.
"""

import time
import re
import logging
from typing import Dict, Any, Optional, List
from app.core.cache import cache_manager

logger = logging.getLogger("dynamic_form_engine")

MALAYSIA_STATES = {
    "johor": "MY-01", "kedah": "MY-02", "kelantan": "MY-03", "melaka": "MY-04",
    "malacca": "MY-04", "negeri sembilan": "MY-05", "pahang": "MY-06", "penang": "MY-07",
    "pulau pinang": "MY-07", "perak": "MY-08", "perlis": "MY-09", "selangor": "MY-10",
    "terengganu": "MY-11", "sabah": "MY-12", "sarawak": "MY-13",
    "kuala lumpur": "MY-14", "wilayah persekutuan kuala lumpur": "MY-14", "kl": "MY-14",
    "labuan": "MY-15", "wilayah persekutuan labuan": "MY-15",
    "putrajaya": "MY-16", "wilayah persekutuan putrajaya": "MY-16"
}

STATE_CODE_TO_NAME = {
    "MY-01": "Johor", "MY-02": "Kedah", "MY-03": "Kelantan", "MY-04": "Melaka",
    "MY-05": "Negeri Sembilan", "MY-06": "Pahang", "MY-07": "Penang", "MY-08": "Perak",
    "MY-09": "Perlis", "MY-10": "Selangor", "MY-11": "Terengganu", "MY-12": "Sabah",
    "MY-13": "Sarawak", "MY-14": "Kuala Lumpur", "MY-15": "Labuan", "MY-16": "Putrajaya"
}


class DynamicFormEngine:
    """Handles all-in-one registration templates and direct profile edits."""

    def __init__(self):
        self.session_ttl_seconds = 600

    def get_registration_prompt(self, brand_name: str = "Oasis") -> str:
        """Returns the single-reply registration template."""
        return (
            f"🎉 *Welcome to {brand_name} Rewards!*\n\n"
            f"To complete your registration, please reply with your details separated by commas:\n\n"
            f"👉 *Format:*\n"
            f"`Full Name, Birthday (YYYY-MM-DD), State, Gender`\n\n"
            f"💡 *Example:*\n"
            f"`Jimmy Tan, 1995-10-25, Selangor, Male`\n\n"
            f"_(Or reply CANCEL to exit)_"
        )

    def parse_registration_input(self, user_input: str) -> Dict[str, Any]:
        """
        Parses all-in-one user input for registration.
        Supports both comma-separated: 'Jimmy Tan, 1995-10-25, Selangor, Male'
        and key-value labelled input: 'Name: Jimmy Tan, Birthday: ...'
        """
        text = str(user_input or "").strip()
        if not text:
            return {"valid": False, "error": "Please provide your registration details."}

        # Check for labelled key-value pairs first
        name_match = re.search(r"(?:name|nama)\s*[:=]\s*([^,\n]+)", text, re.I)
        bday_match = re.search(r"(?:birthday|bday|dob|lahir)\s*[:=]\s*([^,\n]+)", text, re.I)
        state_match = re.search(r"(?:state|negeri)\s*[:=]\s*([^,\n]+)", text, re.I)
        gender_match = re.search(r"(?:gender|jantina|sex)\s*[:=]\s*([^,\n]+)", text, re.I)

        if name_match and bday_match:
            raw_name = name_match.group(1).strip()
            raw_bday = bday_match.group(1).strip()
            raw_state = state_match.group(1).strip() if state_match else "Selangor"
            raw_gender = gender_match.group(1).strip() if gender_match else "male"
            return self._build_validated_reg_payload(raw_name, raw_bday, raw_state, raw_gender)

        # Fallback to comma/line separation: "Jimmy Tan, 1995-10-25, Selangor, Male"
        # Split on commas or newlines
        parts = [p.strip() for p in re.split(r"[,;\n]+", text) if p.strip()]

        if len(parts) < 2:
            return {
                "valid": False,
                "error": (
                    "Please reply with your details separated by commas:\n"
                    "`Full Name, Birthday (YYYY-MM-DD), State, Gender`\n\n"
                    "Example: `Jimmy Tan, 1995-10-25, Selangor, Male`"
                )
            }

        raw_name = parts[0]
        raw_bday = parts[1]
        raw_state = parts[2] if len(parts) > 2 else "Selangor"
        raw_gender = parts[3] if len(parts) > 3 else "male"

        return self._build_validated_reg_payload(raw_name, raw_bday, raw_state, raw_gender)

    def _build_validated_reg_payload(
        self,
        raw_name: str,
        raw_bday: str,
        raw_state: str,
        raw_gender: str
    ) -> Dict[str, Any]:
        """Validates and normalizes all 4 registration fields."""
        # 1. Full Name
        clean_name = raw_name.strip()
        if len(clean_name) < 2:
            return {"valid": False, "error": "Please provide a valid Full Name (at least 2 letters)."}

        # 2. Birthday
        clean_bday = self._normalize_date(raw_bday)
        if not clean_bday:
            return {
                "valid": False,
                "error": f"Invalid birthday: '{raw_bday}'. Please use format *YYYY-MM-DD* (e.g. 1995-10-25) or *DD/MM/YYYY* (e.g. 25/10/1995)."
            }

        # 3. State
        clean_state = self._normalize_state(raw_state)
        if not clean_state:
            clean_state = "MY-10"  # Default Selangor if unrecognized

        # 4. Gender
        clean_gender = self._normalize_gender(raw_gender)

        return {
            "valid": True,
            "data": {
                "fullname": clean_name,
                "birthday": clean_bday,
                "state": clean_state,
                "state_code": clean_state,
                "gender": clean_gender
            }
        }

    def _normalize_date(self, raw_date: str) -> Optional[str]:
        """Normalizes date to YYYY-MM-DD."""
        clean = re.sub(r"[^\d/\-]", "", str(raw_date or "").strip())
        clean = clean.replace("/", "-")
        parts = clean.split("-")
        if len(parts) == 3:
            # DD-MM-YYYY
            if len(parts[0]) <= 2 and len(parts[2]) == 4:
                try:
                    d, m, y = int(parts[0]), int(parts[1]), int(parts[2])
                    if 1 <= d <= 31 and 1 <= m <= 12 and 1900 <= y <= 2026:
                        return f"{y:04d}-{m:02d}-{d:02d}"
                except ValueError:
                    pass
            # YYYY-MM-DD
            elif len(parts[0]) == 4 and len(parts[1]) <= 2 and len(parts[2]) <= 2:
                try:
                    y, m, d = int(parts[0]), int(parts[1]), int(parts[2])
                    if 1 <= d <= 31 and 1 <= m <= 12 and 1900 <= y <= 2026:
                        return f"{y:04d}-{m:02d}-{d:02d}"
                except ValueError:
                    pass
        return None

    def _normalize_state(self, raw_state: str) -> Optional[str]:
        """Normalizes state string to MY-XX code."""
        text = str(raw_state or "").strip().lower()
        if text in MALAYSIA_STATES:
            return MALAYSIA_STATES[text]
        if text.upper() in STATE_CODE_TO_NAME:
            return text.upper()
        # Substring fuzzy match
        for k, v in MALAYSIA_STATES.items():
            if k in text:
                return v
        return None

    def _normalize_gender(self, raw_gender: str) -> str:
        norm = str(raw_gender or "").strip().lower()
        if norm in ("1", "male", "lelaki", "m", "man"):
            return "male"
        elif norm in ("2", "female", "perempuan", "wanita", "f", "woman"):
            return "female"
        return "male"

    # Profile Update Handler (Direct 1-shot edit)
    def parse_profile_update(self, user_input: str) -> Dict[str, Any]:
        """
        Parses direct profile update requests like:
          - "change name to Jimmy Tan"
          - "update state to Penang"
          - "Jimmy, Perak"
        """
        text = str(user_input or "").strip()

        # Check for locked fields first (Security protection)
        lower = text.lower()
        if any(w in lower for w in ["birthday", "birth date", "dob", "tarikh lahir"]):
            return {
                "valid": False,
                "is_locked": True,
                "field": "Birthday",
                "message": (
                    "🔒 For account security, your *Birthday* is protected and cannot be changed directly in chat.\n\n"
                    "📝 Please submit your official change request through our *Feedback Form*:\n"
                    "👉 https://oasis.member.app360.my/tabs/feedback"
                )
            }

        if any(w in lower for w in ["phone", "mobile", "nombor telefon", "contact"]):
            return {
                "valid": False,
                "is_locked": True,
                "field": "Mobile Number",
                "message": (
                    "🔒 For account security, your registered *Mobile Number* is protected and cannot be changed directly in chat.\n\n"
                    "📝 Please submit your official change request through our *Feedback Form*:\n"
                    "👉 https://oasis.member.app360.my/tabs/feedback"
                )
            }

        # Check for state update
        state_match = re.search(r"(?:state|negeri)\s*(?:to|ke|:)?\s*([a-zA-Z\s]+)", text, re.I)
        if state_match:
            candidate = state_match.group(1).strip()
            code = self._normalize_state(candidate)
            if code:
                return {"valid": True, "field": "state", "value": code, "display": STATE_CODE_TO_NAME.get(code, code)}

        # Check for name update
        name_match = re.search(r"(?:name|nama)\s*(?:to|ke|:)?\s*([a-zA-Z\s\.\'\-]+)", text, re.I)
        if name_match:
            candidate = name_match.group(1).strip()
            if len(candidate) >= 2:
                return {"valid": True, "field": "fullname", "value": candidate, "display": candidate}

        # Check comma format: "Jimmy Tan, Penang"
        if "," in text:
            parts = [p.strip() for p in text.split(",") if p.strip()]
            if len(parts) >= 2:
                name_cand = parts[0]
                state_cand = self._normalize_state(parts[1])
                res_data = {}
                if len(name_cand) >= 2:
                    res_data["fullname"] = name_cand
                if state_cand:
                    res_data["state"] = state_cand
                    res_data["state_code"] = state_cand
                if res_data:
                    return {"valid": True, "field": "multi", "data": res_data}

        # Direct state name given e.g. "Penang"
        direct_state = self._normalize_state(text)
        if direct_state:
            return {"valid": True, "field": "state", "value": direct_state, "display": STATE_CODE_TO_NAME.get(direct_state, direct_state)}

        # Default fallback to name if input looks like a person's name
        if len(text) >= 2 and not any(w in text.lower() for w in ["cancel", "help", "hello", "hi"]):
            return {"valid": True, "field": "fullname", "value": text, "display": text}

        return {
            "valid": False,
            "error": "Please specify what you would like to update. (e.g. *Change name to Jimmy Tan* or *Update state to Penang*)."
        }


# Global Singleton Instance
dynamic_form_engine = DynamicFormEngine()
