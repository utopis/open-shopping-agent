"""Agentic Commerce Protocol Layer: UCP (/.well-known/ucp) and ACP checkout preview."""

from __future__ import annotations

from typing import Any

from app.config import (
    get_approval_max_discount_pct,
    get_approval_spend_threshold,
    get_brand_name,
    get_currency,
    get_port,
    get_store_url,
    has_any_live_keys,
)
from app.db import ShoppingAgentDB, utc_now_iso


def build_ucp_manifest(db: ShoppingAgentDB, base_url: str | None = None) -> dict[str, Any]:
    """Build Universal Commerce Protocol (UCP) merchant discovery manifest."""
    origin = (base_url or f"http://localhost:{get_port()}").rstrip("/")
    products = db.list_products(in_stock_only=False)
    categories = sorted({p["category"] for p in products})
    in_stock_count = sum(1 for p in products if p["in_stock"])

    return {
        "ucp_version": "2026-01",
        "protocol": "universal-commerce-protocol",
        "generated_at": utc_now_iso(),
        "mode": "live" if has_any_live_keys() else "demo",
        "merchant": {
            "name": get_brand_name(),
            "storefront_url": get_store_url(),
            "currency": get_currency(),
            "catalog_grounding": "strict_verified_skus_only",
            "catalog_stats": {
                "total_products": len(products),
                "in_stock_products": in_stock_count,
                "categories": categories,
            },
        },
        "capabilities": [
            {
                "id": "dev.ucp.shopping.catalog.search",
                "name": "Catalog Search",
                "method": "GET",
                "endpoint": f"{origin}/api/protocols/ucp/search",
                "parameters": ["q", "category", "min_price", "max_price", "in_stock_only"],
                "description": "Search strictly-verified merchant products, variants, prices, and inventory.",
            },
            {
                "id": "dev.ucp.shopping.catalog.get_product",
                "name": "Get Product",
                "method": "GET",
                "endpoint": f"{origin}/api/catalog/{{product_id}}",
                "description": "Fetch full variant SKUs, attributes, and real-time stock for one product.",
            },
            {
                "id": "dev.ucp.shopping.cart.add",
                "name": "Cart Add Line Item",
                "method": "POST",
                "endpoint": f"{origin}/api/carts/add",
                "description": "Add a verified catalog variant to an agentic shopping cart.",
            },
            {
                "id": "dev.ucp.shopping.checkout.create",
                "name": "Checkout Link Creation",
                "method": "POST",
                "endpoint": f"{origin}/api/carts/{{cart_id}}/checkout",
                "providers": ["shopify_storefront", "shopify_draft_order", "stripe_payment_link"],
                "description": "Generate a checkout URL or pause for human-in-the-loop purchase approval.",
            },
            {
                "id": "dev.ucp.shopping.concierge.chat",
                "name": "Conversational Shopping Agent",
                "method": "POST",
                "endpoint": f"{origin}/api/chat",
                "description": "Tool-calling shopping assistant with shopper memory and verified product cards.",
            },
        ],
        "guardrails": {
            "human_approval_spend_threshold": get_approval_spend_threshold(),
            "max_auto_discount_pct": get_approval_max_discount_pct(),
            "invented_sku_protection": True,
            "approval_queue_endpoint": f"{origin}/api/approvals",
        },
        "links": {
            "well_known": f"{origin}/.well-known/ucp",
            "acp_preview": f"{origin}/api/protocols/acp",
            "widget_script": f"{origin}/widget.js",
        },
    }


def build_acp_preview(db: ShoppingAgentDB, base_url: str | None = None) -> dict[str, Any]:
    """Build Agentic Commerce Protocol (ACP) checkout capability & sample checkout session preview."""
    origin = (base_url or f"http://localhost:{get_port()}").rstrip("/")
    products = db.list_products(in_stock_only=True)
    sample_items = []
    sample_subtotal = 0.0
    for prod in products[:2]:
        variant = next((v for v in prod["variants"] if v.get("in_stock")), prod["variants"][0])
        unit_cents = int(round(float(variant["price"]) * 100))
        sample_subtotal += float(variant["price"])
        sample_items.append(
            {
                "id": f"li_{variant['id']}",
                "product_id": prod["id"],
                "variant_id": variant["id"],
                "sku": variant["sku"],
                "title": f"{prod['title']} ({variant['title']})",
                "quantity": 1,
                "unit_amount_cents": unit_cents,
                "subtotal_cents": unit_cents,
                "currency": prod["currency"],
                "stock_verified": True,
            }
        )

    subtotal_cents = int(round(sample_subtotal * 100))
    return {
        "acp_version": "2026-01-preview",
        "protocol": "agentic-commerce-protocol",
        "generated_at": utc_now_iso(),
        "mode": "live" if has_any_live_keys() else "demo",
        "merchant": {
            "name": get_brand_name(),
            "storefront_url": get_store_url(),
            "currency": get_currency(),
        },
        "checkout_capabilities": {
            "create_session": {
                "method": "POST",
                "endpoint": f"{origin}/api/carts/{{cart_id}}/checkout",
            },
            "payment_handlers": [
                {
                    "id": "shopify_storefront_cart",
                    "type": "hosted_checkout_url",
                    "operation": "cartCreate -> checkoutUrl",
                },
                {
                    "id": "shopify_admin_draft_order",
                    "type": "hosted_invoice_url",
                    "operation": "draftOrderCreate -> invoiceUrl",
                },
                {
                    "id": "stripe_payment_link",
                    "type": "payment_link",
                    "operation": "POST /v1/payment_links",
                },
            ],
            "human_in_the_loop_policy": {
                "requires_approval_above_amount": get_approval_spend_threshold(),
                "requires_approval_above_discount_pct": get_approval_max_discount_pct(),
                "custom_promo_requires_approval": True,
            },
            "fulfillment_options": [
                {"id": "std_shipping", "label": "Standard Tracked Shipping (3-5 days)", "amount_cents": 0},
                {"id": "exp_shipping", "label": "Express 2-Day Air", "amount_cents": 1500},
            ],
        },
        "sample_checkout_session": {
            "id": "acp_cs_demo_preview",
            "status": "ready_for_payment",
            "currency": get_currency(),
            "line_items": sample_items,
            "totals": {
                "subtotal_cents": subtotal_cents,
                "shipping_cents": 0,
                "tax_cents": 0,
                "total_cents": subtotal_cents,
            },
            "checkout_url": f"{get_store_url()}/demo-checkout/acp-preview?demo=true",
        },
    }
