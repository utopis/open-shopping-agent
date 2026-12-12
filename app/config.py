"""Configuration, integration status, and safe .env management for Open Shopping Agent."""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from dotenv import dotenv_values, load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
ENV_PATH = PROJECT_ROOT / ".env"
ENV_EXAMPLE_PATH = PROJECT_ROOT / ".env.example"

load_dotenv(ENV_PATH, override=False)

MANAGED_ENV_KEYS: list[dict[str, Any]] = [
    {
        "key": "BRAND_NAME",
        "group": "general",
        "label": "Brand Name",
        "secret": False,
        "placeholder": "Solstice Goods",
        "help": "Store name displayed in the UI, storefront widget, protocols, and agent replies.",
    },
    {
        "key": "STORE_URL",
        "group": "general",
        "label": "Storefront Base URL",
        "secret": False,
        "placeholder": "https://solsticegoods.example",
        "help": "Public storefront URL used in checkout links and UCP/ACP protocol manifests.",
    },
    {
        "key": "CURRENCY",
        "group": "general",
        "label": "Default Currency",
        "secret": False,
        "placeholder": "USD",
        "help": "Three-letter ISO 4217 currency code (e.g. USD, EUR, GBP, CAD).",
    },
    {
        "key": "APPROVAL_SPEND_THRESHOLD",
        "group": "approvals",
        "label": "Spend Approval Threshold",
        "secret": False,
        "placeholder": "250.00",
        "help": "Carts above this total pause in the Approval Queue before generating a checkout link.",
    },
    {
        "key": "APPROVAL_MAX_DISCOUNT_PCT",
        "group": "approvals",
        "label": "Max Auto-Approved Discount (%)",
        "secret": False,
        "placeholder": "15",
        "help": "Discount requests above this percentage require human approval (0 to 90).",
    },
    {
        "key": "SHOPIFY_SHOP_DOMAIN",
        "group": "shopify",
        "label": "Shopify Shop Domain",
        "secret": False,
        "placeholder": "your-store.myshopify.com",
        "help": "Your .myshopify.com domain without https://.",
    },
    {
        "key": "SHOPIFY_STOREFRONT_TOKEN",
        "group": "shopify",
        "label": "Shopify Storefront API Token",
        "secret": True,
        "placeholder": "shpat_... or storefront public/private token",
        "help": "Used for Storefront API catalog search and cartCreate -> checkoutUrl.",
    },
    {
        "key": "SHOPIFY_ADMIN_TOKEN",
        "group": "shopify",
        "label": "Shopify Admin API Token",
        "secret": True,
        "placeholder": "shpat_...",
        "help": "Used for Admin catalog sync and draftOrderCreate -> invoiceUrl.",
    },
    {
        "key": "SHOPIFY_API_VERSION",
        "group": "shopify",
        "label": "Shopify API Version",
        "secret": False,
        "placeholder": "2025-01",
        "help": "Shopify GraphQL API version in YYYY-MM format.",
    },
    {
        "key": "AI_PROVIDER",
        "group": "ai",
        "label": "AI Provider Mode",
        "secret": False,
        "placeholder": "auto",
        "help": "One of: auto, openai, anthropic, demo.",
    },
    {
        "key": "OPENAI_API_BASE",
        "group": "ai",
        "label": "OpenAI-Compatible Base URL",
        "secret": False,
        "placeholder": "https://api.openai.com/v1 or http://localhost:11434/v1",
        "help": "Works with OpenAI, OpenRouter, Together, Groq, or local Ollama.",
    },
    {
        "key": "OPENAI_API_KEY",
        "group": "ai",
        "label": "OpenAI-Compatible API Key",
        "secret": True,
        "placeholder": "sk-... (or 'ollama' for local Ollama)",
        "help": "Stored in local .env only; never returned in API responses.",
    },
    {
        "key": "OPENAI_MODEL",
        "group": "ai",
        "label": "OpenAI-Compatible Model",
        "secret": False,
        "placeholder": "gpt-4o-mini",
        "help": "Model ID passed to /chat/completions.",
    },
    {
        "key": "ANTHROPIC_API_KEY",
        "group": "ai",
        "label": "Anthropic API Key",
        "secret": True,
        "placeholder": "sk-ant-...",
        "help": "Optional Anthropic API key for Claude tool-calling.",
    },
    {
        "key": "ANTHROPIC_MODEL",
        "group": "ai",
        "label": "Anthropic Model",
        "secret": False,
        "placeholder": "claude-3-5-haiku-latest",
        "help": "Claude model ID passed to /v1/messages.",
    },
    {
        "key": "STRIPE_SECRET_KEY",
        "group": "payments",
        "label": "Stripe Secret Key",
        "secret": True,
        "placeholder": "sk_test_... or sk_live_...",
        "help": "Used for creating live Stripe Payment Links in the checkout engine.",
    },
    {
        "key": "META_PAGE_ID",
        "group": "channels",
        "label": "Meta Page / IG Business ID",
        "secret": False,
        "placeholder": "109876543210",
        "help": "Facebook Page / Instagram Business Account ID for DM replies.",
    },
    {
        "key": "META_PAGE_ACCESS_TOKEN",
        "group": "channels",
        "label": "Meta Page Access Token",
        "secret": True,
        "placeholder": "EAA...",
        "help": "Requires instagram_manage_messages / pages_messaging permissions.",
    },
    {
        "key": "META_WEBHOOK_VERIFY_TOKEN",
        "group": "channels",
        "label": "Meta Webhook Verify Token",
        "secret": True,
        "placeholder": "verify-token-...",
        "help": "Shared verify token validated on GET /api/webhooks/meta.",
    },
    {
        "key": "WHATSAPP_PHONE_NUMBER_ID",
        "group": "channels",
        "label": "WhatsApp Phone Number ID",
        "secret": False,
        "placeholder": "102938475610",
        "help": "Meta WhatsApp Business Cloud API Phone Number ID.",
    },
    {
        "key": "WHATSAPP_ACCESS_TOKEN",
        "group": "channels",
        "label": "WhatsApp Cloud API Token",
        "secret": True,
        "placeholder": "EAA...",
        "help": "WhatsApp Business Cloud API system user token.",
    },
    {
        "key": "WEBHOOK_SHARED_SECRET",
        "group": "channels",
        "label": "Inbound Webhook Shared Secret",
        "secret": True,
        "placeholder": "whsec_...",
        "help": "Optional X-Webhook-Secret header enforced on inbound channel webhooks.",
    },
]

