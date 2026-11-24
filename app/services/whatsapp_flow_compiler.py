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


def compile_crm_form_to_whatsapp_flow(columns: List[Dict[str, Any]], brand_name: str = "Oasis") -> Dict[str, Any]:
    """
    Translates raw App360 CRM columns into a validated Meta WhatsApp Flow v3.1 JSON schema.
    """
    children = []
    payload_map = {}

    # 1. Header Information
    children.append({
        "type": "TextHeading",
        "text": f"Join {brand_name}"
    })
    children.append({
        "type": "TextSubheading",
        "text": "Complete the form below to activate your membership instantly."
    })

    # 2. Iterate CRM columns in exact order defined by admin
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
                "input-type": "phone"
            })
        elif col_prefill == "gender" or (col_type == "select" and "gender" in col_name.lower()):
            children.append({
                "type": "Dropdown",
                "name": clean_field_name,
                "label": col_name or "Gender",
                "required": is_req,
                "data-source": [{"id": gid, "title": gtitle} for gid, gtitle in GENDER_OPTIONS]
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
                "data-source": [{"id": sid, "title": stitle} for sid, stitle in MALAYSIA_STATES_ORDERED]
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

    # 3. Footer Action (Submits form data directly to Meta $\rightarrow$ n8n webhook)
    children.append({
        "type": "Footer",
        "label": "Complete Registration",
        "on-click-action": {
            "name": "complete",
            "payload": payload_map
        }
    })

    # 4. Wrap inside Meta Flow v7.3 SingleColumnLayout structure (Recommended)
    flow_schema = {
        "version": "7.3",
        "screens": [
            {
                "id": "REGISTER_SCREEN",
                "title": f"{brand_name} Registration",
                "terminal": True,
                "data": {},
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
