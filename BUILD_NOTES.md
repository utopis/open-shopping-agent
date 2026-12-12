# Build Notes — Open Shopping Agent

## Summary of What Was Built

Built **Open Shopping Agent** ("Free AI Shopping Agent"), a self-hosted AI shopping concierge, embeddable storefront widget, shopper memory store, checkout-link engine, human-in-the-loop approval gate, omnichannel inbox, and agentic-commerce protocol server in `/workspace/standalone-repos-wave3/open-shopping-agent`.

### Backend (`app/`) — Python 3.13 + FastAPI + DuckDB (`uv`)
- `app/config.py` — Managed `.env` settings, secret masking, strict validation rejecting newline/control/injection patterns, integration status detection, and live vs. demo mode calculation.
- `app/db.py` — Thread-safe DuckDB persistence (`ShoppingAgentDB`) for `products`, `shoppers`, `conversations`, `messages`, `carts`, `approvals`, `approval_rules`, `approval_audit_logs`, `analytics_events`, and `agent_config`.
- `app/catalog.py` — Inline base64 SVG product artwork generator (zero external image hosts), strict catalog SKU/variant/stock verification (`verify_product_and_variant`), preference-aware grounded search (`search_grounded_catalog`), and live Shopify Admin / Storefront GraphQL catalog sync with demo fallback.
- `app/checkout.py` — Cart & Checkout-Link Engine supporting **Shopify Storefront** (`cartCreate`), **Shopify Admin** (`draftOrderCreate`), and **Stripe Payment Links** (`POST /v1/payment_links`), showing exact GraphQL/REST payloads + clearly-marked test links in demo/dry-run mode, plus the **Purchase Approval Gate** (spend threshold, discount % ceiling, custom promo code rules).
- `app/agent.py` — Tool-calling agent brain supporting OpenAI-compatible endpoints (`/chat/completions`) and Anthropic (`/v1/messages`) with tools (`search_catalog`, `get_product`, `add_to_cart`, `create_checkout`, `remember_preference`, `request_human`, `lookup_order`), deterministic rules-based demo engine, automatic mem0-style preference extraction, strict catalog card re-hydration, and dry-run outbound previews for Instagram DM & WhatsApp.
- `app/protocols.py` — Universal Commerce Protocol (`/.well-known/ucp`, `/api/protocols/ucp`, `/api/protocols/ucp/search`) and Agentic Commerce Protocol (`/api/protocols/acp`) manifest builders.
- `app/widget.py` — Zero-dependency vanilla JS embeddable storefront chat widget served at `/widget.js` with rich in-chat product cards, variant pickers, Add to Cart, and Checkout Now.
- `app/seed.py` — Deterministic, clearly-labeled DEMO DATA seeder (9 products across waterproof jewelry, skincare, and apparel; 5 shoppers with preferences and order history; 5 omnichannel conversations; 3 approval items with audit logs; 10 days of conversion analytics events).
- `app/main.py` — FastAPI application with clean 4xx validation/ValueError exception handlers, CSV exports, webhook verification, and SPA static serving from `web/dist`.

### Frontend (`web/`) — Vite + React 18 + TypeScript + Tailwind CSS + Recharts
- Obsidian dark mode (`#09090b` canvas, `#111114` surfaces, `#10b981` emerald accent) with persistent light-mode toggle (`shopping_agent_theme` anti-flash init in `web/index.html`).
- Responsive desktop sidebar + mobile top bar and drawer, persistent `DEMO DATA` badge when no live keys are configured, and footer CTA linking `https://ai-commerce-community.up.railway.app`.
- Eight workspace views:
  1. **Storefront Simulator** (`StorefrontSimulator.tsx` + `ProductCard.tsx`)
  2. **Omnichannel Inbox** (`OmnichannelInbox.tsx`)
  3. **Catalog** (`CatalogView.tsx`)
  4. **Shopper Profiles** (`ShoppersView.tsx`)
  5. **Approval Queue** (`ApprovalsView.tsx`)
  6. **UCP & ACP Protocols** (`ProtocolsView.tsx`)
  7. **Analytics** (`AnalyticsView.tsx`)
  8. **Settings & Keys** (`SettingsView.tsx`)

### Packaging & Ops
- `start.sh` (executable): copies `.env.example` to `.env`, runs active loopback connect check + `SO_REUSEADDR` bind check on `PORT` (default `8112`), syncs Python deps with `uv`, builds `web/dist` if missing, and launches `uvicorn`.
- `Dockerfile`, `docker-compose.yml`, `pyproject.toml`, `uv.lock`, `.env.example`, `.gitignore`, `.dockerignore`, `LICENSE` (MIT), `README.md`.

---

## Implemented Routes