ALLOWED_ENV_KEYS = {item["key"] for item in MANAGED_ENV_KEYS}
SECRET_KEYS = {item["key"] for item in MANAGED_ENV_KEYS if item["secret"]}

_SHOP_DOMAIN_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9-]{0,100}\.myshopify\.com$")
_API_VERSION_RE = re.compile(r"^\d{4}-\d{2}$")
_CURRENCY_RE = re.compile(r"^[A-Z]{3}$")
_SAFE_CONTROL_RE = re.compile(r"[\r\n\x00]")
_VALID_AI_PROVIDERS = {"auto", "openai", "anthropic", "demo"}


def get_env_path() -> Path:
    custom = os.getenv("SHOPPING_AGENT_ENV_PATH")
    if custom:
        return Path(custom)
    return ENV_PATH


def get_db_path() -> Path:
    custom = os.getenv("DB_PATH")
    if custom:
        return Path(custom)
    return DATA_DIR / "shopping_agent.duckdb"


def get_env(key: str, default: str = "") -> str:
    """Read an env setting prioritizing process env, then local .env file."""
    val = os.getenv(key)
    if val is not None and val != "":
        return val
    env_file = get_env_path()
    if env_file.exists():
        file_vals = dotenv_values(env_file)
        fval = file_vals.get(key)
        if fval:
            return str(fval)
    return default


def get_port() -> int:
    try:
        return int(get_env("PORT", "8112"))
    except ValueError:
        return 8112


def get_brand_name() -> str:
    return get_env("BRAND_NAME", "Solstice Goods")


def get_store_url() -> str:
    return get_env("STORE_URL", "https://solsticegoods.example").rstrip("/")


def get_currency() -> str:
    cur = get_env("CURRENCY", "USD").upper()
    return cur if _CURRENCY_RE.match(cur) else "USD"


def get_approval_spend_threshold() -> float:
    try:
        val = float(get_env("APPROVAL_SPEND_THRESHOLD", "250.00"))
        return max(1.0, min(val, 100000.0))
    except ValueError:
        return 250.0


def get_approval_max_discount_pct() -> float:
    try:
        val = float(get_env("APPROVAL_MAX_DISCOUNT_PCT", "15"))
        return max(0.0, min(val, 90.0))
    except ValueError:
        return 15.0


def mask_value(value: str, is_secret: bool) -> str:
    if not value:
        return ""
    if not is_secret:
        return value
    if len(value) <= 6:
        return "••••••"
    return f"{value[:3]}••••••{value[-4:]}"


def get_masked_settings() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for item in MANAGED_ENV_KEYS:
        raw = get_env(item["key"], "").strip()
        rows.append(
            {
                **item,
                "configured": bool(raw),
                "masked_value": mask_value(raw, item["secret"]),
            }
        )
    return rows


def has_live_openai() -> bool:
    base = get_env("OPENAI_API_BASE", "").strip()
    key = get_env("OPENAI_API_KEY", "").strip()
    if key:
        return True
    if base and ("localhost" in base or "127.0.0.1" in base):
        return True
    return False


