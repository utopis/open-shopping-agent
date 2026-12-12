"""Cart & Checkout-Link Engine + Human-in-the-Loop Purchase Approval Gate."""

from __future__ import annotations

import uuid
from typing import Any

import httpx

from app.catalog import verify_product_and_variant
from app.config import (
    get_approval_max_discount_pct,
    get_approval_spend_threshold,
    get_currency,
    get_env,
    get_store_url,
    has_live_shopify_admin,
    has_live_shopify_storefront,
    has_live_stripe,
)
from app.db import VALID_CHECKOUT_PROVIDERS, ShoppingAgentDB

AUTO_ALLOWED_PROMOS = {
    "WELCOME10": 10.0,
    "FIRSTORDER10": 10.0,
    "BUNDLE15": 15.0,
}


def add_item_to_cart(
    db: ShoppingAgentDB,
    *,
    shopper_id: str,
    product_id: str,
    variant_id: str | None = None,
    quantity: int = 1,
    cart_id: str | None = None,
    conversation_id: str | None = None,
    channel: str = "web",
) -> dict[str, Any]:
    """Add a strictly-verified catalog variant into a shopper's cart."""
    product, variant = verify_product_and_variant(
        db, product_id=product_id, variant_id=variant_id, quantity=quantity
    )

    cart = db.get_cart(cart_id) if cart_id else None
    items: list[dict[str, Any]] = list(cart["items"]) if cart else []

    merged = False
    for item in items:
        if item["product_id"] == product["id"] and item["variant_id"] == variant["id"]:
            new_qty = int(item["quantity"]) + quantity
            avail = int(variant.get("inventory_qty", 0))
            if new_qty > avail:
                raise ValueError(
                    f"Cannot add {quantity} more; only {avail} units of '{product['title']} ({variant['title']})' in stock."
                )
            item["quantity"] = new_qty
            merged = True
            break

    if not merged:
        items.append(
            {
                "product_id": product["id"],
                "variant_id": variant["id"],
                "sku": variant["sku"],
                "title": product["title"],
                "variant_title": variant["title"],
                "unit_price": float(variant.get("price", product["price"])),
                "quantity": quantity,
                "image_svg_uri": product["image_svg_uri"],
            }
        )

    saved = db.upsert_cart(
        {
            "id": cart["id"] if cart else None,
            "conversation_id": conversation_id or (cart.get("conversation_id") if cart else None),
            "shopper_id": shopper_id,
            "items": items,
            "discount_code": cart.get("discount_code") if cart else None,
            "discount_pct": cart.get("discount_pct", 0.0) if cart else 0.0,
            "currency": product.get("currency", get_currency()),
            "status": "open",
            "checkout_provider": cart.get("checkout_provider", "shopify_storefront")
            if cart
            else db.get_agent_config().get("default_checkout_provider", "shopify_storefront"),
            "is_demo": product.get("is_demo", True),
        }
    )

    if conversation_id:
        db.update_conversation(conversation_id, {"cart_id": saved["id"]})

    db.log_event(
        event_type="add_to_cart",
        channel=channel,
        conversation_id=conversation_id,
        shopper_id=shopper_id,
        product_id=product["id"],
        amount=float(variant.get("price", product["price"])) * quantity,
        metadata={"variant_id": variant["id"], "sku": variant["sku"], "quantity": quantity},
        is_demo=saved["is_demo"],
    )
    return saved


def update_cart_item_quantity(
    db: ShoppingAgentDB,
    *,
    cart_id: str,
    variant_id: str,
    quantity: int,
) -> dict[str, Any]:
    cart = db.get_cart(cart_id)
    if not cart:
        raise LookupError(f"Cart '{cart_id}' not found.")
    if quantity < 0 or quantity > 50:
        raise ValueError("Quantity must be between 0 and 50.")

    new_items: list[dict[str, Any]] = []
    found = False
    for item in cart["items"]:
        if item["variant_id"] == variant_id:
            found = True
            if quantity > 0:
                verify_product_and_variant(
                    db,
                    product_id=item["product_id"],
                    variant_id=variant_id,
                    quantity=quantity,
                )
                item["quantity"] = quantity
                new_items.append(item)
        else:
            new_items.append(item)

    if not found:
        raise LookupError(f"Variant '{variant_id}' is not in cart '{cart_id}'.")

    return db.upsert_cart({**cart, "items": new_items, "status": "open"})