| Method | Route | Purpose |
|---|---|---|
| `GET` | `/api/health` | App health, demo/live status, entity counts, integration readiness |
| `GET` | `/widget.js` | Embeddable vanilla JS storefront shopping widget |
| `POST` | `/api/chat` | Conversational shopping agent turn (grounding, memory, tools, cards) |
| `POST` | `/api/chat/events` | Log product card impressions & clicks |
| `GET` | `/api/catalog` | List/filter strictly-grounded catalog products |
| `GET` | `/api/catalog/{product_id}` | Fetch single catalog product and variants |
| `POST` | `/api/catalog` | Create catalog product |
| `PATCH` | `/api/catalog/{product_id}` | Update catalog product |
| `DELETE` | `/api/catalog/{product_id}` | Delete catalog product |
| `POST` | `/api/catalog/sync` | Sync catalog from Shopify Admin/Storefront (or verify demo catalog) |
| `POST` | `/api/carts/add` | Add strictly-verified catalog variant to cart |
| `GET` | `/api/carts/{cart_id}` | Inspect cart state & totals |
| `PATCH` | `/api/carts/{cart_id}/item` | Update or remove cart variant quantity |
| `POST` | `/api/carts/{cart_id}/checkout` | Generate checkout link (Storefront / Draft Order / Stripe) or trigger approval gate |
| `GET` | `/api/shoppers` | List/search shopper memory profiles |
| `GET` | `/api/shoppers/{shopper_id}` | Get shopper profile |
| `POST` | `/api/shoppers` | Create shopper profile |
| `PATCH` | `/api/shoppers/{shopper_id}` | Update shopper preferences/memory |
| `DELETE` | `/api/shoppers/{shopper_id}` | Delete shopper profile |
| `GET` | `/api/conversations` | List omnichannel conversations with channel/status/search filters |
| `GET` | `/api/conversations/{conversation_id}` | Get threaded conversation, shopper memory, and active cart |
| `PATCH` | `/api/conversations/{conversation_id}` | Toggle `human_takeover` or update status |
| `POST` | `/api/conversations/{conversation_id}/messages` | Send human specialist reply (includes dry-run outbound payload for IG/WA) |
| `DELETE` | `/api/conversations/{conversation_id}` | Delete conversation |
| `GET` | `/api/webhooks/meta` | Meta webhook verification challenge (`hub.mode`, `hub.verify_token`, `hub.challenge`) |
| `POST` | `/api/webhooks/instagram` | Inbound Instagram DM webhook with validation & dry-run outbound reply |
| `POST` | `/api/webhooks/whatsapp` | Inbound WhatsApp Cloud API webhook with validation & dry-run outbound reply |
| `GET` | `/api/approvals` | List Purchase Approval Queue items |
| `POST` | `/api/approvals/{approval_id}/decide` | Approve (releasing checkout link) or reject with audit log |
| `GET` | `/api/approvals/rules` | List configurable approval gate rules |
| `PATCH` | `/api/approvals/rules/{rule_id}` | Update rule threshold or enabled state |
| `GET` | `/api/approvals/audit-logs` | List approval decision audit logs |
| `GET` | `/.well-known/ucp` | Universal Commerce Protocol discovery manifest |
| `GET` | `/api/protocols/ucp` | Universal Commerce Protocol manifest API alias |
| `GET` | `/api/protocols/ucp/search` | Live UCP catalog search endpoint |
| `GET` | `/api/protocols/acp` | Agentic Commerce Protocol checkout capability & session preview |
| `GET` | `/api/analytics/overview` | Conversion KPIs, funnel, daily time series, channel breakdown, top cards |
| `GET` | `/api/exports/conversations.csv` | CSV export of conversations |
| `GET` | `/api/exports/shoppers.csv` | CSV export of shopper profiles |
| `GET` | `/api/exports/analytics.csv` | CSV export of daily analytics |
| `GET` | `/api/agent/config` | Read shopping agent voice & guardrail settings |
| `PATCH` | `/api/agent/config` | Update shopping agent voice & guardrail settings |
| `GET` | `/api/settings` | Read masked `.env` settings & integration status |
| `PUT` | `/api/settings` | Validate & persist `.env` settings (rejects injection, never returns raw secrets) |
| `POST` | `/api/demo/reset` | Reset DuckDB to deterministic DEMO DATA |
| `GET` | `/{full_path:path}` | Serves React SPA from `web/dist` (returns 404 JSON for unknown `/api/*`) |

---

## Observed Verification Results

### 1. Backend Test Suite (`uv run pytest -q`)
- Result: **`9 passed, 1 warning in 24.96s`** (exit code `0`)
- Coverage: health & widget, catalog CRUD/sync/4xx, chat grounding & memory extraction & intents & human handoff, cart & checkout adapters & approval gate & audit logs, shopper profiles CRUD & 4xx, omnichannel inbox & Meta/Instagram/WhatsApp webhooks & webhook secret enforcement, UCP/ACP protocols, analytics & all 3 CSV exports, settings masking & injection rejection & demo reset & unknown API 404.

### 2. Frontend Build & TypeScript Check (`cd web && npm install && npm run build && npx tsc --noEmit`)
- `npm install`: `up to date, audited 173 packages in 437ms`, `found 0 vulnerabilities` (exit code `0`)
- `npm run build` (`tsc -b && vite build`): `2003 modules transformed`, `dist/index.html 1.08 kB`, `dist/assets/index-CL0L0qyy.css 19.20 kB`, `dist/assets/index-haPyTCcv.js 660.29 kB`, built in `2.61s` (exit code `0`)
- `npx tsc --noEmit`: passed with zero errors (exit code `0`)

### 3. Live Server Boot (`./start.sh`) & Full `curl` Route Verification
- Booted via `./start.sh` on port `8112` (auto-created `.env` from `.env.example`, synced `uv`, started `uvicorn`).
- Confirmed running `./start.sh` while port `8112` is active exits non-zero with `Error: Port 8112 is already in use.`
- Exercised all 54 HTTP endpoint checks + 1 busy-port check (55 total): every GET, POST, PATCH, PUT, DELETE, CSV export, UCP/ACP protocol route, `/widget.js`, SPA `/`, and bad-input 400/404/422 check returned the exact expected status code with zero 500s (`ALL CURL CHECKS PASSED`).
- Stopped server and verified `PORT 8112 IS FREE`.
- Audited source and documentation files: `CLEAN: zero CJK chars, zero disallowed terms across all source/docs files.`