def has_live_anthropic() -> bool:
    return bool(get_env("ANTHROPIC_API_KEY", "").strip())


def has_live_ai() -> bool:
    provider = get_env("AI_PROVIDER", "auto").strip().lower()
    if provider == "demo":
        return False
    if provider == "openai":
        return has_live_openai()
    if provider == "anthropic":
        return has_live_anthropic()
    return has_live_openai() or has_live_anthropic()


def active_ai_provider() -> str:
    provider = get_env("AI_PROVIDER", "auto").strip().lower()
    if provider == "demo":
        return "demo"
    if provider == "anthropic" and has_live_anthropic():
        return "anthropic"
    if provider == "openai" and has_live_openai():
        return "openai"
    if has_live_openai():
        return "openai"
    if has_live_anthropic():
        return "anthropic"
    return "demo"


def has_live_shopify_storefront() -> bool:
    return bool(
        get_env("SHOPIFY_SHOP_DOMAIN", "").strip()
        and get_env("SHOPIFY_STOREFRONT_TOKEN", "").strip()
    )


def has_live_shopify_admin() -> bool:
    return bool(
        get_env("SHOPIFY_SHOP_DOMAIN", "").strip()
        and get_env("SHOPIFY_ADMIN_TOKEN", "").strip()
    )


def has_live_shopify() -> bool:
    return has_live_shopify_storefront() or has_live_shopify_admin()


def has_live_stripe() -> bool:
    return bool(get_env("STRIPE_SECRET_KEY", "").strip())


def has_live_meta() -> bool:
    return bool(
        get_env("META_PAGE_ID", "").strip()
        and get_env("META_PAGE_ACCESS_TOKEN", "").strip()
    )


def has_live_whatsapp() -> bool:
    return bool(
        get_env("WHATSAPP_PHONE_NUMBER_ID", "").strip()
        and get_env("WHATSAPP_ACCESS_TOKEN", "").strip()
    )


def has_any_live_keys() -> bool:
    return any(
        [
            has_live_ai(),
            has_live_shopify(),
            has_live_stripe(),
            has_live_meta(),
            has_live_whatsapp(),
        ]
    )


def get_integrations_status() -> list[dict[str, Any]]:
    ai_mode = active_ai_provider()
    ai_detail = "Deterministic rules-based intent & tool-calling fallback."
    if ai_mode == "openai":
        ai_detail = f"OpenAI-compatible ({get_env('OPENAI_MODEL', 'gpt-4o-mini')})"
    elif ai_mode == "anthropic":
        ai_detail = f"Anthropic ({get_env('ANTHROPIC_MODEL', 'claude-3-5-haiku-latest')})"

    return [
        {
            "id": "shopify",
            "name": "Shopify Storefront & Admin",
            "mode": "live" if has_live_shopify() else "demo",
            "configured": has_live_shopify(),
            "detail": (
                f"Connected to {get_env('SHOPIFY_SHOP_DOMAIN')}"
                if has_live_shopify()
                else "Using strictly-grounded demo catalog & dry-run checkout payloads."
            ),
        },
        {
            "id": "ai",
            "name": "Shopping Agent LLM",
            "mode": "live" if ai_mode != "demo" else "demo",
            "configured": ai_mode != "demo",
            "detail": ai_detail,
        },
        {
            "id": "stripe",
            "name": "Stripe Payment Links",
            "mode": "live" if has_live_stripe() else "demo",
            "configured": has_live_stripe(),
            "detail": (
                "Stripe API key configured for live Payment Links"
                if has_live_stripe()
                else "Dry-run REST payloads & clearly-marked test links."
            ),
        },
        {
            "id": "meta",
            "name": "Instagram DM (Meta Graph)",
            "mode": "live" if has_live_meta() else "demo",
            "configured": has_live_meta(),
            "detail": (
                f"Graph API ready for Page {get_env('META_PAGE_ID')}"
                if has_live_meta()
                else "Inbound webhook ready; outbound DMs run in dry-run preview."
            ),
        },
        {
            "id": "whatsapp",
            "name": "WhatsApp Cloud API",
            "mode": "live" if has_live_whatsapp() else "demo",
            "configured": has_live_whatsapp(),
            "detail": (
                f"Phone ID {get_env('WHATSAPP_PHONE_NUMBER_ID')} configured"
                if has_live_whatsapp()
                else "Inbound webhook ready; outbound sends run in dry-run preview."
            ),
        },
    ]


