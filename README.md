# Knailab — AI Lead Triage & CRM Automation

Independent portfolio demonstration, not a completed customer engagement. Processes inbound inquiries into validated lead classifications, reply drafts and CRM records, with review alerts and persistent job tracking.

## Quick start
Python 3.12 recommended.

```sh
python -m venv .venv
# Activate the virtual environment for your operating system.
pip install -r requirements.txt
python -m unittest discover -v
uvicorn app:app --host 127.0.0.1 --port 8080
```

Open http://127.0.0.1:8080. Default demo mode uses synthetic inputs and a deterministic classifier; no provider calls or email delivery. Click Process jobs to run queued work. API documentation: /docs.

## Architecture
Inbound webhook → SQLite durable event queue → validated classifier → CRM contact upsert → conditional Slack review alert → dashboard. Replies are drafts only. Duplicate event IDs are rejected if their payload differs. CRM contacts use email as their unique key. Failed jobs retry with bounded backoff; ambiguous Slack sends require review instead of automatic replay.

## Live configuration
Copy .env.example to .env; export values or use Docker Compose. LIVE_MODE=1 requires an explicit API token, OpenAI key/model, HubSpot private app token and Slack incoming webhook. Live mode disables the browser demo and requires bearer auth for API endpoints. Use only approved test accounts and synthetic data for validation. Run the worker separately with python worker.py. See DEPLOYMENT.md.

## Limits
Single-worker SQLite implementation for small workloads. No automatic outbound reply sending. Email/form providers need a mapping to the normalized webhook contract. Model confidence is heuristic and not calibrated. Slack has no guaranteed idempotency; ambiguous delivery is quarantined. Live provider integration, production load and deployment are not yet verified. Do not expose the credential-free demo to the public internet without additional controls.
