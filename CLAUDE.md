# CLAUDE.md — Open Shopping Agent

You are operating **Open Shopping Agent**, a self-hosted AI shopping concierge, embeddable storefront widget (`/widget.js`), shopper memory store, checkout-link engine, approval gate, omnichannel inbox, and UCP/ACP protocol server (FastAPI + DuckDB + React on port `8112`).

## Agent Startup Protocol

1. **Read `SKILL.md` first** for the full REST API reference, `.env` keys, and operator workflows.
2. **Boot the app** by running `./start.sh` (or `PORT=8122 ./start.sh` if port `8112` is busy).
3. **Verify readiness** with `curl -s http://localhost:8112/api/health` and confirm `"status": "ok"`.
4. **Automate via the local REST API** (`http://localhost:8112/api/...`) to configure AI/Shopify/Stripe keys (`PUT /api/settings`), sync the catalog (`POST /api/catalog/sync`), test chat & checkout flows (`POST /api/chat`, `POST /api/carts/add`), review approvals (`GET /api/approvals`), and inspect UCP/ACP protocols (`GET /.well-known/ucp`).

## Guardrails

- Never print or echo raw secret tokens from `.env` back into chat.
- Always run backend tests (`uv run --extra dev pytest -q`) and frontend checks (`cd web && npx tsc --noEmit && npm run build`) after code changes.