def validate_env_updates(updates: dict[str, Any]) -> dict[str, str]:
    """Validate and sanitize managed .env updates, blocking injection and invalid values."""
    if not isinstance(updates, dict):
        raise ValueError("Settings payload must be a JSON object.")

    cleaned: dict[str, str] = {}
    for k, v in updates.items():
        if k not in ALLOWED_ENV_KEYS:
            raise ValueError(f"Unsupported setting key '{k}'.")
        if not isinstance(v, str):
            raise ValueError(f"Setting '{k}' must be a string.")
        if _SAFE_CONTROL_RE.search(v):
            raise ValueError(f"Setting '{k}' contains forbidden newline or control characters.")

        val = v.strip()
        # Ignore unchanged masked placeholders sent back by the UI
        if "••••••" in val:
            continue

        # Block .env / shell injection characters
        if any(tok in val for tok in ("$(", "`", ";export ", "export ")):
            raise ValueError(f"Setting '{k}' contains forbidden injection syntax.")

        if k == "BRAND_NAME" and len(val) > 100:
            raise ValueError("BRAND_NAME must be 100 characters or fewer.")

        if k == "STORE_URL" and val:
            parsed = urlparse(val)
            if parsed.scheme not in ("http", "https") or not parsed.netloc:
                raise ValueError("STORE_URL must be a valid http:// or https:// URL.")

        if k == "CURRENCY" and val:
            val = val.upper()
            if not _CURRENCY_RE.match(val):
                raise ValueError("CURRENCY must be a 3-letter ISO code like USD, EUR, or GBP.")

        if k == "APPROVAL_SPEND_THRESHOLD" and val:
            try:
                num = float(val)
            except ValueError as exc:
                raise ValueError("APPROVAL_SPEND_THRESHOLD must be a valid number.") from exc
            if not (1.0 <= num <= 100000.0):
                raise ValueError("APPROVAL_SPEND_THRESHOLD must be between 1 and 100000.")

        if k == "APPROVAL_MAX_DISCOUNT_PCT" and val:
            try:
                num = float(val)
            except ValueError as exc:
                raise ValueError("APPROVAL_MAX_DISCOUNT_PCT must be a valid number.") from exc
            if not (0.0 <= num <= 90.0):
                raise ValueError("APPROVAL_MAX_DISCOUNT_PCT must be between 0 and 90.")

        if k == "AI_PROVIDER" and val:
            val = val.lower()
            if val not in _VALID_AI_PROVIDERS:
                raise ValueError("AI_PROVIDER must be one of: auto, openai, anthropic, demo.")

        if k == "OPENAI_API_BASE" and val:
            parsed = urlparse(val)
            if parsed.scheme not in ("http", "https") or not parsed.netloc:
                raise ValueError("OPENAI_API_BASE must be a valid http:// or https:// URL.")

        if k == "SHOPIFY_SHOP_DOMAIN" and val:
            if not _SHOP_DOMAIN_RE.match(val):
                raise ValueError("SHOPIFY_SHOP_DOMAIN must look like 'your-store.myshopify.com'.")

        if k == "SHOPIFY_API_VERSION" and val:
            if not _API_VERSION_RE.match(val):
                raise ValueError("SHOPIFY_API_VERSION must match YYYY-MM (e.g. 2025-01).")

        if len(val) > 512:
            raise ValueError(f"Setting '{k}' exceeds maximum length (512 characters).")

        cleaned[k] = val

    return cleaned


def save_env_settings(updates: dict[str, Any]) -> dict[str, Any]:
    """Persist validated settings to local .env and refresh os.environ."""
    cleaned = validate_env_updates(updates)
    env_file = get_env_path()

    if not env_file.exists() and ENV_EXAMPLE_PATH.exists():
        env_file.parent.mkdir(parents=True, exist_ok=True)
        env_file.write_text(ENV_EXAMPLE_PATH.read_text(encoding="utf-8"), encoding="utf-8")

    existing_lines: list[str] = []
    if env_file.exists():
        existing_lines = env_file.read_text(encoding="utf-8").splitlines()

    seen: set[str] = set()
    new_lines: list[str] = []
    for line in existing_lines:
        stripped = line.strip()
        if stripped and not stripped.startswith("#") and "=" in stripped:
            key = stripped.split("=", 1)[0].strip()
            if key in cleaned:
                new_lines.append(f"{key}={cleaned[key]}")
                seen.add(key)
                continue
        new_lines.append(line)

    for key, val in cleaned.items():
        if key not in seen:
            new_lines.append(f"{key}={val}")

    env_file.parent.mkdir(parents=True, exist_ok=True)
    env_file.write_text("\n".join(new_lines) + "\n", encoding="utf-8")

    for key, val in cleaned.items():
        if val:
            os.environ[key] = val
        else:
            os.environ.pop(key, None)

    return {"updated_keys": sorted(cleaned.keys()), "count": len(cleaned)}
