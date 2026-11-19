"""
Domain Module: Conversational Dynamic Forms
Handles single-reply all-in-one form input and direct profile edits.
"""

from typing import Dict, Any, Optional
from app.services.dynamic_form_engine import dynamic_form_engine
import app.mcp.domains.account_lifecycle as account_lifecycle

SCHEMA = {
    "name": "form_handle_conversation",
    "description": (
        "Process all-in-one chat form submissions for Member Registration and Profile Updates. "
        "Allows users to reply in a single shot with comma-separated values (e.g. 'Jimmy, 1995-10-25, Selangor, Male')."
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
                "description": "User's single-reply message text (e.g. 'Jimmy Tan, 1995-10-25, Selangor, Male')"
            },
            "action": {
                "type": "string",
                "enum": ["get_template", "submit"],
                "default": "submit",
                "description": "Action: 'get_template' to show required fields, or 'submit' to parse and save"
            }
        },
        "required": ["user_phone"]
    }
}

async def execute(
    user_phone: str,
    form_type: str = "register",
    user_input: Optional[str] = None,
    action: str = "submit",
    **kwargs
) -> Dict[str, Any]:
    if not user_phone:
        return {"status": "error", "message": "user_phone is required."}

    # Action 1: Get single-reply template prompt
    if action == "get_template":
        if form_type == "register":
            return {
                "status": "template",
                "form_type": "register",
                "prompt": dynamic_form_engine.get_registration_prompt()
            }
        elif form_type == "edit_profile":
            return {
                "status": "template",
                "form_type": "edit_profile",
                "prompt": (
                    "👤 *Edit Profile*\n\n"
                    "You can update your profile in 1 message! Reply with:\n"
                    "• `Change name to <Your Name>`\n"
                    "• `Update state to <Your State>` (e.g. Selangor, KL, Penang)\n\n"
                    "_(Note: Mobile number and birthday are locked for account security)._"
                )
            }

    # Action 2: Parse and submit single-reply input
    if form_type == "register":
        parsed = dynamic_form_engine.parse_registration_input(user_input or "")
        if not parsed["valid"]:
            return {
                "status": "validation_error",
                "message": parsed["error"]
            }

        payload = parsed["data"]
        payload["contact"] = user_phone
        crm_res = await account_lifecycle.execute(action="register", user_id=user_phone, data=payload)
        return {
            "status": "submitted" if crm_res.get("status") == "success" else "error",
            "form_type": "register",
            "crm_result": crm_res,
            "message": crm_res.get("message") or "Registration submitted successfully!"
        }

    elif form_type == "edit_profile":
        parsed = dynamic_form_engine.parse_profile_update(user_input or "")
        if not parsed["valid"]:
            if parsed.get("is_locked"):
                return {"status": "locked_field", "message": parsed["message"]}
            return {"status": "validation_error", "message": parsed.get("error")}

        # Build update payload
        update_data = {}
        if parsed.get("field") == "multi":
            update_data = parsed["data"]
        else:
            update_data[parsed["field"]] = parsed["value"]

        crm_res = await account_lifecycle.execute(action="update_profile", user_id=user_phone, data=update_data)
        return {
            "status": "submitted" if crm_res.get("status") == "success" else "error",
            "form_type": "edit_profile",
            "crm_result": crm_res,
            "message": crm_res.get("message") or "Profile updated successfully!"
        }

    return {"status": "error", "message": f"Unsupported form_type '{form_type}'."}
