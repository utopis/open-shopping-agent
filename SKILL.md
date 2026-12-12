---
name: open-shopping-agent
description: Operate, configure, and test Open Shopping Agent (self-hosted FastAPI + DuckDB AI shopping concierge, /widget.js storefront widget, shopper memory, checkout-link engine, approval gate, omnichannel inbox, and UCP/ACP protocol server on port 8112).
---

# Open Shopping Agent — Agent Skill

Use this skill to boot, configure, sync catalogs into, test conversations against, manage approvals for, and inspect UCP/ACP protocols on **Open Shopping Agent** locally at `http://localhost:8112`.

---

## 1. Boot & Health Check

Start the server with one command (creates `.env` from `.env.example`, checks port `8112`, syncs `uv`, builds `web/dist` if missing, seeds demo catalog & personas on first run):

```bash
./start.sh
```

Override the port if `8112` is busy:

```bash
PORT=8122 ./start.sh
```

Verify health:

```bash
curl -s http://localhost:8112/api/health
```

Expected response includes `"status": "ok"`, `"app": "Open Shopping Agent"`, `"ai_provider"`, `"is_demo_data"`, `"counts"` (`products`, `shoppers`, `conversations`, `pending_approvals`), and `"integrations"`.

---

## 2. Live REST API Reference

Base URL: `http://localhost:8112`

### Health & Embeddable Widget
- `GET /api/health` — Service status, active AI provider, counts, and integration statuses.
- `GET /widget.js` — Embeddable vanilla JS storefront chat widget script.

### Storefront Chat & Events
- `POST /api/chat` — Send a shopper message and get a catalog-grounded agent reply + product cards + cart/memory updates:
  ```bash
  curl -s -X POST http://localhost:8112/api/chat \
    -H "Content-Type: application/json" \
    -d '{"message":"Looking for hydrating skincare under $80 for sensitive skin","shopper_name":"Maya","channel":"web"}'
  ```
- `POST /api/chat/events` — Log `card_impression` or `card_click` events for conversion analytics.

### Grounded Product Catalog
- `GET /api/catalog?q=...&category=skincare&min_price=10&max_price=100&in_stock_only=true&tag=...`
- `GET /api/catalog/{product_id}` — Fetch single catalog product with variants.
- `POST /api/catalog` — Create a catalog product (`title`, `category`, `description`, `price`, `tags`, `variants`).
- `PATCH /api/catalog/{product_id}` — Update product fields or variant stock/pricing.
- `DELETE /api/catalog/{product_id}` — Delete a product from the catalog.
- `POST /api/catalog/sync` — Sync products live from Shopify Storefront/Admin GraphQL (or return demo summary if keys unset).

### Cart & Checkout-Link Engine
- `POST /api/carts/add` — Add a catalog item/variant to a shopper cart (`product_id`, `variant_id`, `quantity`, `shopper_id`, `cart_id`, `conversation_id`, `channel`).
- `GET /api/carts/{cart_id}` — Inspect cart line items and subtotal.
- `PATCH /api/carts/{cart_id}/item` — Update item quantity (`variant_id`, `quantity`; `0` removes item).
- `POST /api/carts/{cart_id}/checkout` — Create a checkout link (`provider`: `shopify_storefront` | `shopify_draft_order` | `stripe_payment_link`; optional `discount_code`, `discount_pct`). Pauses into Approval Queue if cart exceeds spend or discount rules:
  ```bash
  curl -s -X POST http://localhost:8112/api/carts/CART_ID/checkout \
    -H "Content-Type: application/json" \
    -d '{"provider":"shopify_storefront","discount_pct":10,"channel":"web"}'
  ```

### Shopper Memory Profiles
- `GET /api/shoppers?q=...` — List/search shopper memory profiles.
- `GET /api/shoppers/{shopper_id}` — Fetch shopper profile (size preferences, style concerns, budget, past orders).
- `POST /api/shoppers` — Create a shopper profile.
- `PATCH /api/shoppers/{shopper_id}` — Update shopper preferences or notes.
- `DELETE /api/shoppers/{shopper_id}` — Delete a shopper profile.

