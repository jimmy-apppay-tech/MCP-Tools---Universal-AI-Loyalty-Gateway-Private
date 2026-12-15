# Deployment Hardening Checklist (DigitalOcean + Caddy + Docker)

## 1. Network & Firewall (D1)
- [ ] Confirm `gateway` container has **no published host ports** (`expose: ["8000"]` only on `internal_net`).
- [ ] n8n calls gateway at `http://gateway:8000`.
- [ ] DigitalOcean Cloud Firewall: allow `80/tcp` and `443/tcp` from anywhere; allow `22/tcp` from owner's IP only; disable SSH password login (`/etc/ssh/sshd_config`: `PasswordAuthentication no`).
- [ ] Protect n8n editor with basic auth or IP allowlist (leave n8n webhook paths public for Meta).

## 2. Caddy Stopgap (D2)
- [ ] Generate hashed password: `docker run --rm caddy:2-alpine caddy hash-password --plaintext '<strong-password>'`
- [ ] Set `CADDY_ADMIN_USER` and `CADDY_ADMIN_PASS_HASH` in host env, then reload Caddy: `docker compose exec caddy caddy reload --config /etc/caddy/Caddyfile`.
- [ ] Verify `/dashboard` and `/setup` return `401` without credentials, and `/mcp` returns `404` from outside.

## 3. Secrets & Rotation (D3)
- [ ] Store `/opt/gateway/.env` outside the repo with `chmod 600 /opt/gateway/.env` and `chown root:root /opt/gateway/.env`.
- [ ] Rotation procedure:
  1. **CRM Token**: Rotate in App360 CRM, update `CRM_API_KEY` in `/opt/gateway/.env`, `docker compose up -d gateway`.
  2. **Meta Token**: Generate new System User token in Meta Business Manager, update `META_ACCESS_TOKEN`, recreate `gateway`.
  3. **Gateway / Admin Keys**: Generate `openssl rand -hex 32`, update `ALLOWED_CLIENT_API_KEYS` / `ADMIN_API_KEY` / `MEDIA_SIGNING_SECRET`, update n8n credentials, recreate `gateway`.

## 4. Staging & Rollback (D4)
- [ ] Deploy staging on a separate compose project (`docker compose -p gateway-staging up -d`) with a test tenant.
- [ ] Production deploys only from merged PRs as tagged images:
  ```bash
  docker compose pull gateway && docker compose up -d gateway
  ```
- [ ] Rollback to previous tag:
  ```bash
  GATEWAY_IMAGE=app360-gateway:<prev-tag> docker compose up -d gateway
  ```

## 5. Observability & Backups (D5, D6)
- [ ] Add uptime monitor on `https://<domain>/health` with owner alert.
- [ ] Back up n8n workflows (export to git on change), `config/crm/*.yaml` (git), and DigitalOcean droplet snapshots for any encrypted secrets volume.