def build_checkout_request_payload(
    cart: dict[str, Any],
    *,
    provider: str,
    shopper: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build exact GraphQL / REST payload that would be sent to Shopify or Stripe."""
    domain = get_env("SHOPIFY_SHOP_DOMAIN", "").strip() or "solstice-goods-demo.myshopify.com"
    version = get_env("SHOPIFY_API_VERSION", "2025-01").strip() or "2025-01"
    currency = cart.get("currency") or get_currency()

    if provider == "shopify_storefront":
        lines = [
            {
                "merchandiseId": (
                    item["variant_id"]
                    if str(item["variant_id"]).startswith("gid://")
                    else f"gid://shopify/ProductVariant/{item['variant_id']}"
                ),
                "quantity": int(item["quantity"]),
            }
            for item in cart["items"]
        ]
        variables: dict[str, Any] = {
            "input": {
                "lines": lines,
                "buyerIdentity": {
                    "email": (shopper or {}).get("email") or "shopper@example.com",
                },
            }
        }
        if cart.get("discount_code"):
            variables["input"]["discountCodes"] = [cart["discount_code"]]

        return {
            "provider": "shopify_storefront",
            "protocol": "GraphQL",
            "endpoint": f"https://{domain}/api/{version}/graphql.json",
            "operation": "cartCreate",
            "query": (
                "mutation cartCreate($input: CartInput!) { "
                "cartCreate(input: $input) { "
                "cart { id checkoutUrl cost { totalAmount { amount currencyCode } } } "
                "userErrors { field message } } }"
            ),
            "variables": variables,
        }

    if provider == "shopify_draft_order":
        line_items = [
            {
                "title": f"{item['title']} - {item['variant_title']}",
                "sku": item["sku"],
                "quantity": int(item["quantity"]),
                "originalUnitPrice": f"{float(item['unit_price']):.2f}",
            }
            for item in cart["items"]
        ]
        draft_input: dict[str, Any] = {
            "lineItems": line_items,
            "email": (shopper or {}).get("email") or "shopper@example.com",
            "note": f"Created by Open Shopping Agent (cart {cart['id']})",
        }
        if cart.get("discount_pct", 0.0) > 0:
            draft_input["appliedDiscount"] = {
                "title": cart.get("discount_code") or "AGENT_DISCOUNT",
                "valueType": "PERCENTAGE",
                "value": float(cart["discount_pct"]),
            }
        return {
            "provider": "shopify_draft_order",
            "protocol": "GraphQL",
            "endpoint": f"https://{domain}/admin/api/{version}/graphql.json",
            "operation": "draftOrderCreate",
            "query": (
                "mutation draftOrderCreate($input: DraftOrderInput!) { "
                "draftOrderCreate(input: $input) { "
                "draftOrder { id invoiceUrl totalPriceSet { shopMoney { amount currencyCode } } } "
                "userErrors { field message } } }"
            ),
            "variables": {"input": draft_input},
        }

    # stripe_payment_link
    line_items = [
        {
            "price_data": {
                "currency": currency.lower(),
                "product_data": {
                    "name": f"{item['title']} ({item['variant_title']})",
                    "metadata": {"sku": item["sku"], "product_id": item["product_id"]},
                },
                "unit_amount": int(round(float(item["unit_price"]) * 100)),
            },
            "quantity": int(item["quantity"]),
        }
        for item in cart["items"]
    ]
    return {
        "provider": "stripe_payment_link",
        "protocol": "REST",
        "endpoint": "https://api.stripe.com/v1/payment_links",
        "method": "POST",
        "body": {
            "line_items": line_items,
            "metadata": {
                "cart_id": cart["id"],
                "shopper_id": cart["shopper_id"],
                "discount_code": cart.get("discount_code") or "",
                "discount_pct": str(cart.get("discount_pct", 0.0)),
            },
            "allow_promotion_codes": True,
        },
    }


def evaluate_approval_gate(
    db: ShoppingAgentDB,
    *,
    cart: dict[str, Any],
    discount_code: str | None = None,
    discount_pct: float = 0.0,
) -> dict[str, Any] | None:
    """Return triggered approval metadata if cart/discount violates configured approval rules."""
    rules = {r["rule_type"]: r for r in db.list_approval_rules()}

    # 1. Discount percentage ceiling
    disc_rule = rules.get("discount_pct")
    max_disc = (
        float(disc_rule["threshold_value"])
        if disc_rule and disc_rule.get("enabled")
        else get_approval_max_discount_pct()
    )
    if (not disc_rule or disc_rule.get("enabled")) and discount_pct > max_disc:
        return {
            "request_type": "discount_rule",
            "triggered_rule": f"Discount {discount_pct:.0f}% exceeds {max_disc:.0f}% auto-approval cap",
            "reason": f"Shopper requested {discount_pct:.0f}% discount (code: {discount_code or 'custom'}), which exceeds the {max_disc:.0f}% ceiling.",
        }

    # 2. Custom promo code gate
    promo_rule = rules.get("custom_promo")
    if discount_code:
        code_upper = discount_code.strip().upper()
        if promo_rule and promo_rule.get("enabled") and code_upper not in AUTO_ALLOWED_PROMOS:
            return {
                "request_type": "custom_promo",
                "triggered_rule": f"Custom promo code '{code_upper}' requires human approval",
                "reason": f"Promo code '{code_upper}' is not on the auto-approved list ({', '.join(sorted(AUTO_ALLOWED_PROMOS))}).",
            }

    # 3. Spend threshold gate
    spend_rule = rules.get("spend_threshold")
    spend_limit = (
        float(spend_rule["threshold_value"])
        if spend_rule and spend_rule.get("enabled")
        else get_approval_spend_threshold()
    )
    projected_total = round(cart["subtotal"] * (1.0 - discount_pct / 100.0), 2)
    if (not spend_rule or spend_rule.get("enabled")) and projected_total > spend_limit:
        return {
            "request_type": "spend_threshold",
            "triggered_rule": f"Order total ${projected_total:.2f} exceeds ${spend_limit:.2f} spend gate",
            "reason": f"Checkout total (${projected_total:.2f}) exceeds the human approval spend threshold (${spend_limit:.2f}).",
        }

    return None


def _execute_live_or_demo_checkout(
    cart: dict[str, Any],
    *,
    provider: str,
    payload: dict[str, Any],
) -> dict[str, Any]:
    """Call live Shopify/Stripe API if configured; otherwise return dry-run payload & clearly marked test link."""
    store_url = get_store_url()
    token = uuid.uuid4().hex[:10]

    if provider == "shopify_storefront" and has_live_shopify_storefront():
        sf_token = get_env("SHOPIFY_STOREFRONT_TOKEN", "").strip()
        try:
            with httpx.Client(timeout=15.0) as client:
                resp = client.post(
                    payload["endpoint"],
                    headers={
                        "X-Shopify-Storefront-Access-Token": sf_token,
                        "Content-Type": "application/json",
                    },
                    json={"query": payload["query"], "variables": payload["variables"]},
                )
                resp.raise_for_status()
                data = resp.json()
            cart_node = (data.get("data") or {}).get("cartCreate", {}).get("cart")
            if cart_node and cart_node.get("checkoutUrl"):
                return {
                    "mode": "live",
                    "checkout_url": cart_node["checkoutUrl"],
                    "provider_response": data,
                    "payload": payload,
                }
        except Exception as exc:
            return {
                "mode": "demo_fallback",
                "warning": f"Live Shopify Storefront call failed ({exc}); returned dry-run test link.",
                "checkout_url": f"{store_url}/demo-checkout/storefront/{cart['id']}?token={token}&demo=true",
                "payload": payload,
            }

    if provider == "shopify_draft_order" and has_live_shopify_admin():
        admin_token = get_env("SHOPIFY_ADMIN_TOKEN", "").strip()
        try:
            with httpx.Client(timeout=15.0) as client:
                resp = client.post(
                    payload["endpoint"],
                    headers={
                        "X-Shopify-Access-Token": admin_token,
                        "Content-Type": "application/json",
                    },
                    json={"query": payload["query"], "variables": payload["variables"]},
                )
                resp.raise_for_status()
                data = resp.json()
            draft_node = (data.get("data") or {}).get("draftOrderCreate", {}).get("draftOrder")
            if draft_node and draft_node.get("invoiceUrl"):
                return {
                    "mode": "live",
                    "checkout_url": draft_node["invoiceUrl"],
                    "provider_response": data,
                    "payload": payload,
                }
        except Exception as exc:
            return {
                "mode": "demo_fallback",
                "warning": f"Live Shopify Admin call failed ({exc}); returned dry-run test link.",
                "checkout_url": f"{store_url}/demo-checkout/draft-order/{cart['id']}?token={token}&demo=true",
                "payload": payload,
            }

    if provider == "stripe_payment_link" and has_live_stripe():
        stripe_key = get_env("STRIPE_SECRET_KEY", "").strip()
        try:
            # Create ad-hoc Stripe price for cart total and generate a real Payment Link
            with httpx.Client(timeout=15.0) as client:
                price_resp = client.post(
                    "https://api.stripe.com/v1/prices",
                    auth=(stripe_key, ""),
                    data={
                        "currency": cart.get("currency", "USD").lower(),
                        "unit_amount": str(max(50, int(round(cart["total"] * 100)))),
                        "product_data[name]": f"Order Cart {cart['id']} ({len(cart['items'])} items)",
                    },
                )
                price_resp.raise_for_status()
                price_id = price_resp.json()["id"]
                link_resp = client.post(
                    "https://api.stripe.com/v1/payment_links",
                    auth=(stripe_key, ""),
                    data={
                        "line_items[0][price]": price_id,
                        "line_items[0][quantity]": "1",
                        "metadata[cart_id]": cart["id"],
                    },
                )
                link_resp.raise_for_status()
                link_data = link_resp.json()
            if link_data.get("url"):
                return {
                    "mode": "live",
                    "checkout_url": link_data["url"],
                    "provider_response": link_data,
                    "payload": payload,
                }
        except Exception as exc:
            return {
                "mode": "demo_fallback",
                "warning": f"Live Stripe call failed ({exc}); returned dry-run test link.",
                "checkout_url": f"https://checkout.stripe.example/test-link/{cart['id']}?token={token}&demo=true",
                "payload": payload,
            }

    # Demo / dry-run mode
    if provider == "stripe_payment_link":
        test_url = f"https://checkout.stripe.example/demo-payment-link/{cart['id']}?token={token}&demo=true"
    elif provider == "shopify_draft_order":
        test_url = f"{store_url}/demo-checkout/draft-invoice/{cart['id']}?token={token}&demo=true"
    else:
        test_url = f"{store_url}/demo-checkout/storefront-cart/{cart['id']}?token={token}&demo=true"

    return {
        "mode": "demo_dry_run",
        "note": "DEMO DRY-RUN: Exact GraphQL/REST payload prepared; configure live keys in Settings to execute.",
        "checkout_url": test_url,
        "payload": payload,
    }


def create_checkout_for_cart(
    db: ShoppingAgentDB,
    *,
    cart_id: str,
    provider: str | None = None,
    discount_code: str | None = None,
    discount_pct: float | None = None,
    bypass_approval: bool = False,
    channel: str = "web",
) -> dict[str, Any]:
    """Create a checkout link or route into the Human-in-the-Loop Approval Queue."""
    cart = db.get_cart(cart_id)
    if not cart:
        raise LookupError(f"Cart '{cart_id}' not found.")
    if not cart["items"]:
        raise ValueError("Cannot create checkout for an empty cart.")

    resolved_provider = provider or cart.get("checkout_provider") or "shopify_storefront"
    if resolved_provider not in VALID_CHECKOUT_PROVIDERS:
        raise ValueError(
            f"Invalid checkout provider '{resolved_provider}'. Choose from: {', '.join(sorted(VALID_CHECKOUT_PROVIDERS))}."
        )

    # Determine discount code & percentage
    resolved_code = discount_code.strip().upper() if discount_code else cart.get("discount_code")
    if discount_pct is not None:
        if discount_pct < 0 or discount_pct > 90:
            raise ValueError("discount_pct must be between 0 and 90.")
        resolved_pct = float(discount_pct)
    elif resolved_code and resolved_code in AUTO_ALLOWED_PROMOS:
        resolved_pct = AUTO_ALLOWED_PROMOS[resolved_code]
    else:
        resolved_pct = float(cart.get("discount_pct", 0.0))

    updated_cart = db.upsert_cart(
        {
            **cart,
            "discount_code": resolved_code,
            "discount_pct": resolved_pct,
            "checkout_provider": resolved_provider,
        }
    )

    shopper = db.get_shopper(updated_cart["shopper_id"])
    payload = build_checkout_request_payload(
        updated_cart, provider=resolved_provider, shopper=shopper
    )

    if not bypass_approval:
        gate = evaluate_approval_gate(
            db,
            cart=updated_cart,
            discount_code=resolved_code,
            discount_pct=resolved_pct,
        )
        if gate is not None:
            approval = db.create_approval(
                {
                    "conversation_id": updated_cart.get("conversation_id"),
                    "cart_id": updated_cart["id"],
                    "shopper_id": updated_cart["shopper_id"],
                    "shopper_name": (shopper or {}).get("name") or "Store Visitor",
                    "request_type": gate["request_type"],
                    "status": "pending",
                    "amount": updated_cart["total"],
                    "discount_pct": resolved_pct,
                    "promo_code": resolved_code,
                    "reason": gate["reason"],
                    "triggered_rule": gate["triggered_rule"],
                    "proposed_payload": payload,
                    "checkout_provider": resolved_provider,
                }
            )
            pending_cart = db.upsert_cart(
                {
                    **updated_cart,
                    "status": "pending_approval",
                    "checkout_payload": payload,
                    "checkout_url": None,
                }
            )
            db.log_event(
                event_type="approval_requested",
                channel=channel,
                conversation_id=updated_cart.get("conversation_id"),
                shopper_id=updated_cart["shopper_id"],
                amount=updated_cart["total"],
                metadata={"approval_id": approval["id"], "rule": gate["triggered_rule"]},
                is_demo=pending_cart["is_demo"],
            )
            return {
                "status": "pending_approval",
                "requires_approval": True,
                "approval": approval,
                "cart": pending_cart,
                "checkout_url": None,
                "checkout_payload": payload,
                "message": f"Paused for human approval: {gate['triggered_rule']}.",
            }

    result = _execute_live_or_demo_checkout(
        updated_cart, provider=resolved_provider, payload=payload
    )

    final_cart = db.upsert_cart(
        {
            **updated_cart,
            "status": "checkout_created",
            "checkout_url": result["checkout_url"],
            "checkout_payload": result,
        }
    )

    if updated_cart.get("conversation_id"):
        conv = db.get_conversation(updated_cart["conversation_id"], include_messages=False)
        if conv:
            db.update_conversation(
                conv["id"],
                {
                    "cart_id": final_cart["id"],
                    "attributed_revenue": max(float(conv["attributed_revenue"]), final_cart["total"]),
                },
            )

    db.log_event(
        event_type="checkout_created",
        channel=channel,
        conversation_id=updated_cart.get("conversation_id"),
        shopper_id=updated_cart["shopper_id"],
        amount=final_cart["total"],
        metadata={"provider": resolved_provider, "mode": result["mode"]},
        is_demo=final_cart["is_demo"],
    )

    return {
        "status": "checkout_created",
        "requires_approval": False,
        "approval": None,
        "cart": final_cart,
        "mode": result["mode"],
        "checkout_url": result["checkout_url"],
        "checkout_payload": result,
        "message": f"Checkout link ready via {resolved_provider} ({result['mode']}).",
    }