### Omnichannel Inbox & Webhooks
- `GET /api/conversations?channel=instagram_dm&status=active&q=...&limit=100`
- `GET /api/conversations/{conversation_id}` — Full thread with messages, shopper profile, and cart.
- `PATCH /api/conversations/{conversation_id}` — Toggle `human_takeover` or update `status` (`active` | `human_takeover` | `resolved`).
- `POST /api/conversations/{conversation_id}/messages` — Post a human specialist reply (`sender_type`, `sender_name`, `body`).
- `DELETE /api/conversations/{conversation_id}` — Delete a conversation.
- `GET /api/webhooks/meta?hub.mode=subscribe&hub.verify_token=...&hub.challenge=...` — Meta webhook verification.
- `POST /api/webhooks/instagram` — Ingest inbound Instagram DM (`sender_id`, `sender_name`, `sender_handle`, `message`, optional `X-Webhook-Secret` header).
- `POST /api/webhooks/whatsapp` — Ingest inbound WhatsApp message (`from_phone`, `profile_name`, `message`, optional `X-Webhook-Secret` header).

### Human-in-the-Loop Approval Gate
- `GET /api/approvals?status=pending` — List approval requests (`pending` | `approved` | `rejected`).
- `POST /api/approvals/{approval_id}/decide` — Approve or reject with audit note (approving releases the checkout link):
  ```bash
  curl -s -X POST http://localhost:8112/api/approvals/APR_ID/decide \
    -H "Content-Type: application/json" \
    -d '{"decision":"approved","actor":"Founder","note":"VIP repeat buyer approved"}'
  ```
- `GET /api/approvals/rules` — List active spend & discount rules.
- `PATCH /api/approvals/rules/{rule_id}` — Update `threshold_value` or `enabled`.
- `GET /api/approvals/audit-logs?limit=100` — Inspect permanent approval audit log.

### Agentic Commerce Protocols (UCP & ACP)
- `GET /.well-known/ucp` — Public Universal Commerce Protocol discovery manifest.
- `GET /api/protocols/ucp` — UCP manifest endpoint.
- `GET /api/protocols/ucp/search?q=...&category=...&min_price=...&max_price=...&in_stock_only=true` — UCP catalog search capability.
- `GET /api/protocols/acp` — Agentic Commerce Protocol checkout capability preview.

### Analytics, Exports, Agent Config, Settings & Demo Reset
- `GET /api/analytics/overview` — Funnel KPIs (conversations, card impressions/clicks/CTR, add-to-cart, checkouts, attributed revenue, handoff rate).
- `GET /api/exports/conversations.csv` | `GET /api/exports/shoppers.csv` | `GET /api/exports/analytics.csv`
- `GET /api/agent/config` — Read brand voice, greeting, max recommendations, grounding, and default checkout provider.
- `PATCH /api/agent/config` — Update agent behavior configuration.
- `GET /api/settings` — Masked `.env` settings and integration statuses.
- `PUT /api/settings` — Persist managed `.env` keys (`{"values": {...}}`):
  ```bash
  curl -s -X PUT http://localhost:8112/api/settings \
    -H "Content-Type: application/json" \
    -d '{"values":{"BRAND_NAME":"Acme Store","AI_PROVIDER":"openai","OPENAI_API_KEY":"sk-...","OPENAI_MODEL":"gpt-4o-mini"}}'
  ```
- `POST /api/demo/reset` — Reset DuckDB to the deterministic demo catalog and personas.

---

## 3. Environment Variables (`.env`)

