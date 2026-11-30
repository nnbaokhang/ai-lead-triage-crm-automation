# Deployment and acceptance

## Local or Lightsail
Copy .env.example to .env. For demo mode run docker compose up -d --build; the application is bound to host loopback port 8092. Use an SSH tunnel to preview remotely. For live mode set LIVE_MODE=1 and all provider credentials, choose a supported structured-output OpenAI model, then run docker compose --profile live up -d --build. Run exactly one worker; do not start a second worker against the same database. Demo mode uses the UI Process jobs button instead.

### Protected Lightsail portfolio demo
The `compose.lightsail.yaml` file deploys only the demo API, attaches it to the existing Caddy network, and binds host loopback port 18082. Set `DEMO_PASSWORD` to a strong value in a private `.env` file; `PUBLIC_DEMO=1` fails startup if it is missing. The public route is `https://triage-demo.knailab.com`, which requires an A record to the Lightsail static IP. Add a Caddy site block with `reverse_proxy triage-demo-api:8080`, validate with `caddy validate`, then reload Caddy. Keep all inputs synthetic. The demo uses no live provider keys and sends no external messages.

Run `docker compose -f compose.lightsail.yaml up -d --build` from its own deployment directory. The SQLite database is stored in a project-specific named volume. The app requires Basic authentication, enforces a request limit, and rejects browser writes from other origins. Check `/health`, submit a synthetic inquiry, process it, then verify the same event ID cannot create another job. Do not put the password in Git or deployment logs.

For Lightsail, inspect existing Caddy and Docker configuration first. Use a separate Compose project and volume. Do not expose port 8092 in the firewall. If host Caddy is used, reverse proxy to 127.0.0.1:8092; containerized Caddy needs a separately configured private network. Add authentication and rate limiting before exposing a demo. Live API requires a bearer token; use a secret manager or restricted .env file, TLS, request-size limits and ingress rate limits. Do not send real customer data to the public demo. Back up SQLite using its backup API, not a raw file copy during writes.

## Integration contract
POST /api/inquiries with event_id (stable source-qualified ID), source (form/email/api), email, optional name/company, message. HTTP 202 accepts a new or identical event, 409 rejects a conflicting event ID, 422 rejects invalid payload. In live mode send Authorization: Bearer <API_TOKEN>. GET /api/jobs returns up to 100 recent jobs and contains potentially sensitive classifications. Restrict access.

## Acceptance checklist
- Test form and email normalization using synthetic payloads.
- Test repeat delivery and conflicting event ID.
- Confirm model schema support, refusals and invalid outputs; validate against a labeled test set.
- Confirm HubSpot private app permissions and upsert behavior in sandbox. Current adapter only synchronizes email identity; map name/company and approved classification fields before production acceptance.
- Confirm Slack alert delivery for high-value, high-urgency or low-confidence inquiries.
- Simulate transient CRM errors, permanent provider errors, and interrupted worker/ambiguous Slack delivery.
- Review failed and review states manually; do not blindly replay Slack alerts.
- Configure retention, encryption, backups, monitoring, privacy approvals and credential rotation.
- Reply drafts are never sent automatically.
- Live integration tests and load tests remain outstanding.

## Design choices
FastAPI and SQLite for a low-cost single-worker MVP; no Redis or paid workflow platform required. For larger deployments use PostgreSQL and a durable broker with worker leases, authenticated provider-specific webhook validation, per-tenant isolation, structured metrics and a review interface. No production SLA is claimed.
