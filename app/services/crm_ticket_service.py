import os
import hashlib
import time
import random
import httpx
import json

def generate_crm_token(path, api_key):
    me = int(time.time() + 14400)
    hex_time = format(me, 'x')
    de = format(random.randint(0, 0xFFFFFFFF), 'x')
    
    ne = hashlib.sha1((de + api_key).encode('utf-8')).hexdigest()
    He = hashlib.sha1((path + api_key).encode('utf-8')).hexdigest()
    token_middle = hashlib.sha256((He + ne + hex_time + api_key).encode('utf-8')).hexdigest()
    return ne + token_middle + hex_time

def submit_support_ticket(phone, topic_id, message_text, email="", attachment_url=None):
    api_key = os.getenv("API_INT_KEY") or os.getenv("CRM_MOBILE_API_KEY") or os.getenv("CRM_API_KEY", "")
    license_key = api_key
    path = "user/form/submit/113"
    token = generate_crm_token(path, api_key)

    headers = {
        "Content-Type": "application/json",
        "license_key": license_key,
        "apikey": token,
        "token": token,
        "platform": "android",
        "App-Version": "4.4.23",
        "User-Agent": "Mozilla/5.0"
    }

    # If attachment is provided, safely embed it into the message text rather than submitting column 6364.
    # Note: CRM Form #113 summary table template has a fixed array offset that throws
    # "Undefined offset: 6364" in summaryV2.blade.php if 6364 is submitted via API.
    full_message = str(message_text or "").strip()
    if attachment_url:
        full_message += f"\n\n[Attachment / Photo]: {attachment_url}"

    params = [
        ("column_ids[]", "6360"),
        ("values[]", str(phone)),
        ("column_ids[]", "6361"),
        ("values[]", str(email)),
        ("column_ids[]", "6362"),
        ("values[]", str(topic_id)),
        ("column_ids[]", "6363"),
        ("values[]", full_message)
    ]

    url = f"https://oasis.crm.app360.my/{path}"
    with httpx.Client(timeout=15.0) as client:
        r = client.get(url, headers=headers, params=params)
        return r.json()

# Test call removed to prevent import side effects

def verify_member_password_with_secret(mobile: str, password: str):
    api_key = os.getenv("API_INT_KEY") or os.getenv("CRM_MOBILE_API_KEY") or os.getenv("CRM_API_KEY", "")
    license_key = api_key
    path = "user/login/mobile"
    token = generate_crm_token(path, api_key)

    headers = {
        "Content-Type": "application/json",
        "license_key": license_key,
        "apikey": token,
        "token": token,
        "platform": "android",
        "App-Version": "4.4.23",
        "User-Agent": "Mozilla/5.0"
    }

    url = f"https://oasis.crm.app360.my/{path}"
    clean_m = str(mobile).replace("+", "").replace("-", "").replace(" ", "").strip()
    if clean_m.startswith("0"):
        clean_m = "60" + clean_m[1:]

    payload = {
        "mobile": clean_m,
        "password": str(password).strip()
    }

    try:
        with httpx.Client(timeout=10.0) as client:
            r = client.post(url, headers=headers, json=payload)
            data = r.json()
            if str(data.get("code")) == "000" and "user" in data:
                u = data.get("user") if isinstance(data.get("user"), dict) else {}
                sec = str(data.get("secret") or u.get("secret") or "")
                return True, sec
            return False, ""
    except Exception:
        return False, ""


def verify_member_password(mobile: str, password: str) -> bool:
    ok, _ = verify_member_password_with_secret(mobile, password)
    return ok
