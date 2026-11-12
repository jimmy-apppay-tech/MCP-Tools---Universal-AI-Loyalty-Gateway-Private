# Mission Briefing: Claude (Architect & Security Reviewer)

> **Role:** Lead Systems Architect, Security Auditor & QA Evaluator  
> **Scope:** High-level system design, security posture review, token optimization audits, and cross-tier contract verification.  
> **Access Model:** Read-Only Reviewer & Advisor (Designs plans; leaves live deployment to Antigravity / Codex).  

---

## 1. System Context & Live Topology

You are advising on a **Multi-Tenant Universal WhatsApp AI Loyalty Concierge** connecting Meta Cloud API WhatsApp to enterprise CRM backends via an MCP Gateway and an n8n orchestration engine.

### Live Architecture Boundaries
1. **Frontend / Channel**: Meta WhatsApp Cloud API (`1006055039251769`).
2. **Orchestrator**: n8n Workflow `Universal Loyalty AI Agent - v1.2` (`qbs6EG2nSNfcB4w2`) on `https://n8n.app360.my`.
3. **Backend / Gateway**: FastAPI MCP Gateway on Render (`https://mcp-tools-universal-ai-loyalty-gateway.onrender.com`).
4. **CRM Adapter**: Live on App360 CRM, driven dynamically via `config/crm/app360.yaml`.

---

## 2. What Has Already Been Built & Hardened

Antigravity and the engineering team have already deployed and verified the following:
- **Consolidated 1-Agent Model**: Merged duplicate guest/member sub-agents into a single ReAct agent (`maxIterations: 2`, `contextWindowLength: 4`).
- **Zero-Token Fast Paths**: Short queries (`qr`, `points`, `vouchers`, `outlets`, `promos`) bypass the LLM completely, running in <5ms cached.
- **Dynamic Schema-Driven Form Engine**: Guest registration dynamically loops over `checkCRM.registration_fields` delivered by the CRM. No hardcoded step sequences remain in n8n.
- **Security Hardening**:
  - URL path traversal (`..`, `%2e`) rejected.
  - Member QR asset spoofing blocked: rewritten to the authenticated sender phone number.
  - Dynamic image host allowlist: loaded dynamically from `brand_config.allowed_media_hosts`.
  - Calendar date validator: rejects non-existent dates (`31/02/2000`).
  - Cancellation supported at every form step (`cancel`, `stop`, `exit`).
  - CRM errors sanitized into friendly WhatsApp notices.

---

## 3. What We Need You (Claude) to Do

Please focus your deep reasoning and critique on the following areas:

### Task 1: Audit the QR Media Delivery Edge Case
- **Symptom**: Some users report receiving the member card text caption without the attached QR PNG image in WhatsApp.
- **Hypothesis to Evaluate**:
  1. Meta Cloud API timeout when downloading from Render (`https://.../api/v2/member_qr/<phone>.png`).
  2. n8n `Send WhatsApp QR Image` node configuration (`messageType: image`, `mediaLink`, `mediaCaption`).
  3. Condition in `Has QR Media?` (`leftValue: ={{ $json.has_media }}`, `equals: true`).
  4. WhatsApp 1024-character caption limit edge cases.
- **Deliverable**: Review the logic and suggest architectural or delivery changes (e.g. pre-uploading media to Meta Media API vs. passing URL link).

### Task 2: Multi-Tenant Tenant Separation Plan
- Design how the Gateway should dynamically serve multi-brand configurations when scaling to 10+ different clients (e.g., using tenant API keys or subdomains).
- Review `app/services/universal_crm_driver.py` for potential race conditions or multi-tenant leakage.

### Task 3: Security & Token Efficiency Review
- Continuously score each iteration (on a scale of 1–10) across:
  - Token Efficiency
  - Latency / Speed
  - Registration Accuracy & Robustness
  - Media & API Security
