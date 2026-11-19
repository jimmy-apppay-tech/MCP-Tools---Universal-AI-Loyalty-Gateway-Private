"""
Domain Module: Conversational Dynamic Forms
Manages multi-step conversational input flows for:
  - Member Registration
  - Profile Editing
  - Approach B interruption resumption
"""

from typing import Dict, Any, Optional
from app.services.dynamic_form_engine import dynamic_form_engine
import app.mcp.domains.account_lifecycle as account_lifecycle

SCHEMA = {
    "name": "form_handle_conversation",
    "description": (
        "Process step-by-step chat form sessions for Member Registration and Profile Updates. "
        "Tracks conversation steps, validates inputs, and supports Approach B interruption handling."
    ),
    "inputSchema": {
        "type": "object",
        "properties": {
            "user_phone": {
                "type": "string",
                "description": "User mobile phone number (e.g. 601130516004)"
            },
            "form_type": {
                "type": "string",
                "enum": ["register", "edit_profile"],
                "description": "Type of form: 'register' or 'edit_profile'"
            },
            "user_input": {
                "type": "string",
                "description": "User message or response to the current form step"
            },
            "action": {
                "type": "string",
                "enum": ["start", "next_step", "status", "cancel"],
                "default": "next_step",
                "description": "Action to perform on the form session"
            },
            "is_interrupted": {
                "type": "boolean",
                "default": False,
                "description": "Set to True if user asked an unrelated question (Approach B)"
            }
        },
        "required": ["user_phone"]
    }
}

async def execute(
    user_phone: str,
    form_type: Optional[str] = None,
    user_input: Optional[str] = None,
    action: str = "next_step",
    is_interrupted: bool = False,
    **kwargs
) -> Dict[str, Any]:
    if not user_phone:
        return {"status": "error", "message": "user_phone is required."}

    if action == "start":
        if not form_type:
            return {"status": "error", "message": "form_type is required to start a session."}
        return dynamic_form_engine.start_session(user_phone, form_type)

    elif action == "cancel":
        dynamic_form_engine.clear_session(user_phone)
        return {"status": "cancelled", "message": "Session cancelled successfully."}

    elif action == "status":
        session = dynamic_form_engine.get_active_session(user_phone)
        if not session:
            return {"status": "no_active_session"}
        return {"status": "in_progress", "session": session}

    # Default: next_step
    result = dynamic_form_engine.process_step(
        user_phone=user_phone,
        user_input=user_input or "",
        is_interrupted=is_interrupted
    )

    # If the form is ready to submit, dispatch directly to account_lifecycle
    if result.get("status") == "ready_to_submit":
        form_kind = result.get("form_type")
        collected_data = result.get("data", {})

        if form_kind == "register":
            collected_data["contact"] = user_phone
            sub_res = await account_lifecycle.execute(action="register", user_id=user_phone, data=collected_data)
            return {
                "status": "submitted",
                "form_type": form_kind,
                "crm_result": sub_res,
                "message": sub_res.get("message") or "Registration submitted successfully!"
            }
        elif form_kind == "edit_profile":
            sub_res = await account_lifecycle.execute(action="update_profile", user_id=user_phone, data=collected_data)
            return {
                "status": "submitted",
                "form_type": form_kind,
                "crm_result": sub_res,
                "message": sub_res.get("message") or "Profile updated successfully!"
            }

    return result
