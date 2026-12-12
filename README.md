# Open Shopping Agent — Free Self-Hosted AI Shopping Agent for E-Commerce

Stop paying recurring SaaS seats and per-order commissions for storefront concierges that still hallucinate prices and SKUs.

**Open Shopping Agent** ("Free AI Shopping Agent") is a free, open-source, obsidian dark-mode AI shopping concierge, embeddable storefront chat widget, shopper memory store, checkout-link engine, and agentic-commerce protocol server built for the **[AI Commerce Community](https://ai-commerce-community.up.railway.app)**. Run it locally or self-host it for **$0/mo** — bring any OpenAI-compatible API (including local Ollama) or Anthropic model, or explore every workflow immediately in deterministic demo mode.

---

## What It Does

- **Embeddable Storefront Widget (`/widget.js`) + Live Storefront Simulator:** Drop one vanilla JS `<script>` tag into your store or test the agent right inside the dashboard with instant demo personas and quick prompts.
- **Strictly Catalog-Grounded Product Cards:** Renders rich in-chat product cards (inline SVG artwork, live price, variant picker, stock badge, **Add to Cart**, and **Checkout Now**) hydrated strictly from the synced catalog table — the agent never invents SKUs, prices, or unavailable variants. Syncs from Shopify Admin or Storefront GraphQL in live mode, and ships with a deterministic, clearly-labeled demo catalog otherwise.
- **Tool-Calling AI Agent Brain + Deterministic Fallback:** Supports any OpenAI-compatible `/chat/completions` endpoint (OpenAI, OpenRouter, Groq, Together, local Ollama) and Anthropic `/v1/messages` with tool-calling (`search_catalog`, `get_product`, `add_to_cart`, `create_checkout`, `remember_preference`, `request_human`, `lookup_order`). Without API keys, runs a deterministic rules-based engine with intent detection for product search, size/fit guidance, budget filters, order status lookup, discount requests, and human handoff.
- **Shopper Preference Memory:** Automatically extracts per-shopper size preferences, style/skin concerns, and budget ranges from conversations and stores them alongside past order history. View, create, edit, and delete profiles in the **Shopper Profiles** tab to personalize recommendations across sessions.
- **Cart & Checkout-Link Engine:** Generates checkout links through three adapters — **Shopify Storefront** (`cartCreate` → `checkoutUrl`), **Shopify Admin** (`draftOrderCreate` → `invoiceUrl`), and **Stripe Payment Links** (`POST /v1/payment_links`). Live mode executes real API calls; demo/dry-run mode displays the exact GraphQL/REST payloads and a clearly-marked test checkout link.
- **Human-in-the-Loop Purchase Approval Gate:** Configurable spend threshold, maximum discount percentage ceiling, and custom promo code rules. Orders or discounts above policy pause in the **Approval Queue** (Approve/Reject with reviewer reason and permanent audit log) before any checkout link executes.
- **Omnichannel Inbox & Agentic Commerce Protocols:** Unified inbox for Web widget, Instagram DM, and WhatsApp (validated inbound webhooks, dry-run outbound previews, per-conversation **Human Takeover** toggle), plus machine-readable **Universal Commerce Protocol** manifests (`/.well-known/ucp`, `/api/protocols/ucp`, `/api/protocols/ucp/search`) and an **Agentic Commerce Protocol** checkout capability preview (`/api/protocols/acp`).
- **Conversion Analytics & CSV Exports:** Tracks conversations, product card impressions, clicks, CTR, add-to-cart rate, checkout links created, attributed revenue (demo-labeled), and handoff rate over time, with 1-click CSV exports for conversations, shoppers, and analytics.
- **Obsidian Dark-Mode + Light-Mode UI:** Crisp near-black workspace with a persistent light-mode toggle, responsive desktop sidebar and mobile drawer, clear `DEMO DATA` status badge when no live keys are configured, and masked `.env` credential management.

---

## Option 1 · 1-Prompt Setup (Claude Code / Antigravity / Cursor)

> **Built-in AI Agent Support:** This repo ships with [`SKILL.md`](SKILL.md) and [`CLAUDE.md`](CLAUDE.md) so Claude Code, Antigravity, and Cursor automatically know how to boot the server, connect your Shopify/AI/Stripe keys, sync your catalog, test storefront chats, and manage approvals via the local REST API.

Paste this single prompt into Claude Code, Antigravity, or Cursor:

> *"Clone `https://github.com/utopis/open-shopping-agent`, run `./start.sh`, wait until `http://localhost:8112/api/health` responds, and give me the local URL so I can test the Storefront Simulator and connect my Shopify & AI keys."*

---

## Option 2 · 1-Command Terminal Setup (Mac / Linux)

Requires Python 3.13+, [`uv`](https://docs.astral.sh/uv/), and Node.js 20+ (only needed once to build `web/dist`):

```bash
git clone https://github.com/utopis/open-shopping-agent.git && cd open-shopping-agent && ./start.sh
```

Then open **`http://localhost:8112`** in your browser.

On first launch without API keys, Open Shopping Agent seeds a deterministic, clearly-labeled **DEMO DATA** workspace in DuckDB so you can test the Storefront Simulator, product cards, shopper memory, checkout adapters, approval queue, UCP/ACP protocols, and analytics immediately.

---

## Option 3 · Docker

```bash
git clone https://github.com/utopis/open-shopping-agent.git
cd open-shopping-agent
docker compose up --build
```

Then open **`http://localhost:8112`** in your browser. DuckDB storage persists in `./data`.

---

## Configuration & Environment Variables

Settings can be edited in `.env` or directly in **Settings & Keys** (secrets are validated against newline/injection characters, written only to local `.env`, masked in responses, and never echoed back).

| Variable | Default | Purpose |
|---|---|---|
| `PORT` | `8112` | HTTP port served by FastAPI + React SPA |
| `DB_PATH` | `./data/shopping_agent.duckdb` | Local DuckDB database file path |
| `BRAND_NAME` | `Solstice Goods` | Store name displayed in UI, widget, protocols, and agent replies |
| `STORE_URL` | `https://solsticegoods.example` | Public storefront URL used in checkout links and UCP/ACP manifests |
| `CURRENCY` | `USD` | 3-letter ISO 4217 currency code |
| `APPROVAL_SPEND_THRESHOLD` | `250.00` | Cart total above which checkout pauses in the Approval Queue |
| `APPROVAL_MAX_DISCOUNT_PCT` | `15` | Maximum discount percentage auto-approved before requiring human sign-off |
| `AI_PROVIDER` | `auto` | AI routing mode: `auto`, `openai`, `anthropic`, or `demo` |
| `OPENAI_API_BASE` | *(blank)* | OpenAI-compatible base URL (e.g. `https://api.openai.com/v1` or `http://localhost:11434/v1`) |
| `OPENAI_API_KEY` | *(blank)* | OpenAI-compatible API key (or `ollama` for local Ollama) |
| `OPENAI_MODEL` | `gpt-4o-mini` | Model ID for `/chat/completions` |
| `ANTHROPIC_API_KEY` | *(blank)* | Optional Anthropic API key for Claude tool-calling |
| `ANTHROPIC_MODEL` | `claude-3-5-haiku-latest` | Claude model ID for `/v1/messages` |
| `SHOPIFY_SHOP_DOMAIN` | *(blank)* | Your `your-store.myshopify.com` domain |
| `SHOPIFY_STOREFRONT_TOKEN` | *(blank)* | Shopify Storefront API token for catalog search & `cartCreate` |
| `SHOPIFY_ADMIN_TOKEN` | *(blank)* | Shopify Admin API token (`shpat_...`) for catalog sync & `draftOrderCreate` |
| `SHOPIFY_API_VERSION` | `2025-01` | Shopify GraphQL API version (`YYYY-MM`) |
| `STRIPE_SECRET_KEY` | *(blank)* | Stripe secret key (`sk_test_...` / `sk_live_...`) for live Payment Links |
| `META_PAGE_ID` | *(blank)* | Meta Page / Instagram Business Account ID |
| `META_PAGE_ACCESS_TOKEN` | *(blank)* | Meta Graph API token for Instagram DM messaging |
| `META_WEBHOOK_VERIFY_TOKEN` | *(blank)* | Verify token checked during `GET /api/webhooks/meta` |
| `WHATSAPP_PHONE_NUMBER_ID` | *(blank)* | Meta WhatsApp Cloud API Phone Number ID |
| `WHATSAPP_ACCESS_TOKEN` | *(blank)* | WhatsApp Business Cloud API access token |
| `WEBHOOK_SHARED_SECRET` | *(blank)* | Optional `X-Webhook-Secret` header check on inbound channel webhooks |

---

## Live-Mode Setup Guide

### 1. Shopify Storefront & Admin API (Catalog Sync + Checkout Links)
1. In Shopify Admin, go to **Settings → Apps and sales channels → Develop apps → Create an app**.
2. Enable **Storefront API** scopes (`unauthenticated_read_product_listings`, `unauthenticated_write_checkouts`, `unauthenticated_read_checkouts`) and/or **Admin API** scopes (`read_products`, `write_draft_orders`, `read_orders`).
3. Copy your `SHOPIFY_SHOP_DOMAIN`, `SHOPIFY_STOREFRONT_TOKEN`, and/or `SHOPIFY_ADMIN_TOKEN` into **Settings & Keys**.
4. Open the **Catalog** tab and click **Sync Shopify Catalog**. Checkouts will then execute live `cartCreate` or `draftOrderCreate` mutations.

### 2. AI Engine (OpenAI-Compatible, Local Ollama, or Anthropic)
- **OpenAI-compatible cloud:** Set `OPENAI_API_BASE=https://api.openai.com/v1`, `OPENAI_API_KEY`, and `OPENAI_MODEL=gpt-4o-mini` (works equally with OpenRouter, Groq, or Together).
- **100% Free Local AI (Ollama):** Run `ollama pull llama3.1`, set `OPENAI_API_BASE=http://localhost:11434/v1`, `OPENAI_API_KEY=ollama`, and `OPENAI_MODEL=llama3.1`.
- **Anthropic Claude:** Set `ANTHROPIC_API_KEY` and `ANTHROPIC_MODEL=claude-3-5-haiku-latest` (set `AI_PROVIDER=anthropic` if both OpenAI and Anthropic keys are present).

### 3. Stripe Payment Links
1. Copy a restricted or secret key (`sk_test_...` first) from the Stripe Dashboard into `STRIPE_SECRET_KEY`.
2. Select **Stripe Payment Link** in the Cart & Checkout Engine (or set it as default in Settings) to generate live Payment Links.

### 4. Embeddable Storefront Chat Widget
Add one line before `</body>` in your Shopify `theme.liquid` (or any storefront template):
```html
<script src="https://your-shopping-agent-host.example/widget.js" defer></script>
```

### 5. Instagram DM & WhatsApp Cloud API Webhooks
1. Create a Meta Developer app with **Instagram** and **WhatsApp** products.
2. Configure `META_PAGE_ID`, `META_PAGE_ACCESS_TOKEN`, `META_WEBHOOK_VERIFY_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID`, and `WHATSAPP_ACCESS_TOKEN` in **Settings & Keys**.
3. Verify your Meta webhook URL at `GET https://your-host/api/webhooks/meta` and forward inbound DM / WhatsApp events to `POST /api/webhooks/instagram` and `POST /api/webhooks/whatsapp`. Set `WEBHOOK_SHARED_SECRET` to enforce the `X-Webhook-Secret` header.

### 6. Agentic Commerce Protocols (UCP & ACP)
- Point external shopping agents or `Shopify/ucp-cli` at `GET /.well-known/ucp` (or `/api/protocols/ucp`) to discover catalog search (`GET /api/protocols/ucp/search`) and checkout capabilities.
- Inspect the ACP checkout session schema and sample payload at `GET /api/protocols/acp`.

---

## Honest Limitations

- **Meta & WhatsApp approval requirements:** Live outbound Instagram DMs and WhatsApp Cloud API sends require Meta App Review, an approved WhatsApp Business account, and adherence to the 24-hour customer-care messaging window (plus approved templates for proactive sends). Without live tokens, inbound webhook ingestion and dry-run outbound payload inspection work locally.
- **Deterministic fallback vs. live LLM:** When running without `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, or local Ollama, intent detection, memory extraction, and replies execute via deterministic catalog-grounded rules rather than a neural model.
- **Agentic protocols are evolving specs:** The UCP (`/.well-known/ucp`) and ACP (`/api/protocols/acp`) endpoints expose discovery, catalog search, and checkout-session previews aligned with current open specs; autonomous payment-mandate settlement remains dependent on payment-rail rollouts.
- **Single-node DuckDB storage:** Built as a fast, zero-ops self-hosted tool for a brand or operator on a single machine rather than a multi-region horizontally sharded cluster.

---

## Built for the AI Commerce Community

Storefront conversion and agentic commerce infrastructure should belong to the brand — not a metered SaaS middleman. Inside the **[AI Commerce Community](https://ai-commerce-community.up.railway.app)**, 7–9 figure DTC brand owners and media buyers share open-source commerce tools, AI creative systems, and live operator playbooks.

👉 **[Join the AI Commerce Community →](https://ai-commerce-community.up.railway.app)**

---

---

## Unlock All 13+ Free E-Commerce Repos & Private AI Agent Skills

This tool is just **1 of 13+ open-source e-commerce SaaS replacements** built by the **[AI Commerce Community](https://ai-commerce-community.up.railway.app)** — covering Creative Analytics, 1st-Party Attribution, Store & Meta Ad Spy, GEO/SEO AI Search, AI Ad Ripper, Creator CRM, Landing Page Builder, MMM Budget Planner, Server-Side Tracking, AI Helpdesk, LTV Cohorts, AI Shopping Agent, and SMS Commerce.

Inside the **[AI Commerce Community](https://ai-commerce-community.up.railway.app)** you get:
- **Every free & member-only e-commerce repo** in one place (with `SKILL.md` agent setups for Claude Code, Antigravity & Cursor)
- **Private agentic ad-creation, AI B-roll, and one-shot creative workflows**
- **50%+ off frontier AI models** and 40+ 8- and 9-figure operators sharing what is working right now

👉 **[Join the AI Commerce Community for all our other repos →](https://ai-commerce-community.up.railway.app)**


## License & Attribution

MIT License — see [LICENSE](LICENSE).

Architecture, catalog grounding, approval-gate checkpoints, shopper memory, and protocol facades were informed by open-source community projects including [`Universal-Commerce-Protocol/ucp`](https://github.com/Universal-Commerce-Protocol/ucp), [`agentic-commerce-protocol/agentic-commerce-protocol`](https://github.com/agentic-commerce-protocol/agentic-commerce-protocol), [`NVIDIA-AI-Blueprints/Retail-Agentic-Commerce`](https://github.com/NVIDIA-AI-Blueprints/Retail-Agentic-Commerce), [`Shopify/ucp-cli`](https://github.com/Shopify/ucp-cli), [`cinderline/northcinder`](https://github.com/cinderline/northcinder), [`mem0ai/mem0`](https://github.com/mem0ai/mem0), [`anthropics/commerce-agents`](https://github.com/anthropics/commerce-agents), [`chattermate/chattermate.chat`](https://github.com/chattermate/chattermate.chat), [`abobb414/Retail-AI-Agent-OpenCore`](https://github.com/abobb414/Retail-AI-Agent-OpenCore), and [`stripe/ai`](https://github.com/stripe/ai). Open Shopping Agent is an original MIT-licensed FastAPI + DuckDB + React implementation.
