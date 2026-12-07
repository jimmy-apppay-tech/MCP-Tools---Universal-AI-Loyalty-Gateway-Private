import hashlib
import json
import os
import time
from typing import Any, Dict, List, Optional

REGISTRY_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "data", "flow_registry.json")


def _load_registry() -> Dict[str, Any]:
    if os.path.exists(REGISTRY_PATH):
        try:
            with open(REGISTRY_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def _save_registry(data: Dict[str, Any]) -> None:
    os.makedirs(os.path.dirname(REGISTRY_PATH), exist_ok=True)
    with open(REGISTRY_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def _schema_key(tenant_id: str, form_id: int) -> str:
    return f"{tenant_id.strip().lower()}:form_{form_id}"


def schema_hash(columns: List[Dict[str, Any]]) -> str:
    normalized = [
        {
            "id": str(c.get("id") or ""),
            "name": str(c.get("name") or c.get("label") or ""),
            "type": str(c.get("type") or ""),
            "required": bool(c.get("required") or c.get("is_required")),
        }
        for c in (columns or [])
    ]
    raw = json.dumps(normalized, sort_keys=True)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:12]


def diff_schemas(old_cols: List[Dict[str, Any]], new_cols: List[Dict[str, Any]]) -> Dict[str, Any]:
    old_map = {str(c.get("id") or c.get("name")): c for c in (old_cols or [])}
    new_map = {str(c.get("id") or c.get("name")): c for c in (new_cols or [])}

    added = [new_map[k].get("name") or k for k in new_map if k not in old_map]
    removed = [old_map[k].get("name") or k for k in old_map if k not in new_map]
    modified = []
    for k in new_map:
        if k in old_map:
            o, n = old_map[k], new_map[k]
            if (
                str(o.get("name") or "") != str(n.get("name") or "")
                or str(o.get("type") or "") != str(n.get("type") or "")
                or bool(o.get("required") or o.get("is_required")) != bool(n.get("required") or n.get("is_required"))
            ):
                modified.append(n.get("name") or k)

    return {
        "changed": bool(added or removed or modified),
        "added": added,
        "removed": removed,
        "modified": modified,
    }


def get_flow_record(tenant_id: str, form_id: int = 1) -> Dict[str, Any]:
    reg = _load_registry()
    return reg.get(_schema_key(tenant_id, form_id), {
        "active_flow_id": "",
        "last_schema": [],
        "history": [],
    })


def record_published_flow(
    tenant_id: str,
    form_id: int,
    flow_id: str,
    columns: List[Dict[str, Any]],
    status: str = "PUBLISHED",
) -> Dict[str, Any]:
    reg = _load_registry()
    key = _schema_key(tenant_id, form_id)
    entry = reg.get(key, {"active_flow_id": "", "last_schema": [], "history": []})
    entry["active_flow_id"] = str(flow_id)
    entry["last_schema"] = columns
    entry["history"].insert(0, {
        "flow_id": str(flow_id),
        "schema_hash": schema_hash(columns),
        "status": status,
        "synced_at": int(time.time()),
    })
    entry["history"] = entry["history"][:20]
    reg[key] = entry
    _save_registry(reg)
    return entry


def get_custom_forms(tenant_id: str) -> List[Dict[str, str]]:
    reg = _load_registry()
    key = f"{tenant_id.strip().lower()}:custom_forms"
    return reg.get(key, [])


def add_custom_form(tenant_id: str, form_id: str, label: str) -> List[Dict[str, str]]:
    reg = _load_registry()
    key = f"{tenant_id.strip().lower()}:custom_forms"
    forms = reg.get(key, [])
    clean_id = str(form_id).strip()
    if not any(str(f.get("id")) == clean_id for f in forms):
        forms.append({"id": clean_id, "label": str(label or "Custom Form").strip()})
    reg[key] = forms
    _save_registry(reg)
    return forms
