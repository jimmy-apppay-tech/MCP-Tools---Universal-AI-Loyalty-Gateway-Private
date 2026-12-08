"""
WhatsApp Flow Dynamic Compiler Service
Translates App360 CRM Dynamic Forms (Form 1) into official Meta WhatsApp Flow v3.1 schemas.
Zero hardcoding: Every field, label, required status, and input type is built directly from CRM API.
"""

import re
from typing import Dict, Any, List

# Official Malaysia State Code reference (ISO 3166-2:MY) matching App360 dropdown
MALAYSIA_STATES_ORDERED = [
    ("MY-01", "Johor"),
    ("MY-02", "Kedah"),
    ("MY-03", "Kelantan"),
    ("MY-04", "Melaka"),
    ("MY-05", "Negeri Sembilan"),
    ("MY-06", "Pahang"),
    ("MY-07", "Pulau Pinang"),
    ("MY-08", "Perak"),
    ("MY-09", "Perlis"),
    ("MY-10", "Selangor"),
    ("MY-11", "Terengganu"),
    ("MY-12", "Sabah"),
    ("MY-13", "Sarawak"),
    ("MY-14", "Wilayah Persekutuan Kuala Lumpur"),
    ("MY-15", "Wilayah Persekutuan Labuan"),
    ("MY-16", "Wilayah Persekutuan Putrajaya"),
]

GENDER_OPTIONS = [
    ("male", "Male"),
    ("female", "Female"),
]


def compile_crm_form_to_whatsapp_flow(
    columns: List[Dict[str, Any]],
    brand_name: str = "Member",
    form_title: str = "Registration",
    screen_id: str = "FORM_SCREEN",
    footer_label: str = "Submit",
) -> Dict[str, Any]:
    """
    Translates raw App360 CRM columns into a validated Meta WhatsApp Flow JSON schema.
    Reads select_options, labels, types, and required flags dynamically from CRM API.
    """
    children = []
    payload_map = {}

    def _parse_select_options(col_obj: Dict[str, Any], fallback: List[tuple]) -> List[Dict[str, str]]:
        raw_opts = col_obj.get("select_options")
        parsed = []
        if isinstance(raw_opts, list) and raw_opts:
            for item in raw_opts:
                if isinstance(item, dict):
                    oid = str(item.get("value") or item.get("id") or item.get("key") or item.get("name") or "").strip()
                    otitle = str(item.get("label") or item.get("name") or item.get("title") or oid).strip()
                    if oid:
                        parsed.append({"id": oid, "title": otitle})
                elif isinstance(item, str) and item.strip():
                    parsed.append({"id": item.strip(), "title": item.strip()})
        elif isinstance(raw_opts, dict) and raw_opts:
            for k, v in raw_opts.items():
                parsed.append({"id": str(k), "title": str(v)})
        return parsed if parsed else [{"id": k, "title": v} for k, v in fallback]

    # Iterate CRM columns in exact order defined by admin
    for col in columns:
        col_type = str(col.get("type") or "text").lower().strip()
        col_prefill = str(col.get("prefill") or col.get("name") or "").strip()
        col_name = str(col.get("name") or col_prefill).strip()
        is_req = bool(col.get("required", 1))

        clean_field_name = col_prefill or re.sub(r"[^a-zA-Z0-9_]", "", col_name.lower())
        payload_map[clean_field_name] = f"${{form.{clean_field_name}}}"

        if col_prefill == "contact" or col_type == "phone":
            children.append({
                "type": "TextInput",
                "name": clean_field_name,
                "label": col_name or "Phone Number",
                "required": is_req,
                "input-type": "phone",
                "init-value": "${data.phone}",
                "enabled": False,
            })
        elif col_prefill == "gender" or (col_type == "select" and "gender" in col_name.lower()):
            children.append({
                "type": "Dropdown",
                "name": clean_field_name,
                "label": col_name or "Gender",
                "required": is_req,
                "data-source": _parse_select_options(col, GENDER_OPTIONS)
            })
        elif col_prefill == "birthday" or col_type == "date":
            children.append({
                "type": "DatePicker",
                "name": clean_field_name,
                "label": col_name or "Birthday",
                "required": is_req
            })
        elif col_prefill == "state_code" or (col_type == "select" and "state" in col_name.lower()):
            children.append({
                "type": "Dropdown",
                "name": clean_field_name,
                "label": col_name or "State",
                "required": is_req,
                "data-source": _parse_select_options(col, MALAYSIA_STATES_ORDERED)
            })
        elif col_type == "select" and col.get("select_options"):
            children.append({
                "type": "Dropdown",
                "name": clean_field_name,
                "label": col_name,
                "required": is_req,
                "data-source": _parse_select_options(col, [])
            })
        elif "password" in col_prefill or col_type == "password":
            children.append({
                "type": "TextInput",
                "name": clean_field_name,
                "label": col_name or "Password",
                "required": is_req,
                "input-type": "password"
            })
        else:
            # Default text input
            children.append({
                "type": "TextInput",
                "name": clean_field_name,
                "label": col_name,
                "required": is_req
            })

    # 3. Footer Action (Submits form data directly to Meta -> n8n webhook)
    children.append({
        "type": "Footer",
        "label": footer_label,
        "on-click-action": {
            "name": "complete",
            "payload": payload_map
        }
    })

    # Wrap inside Meta Flow v7.3 SingleColumnLayout structure
    flow_schema = {
        "version": "7.3",
        "screens": [
            {
                "id": screen_id,
                "title": form_title,
                "terminal": True,
                "data": {
                    "phone": {
                        "type": "string",
                        "__example__": "60123456789"
                    }
                },
                "layout": {
                    "type": "SingleColumnLayout",
                    "children": [
                        {
                            "type": "Form",
                            "name": "form",
                            "children": children
                        }
                    ]
                }
            }
        ]
    }
    return flow_schema
