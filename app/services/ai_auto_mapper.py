"""
AI Auto-Configurator for Universal Loyalty Gateway.
Allows any user to generate a fully functional CRM YAML configuration
by providing a Swagger/OpenAPI spec URL, JSON file, or sample cURL commands.
"""

import os
import sys
import json
import yaml
import httpx
from typing import Dict, Any, Optional
from openai import OpenAI
from app.core.config import settings

AI_SYSTEM_PROMPT = """
You are an Enterprise API Architect. Your task is to inspect an external CRM API specification (Swagger, OpenAPI JSON, or cURL list) and generate a standard 'crm_config.yaml' for the Universal Loyalty MCP Gateway.

The YAML MUST follow this exact schema:

provider:
  name: "<Provider Name>"
  description: "<Brief Description>"
  base_url: "<Base API URL>"
  auth:
    type: "header" | "bearer" | "basic"
    header_name: "apikey" | "Authorization" | "X-API-KEY"
    token_env: "CRM_API_KEY"
    default_token: "<default or placeholder>"

endpoints:
  member_profile:
    method: "GET"
    path: "/..."
    response_mapping:
      user_id: "<path.to.id>"
      fullname: "<path.to.name>"
      contact: "<path.to.phone>"
      email: "<path.to.email>"
      point_balance: "<path.to.points>"
      referral_code: "<path.to.referral>"
      registered_date: "<path.to.created_at>"
      card_expiry: "<path.to.expiry>"
      qr_code: "<path.to.qr>"
      tier_name: "<path.to.tier>"

  member_card:
    method: "GET"
    path: "/..."
    response_mapping:
      cards: "<path.to.cards_array>"

  point_history:
    method: "GET"
    path: "/..."
    response_mapping:
      records: "<path.to.points_array>"

  spend_history:
    method: "GET"
    path: "/..."
    response_mapping:
      records: "<path.to.transactions_array>"

  user_vouchers:
    method: "GET"
    path: "/..."
    response_mapping:
      records: "<path.to.vouchers_array>"

  campaign_details:
    method: "GET"
    path: "/..."
    response_mapping:
      campaign: "<path.to.campaign_object>"

  promotions:
    method: "GET"
    path: "/..."
    response_mapping:
      records: "<path.to.promo_array>"

  banners:
    method: "GET"
    path: "/..."
    response_mapping:
      records: "<path.to.banners_array>"

  faq_and_info:
    method: "GET"
    path: "/..."
    response_mapping:
      records: "<path.to.faq_array>"

  tiers:
    method: "GET"
    path: "/..."
    response_mapping:
      records: "<path.to.tiers_array>"

  stamp_card:
    method: "GET"
    path: "/..."
    response_mapping:
      records: "<path.to.stamps_array>"

  outlets:
    method: "GET"
    path: "/..."
    response_mapping:
      records: "<path.to.outlets_array>"

  dynamic_form:
    method: "GET"
    path: "/..."
    response_mapping:
      title: "<path.to.form_title>"
      columns: "<path.to.form_fields_array>"

  register_member:
    method: "POST"
    path: "/..."

  update_member:
    method: "POST"
    path: "/..."

  topup_wallet:
    method: "POST"
    path: "/..."

Only output valid, raw YAML. Do not wrap in markdown quotes if possible, or use standard ```yaml fences.
"""

def generate_crm_yaml(spec_text: str, output_path: str = "config/crm/generated_crm.yaml") -> str:
    """Use AI to auto-generate the CRM adapter YAML from docs/specs."""
    api_key = settings.OPENAI_API_KEY or os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("[ERROR] OPENAI_API_KEY is required to run the AI Auto-Configurator.")
        return ""

    client = OpenAI(api_key=api_key)
    print("[AI Auto-Config] Analyzing API spec and mapping to 8 Universal MCP Tools...")
    
    response = client.chat.completions.create(
        model="gpt-4o",
        temperature=0.1,
        messages=[
            {"role": "system", "content": AI_SYSTEM_PROMPT},
            {"role": "user", "content": f"Please generate the crm_config.yaml for this CRM API spec:\n\n{spec_text[:12000]}"}
        ]
    )

    raw_yaml = response.choices[0].message.content.strip()
    if raw_yaml.startswith("```"):
        raw_yaml = raw_yaml.split("\n", 1)[1]
    if raw_yaml.endswith("```"):
        raw_yaml = raw_yaml.rsplit("\n", 1)[0]
    raw_yaml = raw_yaml.strip()

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(raw_yaml)

    print(f"[SUCCESS] Config file successfully created at: {output_path}")
    return output_path

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python -m app.services.ai_auto_mapper <path_to_swagger_or_curl.txt> [output_yaml_path]")
        sys.exit(1)
        
    input_file = sys.argv[1]
    out_file = sys.argv[2] if len(sys.argv) > 2 else "config/crm/custom_crm.yaml"
    
    with open(input_file, "r", encoding="utf-8") as f:
        content = f.read()
        
    generate_crm_yaml(content, out_file)
