# Universal CRM Gateway CLI & Release Guide

This MCP Loyalty Gateway is designed to work out-of-the-box with **any CRM system** (Oasis App360, Salesforce, Shopify, custom REST APIs) using **Declarative YAML Profiles + AI Auto-Generation**.

---

## 🚀 How Any User Connects Their CRM

Users have two ways to connect their CRM:

### Option 1: AI Auto-Generate from Swagger / Docs / cURL (Recommended)
Users simply pass their CRM's Swagger JSON, API documentation, or cURL list to the AI Auto-Mapper:

```bash
# Provide Swagger or cURL text file
python -m app.services.ai_auto_mapper my_crm_docs.txt config/crm/my_company.yaml
```

The AI automatically inspects the endpoints, matches them to the **8 Universal MCP Tools**, and outputs a production-ready `config/crm/my_company.yaml`.

---

### Option 2: Copy the Template YAML
Users duplicate `config/crm/template.yaml` and fill in their base URL, authentication type, and endpoint paths:

```bash
cp config/crm/template.yaml config/crm/my_crm.yaml
```

Sample configuration snippet:
```yaml
provider:
  name: "Shopify / Custom Loyalty"
  base_url: "https://api.mybrand.com/v1"
  auth:
    type: "bearer" # options: header, bearer, basic
    token_env: "CRM_API_KEY"

endpoints:
  member_profile:
    method: "GET"
    path: "/customers/{user_id}"
    response_mapping:
      fullname: "data.name"
      point_balance: "data.points"
      tier_name: "data.tier"
```

---

## 🔄 Switching Active CRM

To switch the entire gateway to the new CRM, simply update `.env`:

```env
CRM_CONFIG_PATH=config/crm/my_company.yaml
CRM_API_KEY=your_crm_secret_token
```

Restart the gateway:
```bash
python -m uvicorn app.main:app --port 8000
```

All 8 MCP Tools, n8n workflows, and chat assistants immediately route through the new CRM with **zero Python code modifications**!