| Key | Default | Unlocks / Purpose | How to Obtain |
|---|---|---|---|
| `PORT` | `8112` | Local HTTP port | Any free local port. |
| `DB_PATH` | `./data/shopping_agent.duckdb` | Local DuckDB path | Created automatically under `data/`. |
| `BRAND_NAME`, `STORE_URL`, `CURRENCY` | `Solstice Goods` / `https://solsticegoods.example` / `USD` | Store identity in widget & UCP/ACP | Your store brand, URL, and 3-letter currency. |
| `APPROVAL_SPEND_THRESHOLD`, `APPROVAL_MAX_DISCOUNT_PCT` | `250.00` / `15` | Purchase approval gate thresholds | Your brand's auto-approval policy. |
| `AI_PROVIDER` | `auto` | LLM routing (`auto`, `openai`, `anthropic`, `demo`) | Choose `openai` for OpenAI/OpenRouter/Ollama, `anthropic` for Claude. |
| `OPENAI_API_BASE`, `OPENAI_API_KEY`, `OPENAI_MODEL` | `https://api.openai.com/v1` / *(blank)* / `gpt-4o-mini` | Live OpenAI-compatible tool-calling | OpenAI / OpenRouter / Groq / `http://localhost:11434/v1` (Ollama). |
| `ANTHROPIC_API_KEY`, `ANTHROPIC_MODEL` | *(blank)* / `claude-3-5-haiku-latest` | Live Anthropic Claude tool-calling | Anthropic Console API key. |
| `SHOPIFY_SHOP_DOMAIN`, `SHOPIFY_STOREFRONT_TOKEN`, `SHOPIFY_ADMIN_TOKEN`, `SHOPIFY_API_VERSION` | *(blank)* / `2025-01` | Live Shopify catalog sync & checkout links | Shopify Admin → Settings → Apps → Develop apps. |
| `STRIPE_SECRET_KEY` | *(blank)* | Live Stripe Payment Links | Stripe Dashboard → Developers → API keys (`sk_test_...` / `sk_live_...`). |
| `META_PAGE_ID`, `META_PAGE_ACCESS_TOKEN`, `META_WEBHOOK_VERIFY_TOKEN` | *(blank)* | Instagram DM channel & webhook verification | Meta Developer App (Instagram Messaging). |
| `WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_ACCESS_TOKEN` | *(blank)* | WhatsApp Cloud API channel | Meta WhatsApp Business Cloud API. |
| `WEBHOOK_SHARED_SECRET` | *(blank)* | `X-Webhook-Secret` header auth | Any shared random secret string. |

---

## 4. Operator Workflows

1. **Connect Live AI + Shopify Catalog & Sync Products**
   - Call `PUT /api/settings` with `BRAND_NAME`, `STORE_URL`, `SHOPIFY_SHOP_DOMAIN`, `SHOPIFY_STOREFRONT_TOKEN` (or `SHOPIFY_ADMIN_TOKEN`), and `OPENAI_API_KEY` / `ANTHROPIC_API_KEY`.
   - Run `POST /api/catalog/sync` and verify `GET /api/catalog` returns your live store SKUs.

2. **Customize Brand Voice & Approval Gate Policies**
   - Call `PATCH /api/agent/config` to set `brand_voice`, `greeting_message`, and `default_checkout_provider`.
   - Call `GET /api/approvals/rules` and `PATCH /api/approvals/rules/{rule_id}` to tune spend and discount thresholds.

3. **Run an End-to-End Storefront Conversation & Checkout Test**
   - Send a shopper query via `POST /api/chat`.
   - Add a recommended SKU to cart via `POST /api/carts/add`, then trigger `POST /api/carts/{cart_id}/checkout` and confirm either an instant checkout link or an approval gate hold.

4. **Review & Clear Pending Purchase Approvals**
   - Query `GET /api/approvals?status=pending`, present the cart/discount details to the founder, and execute `POST /api/approvals/{approval_id}/decide` to approve (releasing the checkout link) or reject.

5. **Simulate Omnichannel DMs & Inspect UCP/ACP Discovery**
   - Test inbound Instagram DM (`POST /api/webhooks/instagram`) or WhatsApp (`POST /api/webhooks/whatsapp`) webhooks and inspect the unified inbox (`GET /api/conversations`).
   - Verify external shopping-agent discoverability at `GET /.well-known/ucp` and `GET /api/protocols/ucp/search?q=serum`.

---

## 5. Troubleshooting

- **Port 8112 already in use:** Run `PORT=8122 ./start.sh` or stop the conflicting process (`lsof -iTCP:8112 -sTCP:LISTEN`).
- **Missing `uv` or Node.js:** Install `uv` with `curl -LsSf https://astral.sh/uv/install.sh | sh` and Node.js 20+.
- **Resetting the database:** Call `POST /api/demo/reset` or run `uv run python -m app.seed`, or delete `data/shopping_agent.duckdb*` and restart `./start.sh`.
- **Agent staying in demo mode:** Check `GET /api/health` → `ai_provider` and `integrations` to verify `AI_PROVIDER` and API keys in `.env`.
