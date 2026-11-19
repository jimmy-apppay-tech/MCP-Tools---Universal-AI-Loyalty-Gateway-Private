"""
Dynamic Conversational Form Engine (Centralized Form Handler)
Handles step-by-step chat form sessions for:
  - Direct Member Registration
  - Profile Updates
  - Future Dynamic CRM Forms

Features:
  - Declarative form steps and validation (dates, phone numbers, state normalization).
  - Context preservation & Approach B (answers non-form interruptions without losing form state).
  - Zero hardcoding of obsolete forms (e.g. Form 113 removed).
  - Plugs directly into Universal CRM Driver & Account Lifecycle handlers.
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

FORM_SCHEMAS: Dict[str, Dict[str, Any]] = {
    "register": {
        "form_type": "register",
        "title": "Member Registration",
        "steps": [
            {
                "field": "fullname",
                "label": "Full Name",
                "prompt": "Welcome to our loyalty rewards! 🎉\n\nPlease reply with your *Full Name* (as in IC/Passport) to begin registration:",
                "type": "text",
                "required": True,
                "min_length": 2
            },
            {
                "field": "birthday",
                "label": "Birthday",
                "prompt": "Great to meet you, {fullname}! 🎂\n\nWhen is your birthday? (e.g. *YYYY-MM-DD* or *DD/MM/YYYY*)\n_This ensures you receive your exclusive birthday rewards!_",
                "type": "date",
                "required": True
            },
            {
                "field": "state",
                "label": "Home State",
                "prompt": "Which state do you currently reside in? (e.g. *Selangor*, *Kuala Lumpur*, *Penang*, *Johor*):",
                "type": "state",
                "required": True
            },
            {
                "field": "gender",
                "label": "Gender",
                "prompt": "Almost done! What is your gender?\n• Reply *1* for Male\n• Reply *2* for Female",
                "type": "gender",
                "required": False,
                "default": "other"
            }
        ]
    },
    "edit_profile": {
        "form_type": "edit_profile",
        "title": "Edit Profile",
        "steps": [
            {
                "field": "target_field",
                "label": "Select Field",
                "prompt": "Which detail would you like to update?\n• Reply *1* for Full Name\n• Reply *2* for State / Region\n\n_(Note: For account security, Mobile Number and Birthday cannot be edited directly in chat)._",
                "type": "choice",
                "options": {
                    "1": "fullname",
                    "fullname": "fullname",
                    "name": "fullname",
                    "2": "state",
                    "state": "state",
                    "region": "state"
                },
                "required": True
            },
            {
                "field": "new_value",
                "label": "New Value",
                "prompt": "Please enter your updated {selected_field_name}:",
                "type": "dynamic",
                "required": True
            }
        ]
    }
}


class DynamicFormEngine:
    """Manages chat form sessions, step tracking, validation, and submission."""

    def __init__(self):
        self.session_ttl_seconds = 900  # 15 minutes

    def _session_key(self, user_phone: str) -> str:
        clean = re.sub(r"[^\d]", "", str(user_phone or ""))
        return f"form_session:{clean}"

    def get_active_session(self, user_phone: str) -> Optional[Dict[str, Any]]:
        """Retrieve the active form session for this user, if any."""
        key = self._session_key(user_phone)
        session = cache_manager.get(key)
        return session if isinstance(session, dict) else None

    def clear_session(self, user_phone: str) -> None:
        """Clear form session on completion or cancellation."""
        key = self._session_key(user_phone)
        cache_manager.delete(key)

    def start_session(self, user_phone: str, form_type: str, initial_data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Start a new form session and return the first prompt."""
        schema = FORM_SCHEMAS.get(form_type)
        if not schema:
            return {
                "status": "error",
                "message": f"Unknown form type '{form_type}'."
            }

        session = {
            "form_type": form_type,
            "current_step": 0,
            "data": initial_data or {},
            "started_at": int(time.time()),
            "last_active": int(time.time())
        }

        first_step = schema["steps"][0]
        prompt = self._format_prompt(first_step["prompt"], session["data"])

        cache_manager.set(self._session_key(user_phone), session, ttl_seconds=self.session_ttl_seconds)

        return {
            "status": "in_progress",
            "form_type": form_type,
            "step_index": 0,
            "field": first_step["field"],
            "prompt": prompt,
            "resumption_note": None
        }

    def process_step(
        self,
        user_phone: str,
        user_input: str,
        is_interrupted: bool = False
    ) -> Dict[str, Any]:
        """
        Process user input against the current step in the active session.
        If is_interrupted=True (Approach B), keeps current step and generates a resumption note.
        """
        session = self.get_active_session(user_phone)
        if not session:
            return {"status": "no_active_session"}

        form_type = session.get("form_type")
        schema = FORM_SCHEMAS.get(form_type)
        if not schema:
            self.clear_session(user_phone)
            return {"status": "no_active_session"}

        steps = schema["steps"]
        step_idx = session.get("current_step", 0)

        # Handle cancellation request
        norm_input = str(user_input or "").strip().lower()
        if norm_input in ("cancel", "batal", "exit", "quit"):
            self.clear_session(user_phone)
            return {
                "status": "cancelled",
                "message": f"Your {schema['title']} session has been cancelled. Let me know whenever you'd like to try again! 😊"
            }

        # Approach B: If another intent interrupted, hold state and provide resumption note
        if is_interrupted:
            session["last_active"] = int(time.time())
            cache_manager.set(self._session_key(user_phone), session, ttl_seconds=self.session_ttl_seconds)
            current_step_cfg = steps[step_idx]
            return {
                "status": "interrupted",
                "form_type": form_type,
                "step_index": step_idx,
                "resumption_note": f"📝 _(When you're ready to continue your {schema['title']}, please answer: {current_step_cfg['label']}, or reply *CANCEL* to exit.)_"
            }

        if step_idx >= len(steps):
            return {"status": "completed", "data": session.get("data", {})}

        current_step_cfg = steps[step_idx]
        field_name = current_step_cfg["field"]
        field_type = current_step_cfg.get("type", "text")

        # Validate & parse input
        val_result = self._validate_and_normalize(field_type, user_input, current_step_cfg, session.get("data", {}))
        if not val_result["valid"]:
            return {
                "status": "validation_error",
                "form_type": form_type,
                "step_index": step_idx,
                "field": field_name,
                "error_message": val_result["error"],
                "prompt": f"{val_result['error']}\n\n" + self._format_prompt(current_step_cfg["prompt"], session["data"])
            }

        # Store validated answer
        if field_name == "target_field":
            session["data"]["selected_field"] = val_result["value"]
            session["data"]["selected_field_name"] = "Full Name" if val_result["value"] == "fullname" else "State"
        elif field_name == "new_value":
            selected = session["data"].get("selected_field", "fullname")
            session["data"][selected] = val_result["value"]
        else:
            session["data"][field_name] = val_result["value"]

        # Advance step
        next_step_idx = step_idx + 1
        session["current_step"] = next_step_idx
        session["last_active"] = int(time.time())

        # Check if form is now complete
        if next_step_idx >= len(steps):
            final_data = dict(session.get("data", {}))
            self.clear_session(user_phone)
            return {
                "status": "ready_to_submit",
                "form_type": form_type,
                "data": final_data,
                "message": f"Thank you! Your {schema['title']} details have been collected."
            }

        # Continue to next step
        next_step_cfg = steps[next_step_idx]
        next_prompt = self._format_prompt(next_step_cfg["prompt"], session["data"])
        cache_manager.set(self._session_key(user_phone), session, ttl_seconds=self.session_ttl_seconds)

        return {
            "status": "in_progress",
            "form_type": form_type,
            "step_index": next_step_idx,
            "field": next_step_cfg["field"],
            "prompt": next_prompt
        }

    def _validate_and_normalize(
        self,
        field_type: str,
        raw_val: str,
        cfg: Dict[str, Any],
        session_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Validate raw text input based on declared field type."""
        text = str(raw_val or "").strip()
        if not text:
            return {"valid": False, "error": "This field cannot be empty. Please provide a valid value."}

        if field_type == "text":
            min_len = cfg.get("min_length", 1)
            if len(text) < min_len:
                return {"valid": False, "error": f"Please enter at least {min_len} characters."}
            return {"valid": True, "value": text}

        elif field_type == "choice":
            options = cfg.get("options", {})
            norm = text.lower()
            if norm in options:
                return {"valid": True, "value": options[norm]}
            return {
                "valid": False,
                "error": "Invalid selection. Please reply *1* for Full Name or *2* for State."
            }

        elif field_type == "date":
            # Normalize DD/MM/YYYY or YYYY-MM-DD
            clean = text.replace("/", "-").strip()
            parts = clean.split("-")
            if len(parts) == 3:
                # DD-MM-YYYY
                if len(parts[0]) <= 2 and len(parts[2]) == 4:
                    try:
                        d, m, y = int(parts[0]), int(parts[1]), int(parts[2])
                        if 1 <= d <= 31 and 1 <= m <= 12 and 1900 <= y <= 2026:
                            return {"valid": True, "value": f"{y:04d}-{m:02d}-{d:02d}"}
                    except ValueError:
                        pass
                # YYYY-MM-DD
                elif len(parts[0]) == 4 and len(parts[1]) <= 2 and len(parts[2]) <= 2:
                    try:
                        y, m, d = int(parts[0]), int(parts[1]), int(parts[2])
                        if 1 <= d <= 31 and 1 <= m <= 12 and 1900 <= y <= 2026:
                            return {"valid": True, "value": f"{y:04d}-{m:02d}-{d:02d}"}
                    except ValueError:
                        pass
            return {
                "valid": False,
                "error": "Invalid date format. Please enter your birthday in *YYYY-MM-DD* (e.g. 1995-08-20) or *DD/MM/YYYY* (e.g. 20/08/1995)."
            }

        elif field_type == "state":
            code = MALAYSIA_STATES.get(text.lower())
            if code:
                return {"valid": True, "value": code, "state_name": STATE_CODE_TO_NAME.get(code, text)}
            # If already provided as valid MY-xx
            if text.upper() in STATE_CODE_TO_NAME:
                return {"valid": True, "value": text.upper(), "state_name": STATE_CODE_TO_NAME.get(text.upper())}
            return {
                "valid": False,
                "error": "State not recognized. Please reply with a valid Malaysian state (e.g. *Selangor*, *Kuala Lumpur*, *Penang*, *Perak*, *Johor*)."
            }

        elif field_type == "gender":
            norm = text.lower()
            if norm in ("1", "male", "lelaki", "m", "man"):
                return {"valid": True, "value": "male"}
            elif norm in ("2", "female", "perempuan", "wanita", "f", "woman"):
                return {"valid": True, "value": "female"}
            return {"valid": True, "value": "other"}

        elif field_type == "dynamic":
            selected = session_data.get("selected_field", "fullname")
            if selected == "fullname":
                if len(text) < 2:
                    return {"valid": False, "error": "Full name must be at least 2 characters."}
                return {"valid": True, "value": text}
            elif selected == "state":
                code = MALAYSIA_STATES.get(text.lower())
                if code:
                    return {"valid": True, "value": code}
                if text.upper() in STATE_CODE_TO_NAME:
                    return {"valid": True, "value": text.upper()}
                return {
                    "valid": False,
                    "error": "State not recognized. Please reply with a Malaysian state (e.g. *Selangor*, *Kuala Lumpur*, *Penang*)."
                }
            return {"valid": True, "value": text}

        return {"valid": True, "value": text}

    def _format_prompt(self, template: str, data: Dict[str, Any]) -> str:
        """Inject current data placeholders into prompt template."""
        res = template
        for k, v in data.items():
            placeholder = "{" + k + "}"
            if placeholder in res:
                res = res.replace(placeholder, str(v))
        return res


# Global Singleton Instance
dynamic_form_engine = DynamicFormEngine()
