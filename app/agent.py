"""Shopping Agent Brain: OpenAI-compatible / Anthropic tool-calling + deterministic demo engine."""

from __future__ import annotations

import json
import re
from typing import Any

import httpx

from app.catalog import search_grounded_catalog
from app.checkout import AUTO_ALLOWED_PROMOS, add_item_to_cart, create_checkout_for_cart
from app.config import (
    active_ai_provider,
    get_brand_name,
    get_env,
)
from app.db import ShoppingAgentDB

_ORDER_NUM_RE = re.compile(r"#?([A-Z]{2,4}-\d{3,6}|\d{4,6})", re.IGNORECASE)
_BUDGET_UNDER_RE = re.compile(r"(?:under|below|less than|max|budget(?:\s+of)?|<=?)\s*\$?\s*(\d{2,4})", re.IGNORECASE)
_BUDGET_RANGE_RE = re.compile(r"\$?(\d{2,4})\s*(?:-|to)\s*\$?(\d{2,4})", re.IGNORECASE)
_DISCOUNT_PCT_RE = re.compile(r"(\d{1,2})\s*%\s*(?:off|discount)?", re.IGNORECASE)
_PROMO_CODE_RE = re.compile(r"\b(?:code|promo|coupon)\s+([A-Z0-9]{4,16})\b|\b(VIP\d+|WELCOME\d+|BUNDLE\d+|CREATOR\d+)\b", re.IGNORECASE)
_RING_SIZE_RE = re.compile(r"\bring\s*(?:size\s*)?([5-9]|1[0-2])\b", re.IGNORECASE)
_APPAREL_SIZE_RE = re.compile(r"\b(?:wear|size|fit)\s*(xs|small|medium|large|xl|xxl|s|m|l)\b", re.IGNORECASE)

_SIZE_NORMALIZE = {
    "small": "S",
    "medium": "M",
    "large": "L",
    "s": "S",
    "m": "M",
    "l": "L",
    "xs": "XS",
    "xl": "XL",
    "xxl": "XXL",
}

_STYLE_KEYWORDS = [
    "waterproof",
    "sensitive skin",
    "fragrance-free",
    "dry skin",
    "minimalist",
    "gold",
    "silver",
    "organic cotton",
    "heavyweight",
    "spf",
    "merino",
    "hypoallergenic",
    "giftable",
    "travel",
]


def extract_preferences_from_text(text: str) -> dict[str, Any]:
    """Extract mem0-style shopper facts (sizes, style/skin concerns, budget) from chat text."""
    sizes: dict[str, str] = {}
    ring_m = _RING_SIZE_RE.search(text)
    if ring_m:
        sizes["ring"] = ring_m.group(1)

    app_m = _APPAREL_SIZE_RE.search(text)
    if app_m:
        raw = app_m.group(1).lower()
        sizes["apparel"] = _SIZE_NORMALIZE.get(raw, raw.upper())

    tl = text.lower()
    concerns = [kw for kw in _STYLE_KEYWORDS if kw in tl]

    budget_min: float | None = None
    budget_max: float | None = None
    range_m = _BUDGET_RANGE_RE.search(text)
    if range_m:
        low, high = float(range_m.group(1)), float(range_m.group(2))
        if low <= high:
            budget_min, budget_max = low, high
    else:
        under_m = _BUDGET_UNDER_RE.search(text)
        if under_m:
            budget_max = float(under_m.group(1))

    return {
        "size_preferences": sizes,
        "style_concerns": concerns,
        "budget_min": budget_min,
        "budget_max": budget_max,
    }


def detect_intent(text: str) -> str:
    tl = text.lower()
    if any(k in tl for k in ("human", "real person", "agent", "representative", "speak to someone", "talk to someone", "manager")):
        return "human_handoff"
    if any(k in tl for k in ("order status", "where is my order", "track my order", "tracking", "#sg-", "order #")):
        return "order_status"
    if any(k in tl for k in ("discount", "promo", "coupon", "% off", "percent off", "vip25", "welcome10", "deal")):
        return "discount_request"
    if any(k in tl for k in ("checkout", "check out", "buy now", "payment link", "pay now", "invoice")):
        return "checkout_intent"
    if any(k in tl for k in ("size", "fit", "sizing", "measurement", "chest", "length", "ring size", "true to size")):
        return "size_fit_help"
    if _BUDGET_UNDER_RE.search(text) or _BUDGET_RANGE_RE.search(text) or any(k in tl for k in ("budget", "cheap", "affordable", "under $")):
        return "budget_filter"
    if any(
        k in tl
        for k in (
            "jewelry",
            "hoop",
            "earring",
            "chain",
            "necklace",
            "ring",
            "skincare",
            "serum",
            "spf",
            "sunscreen",
            "balm",
            "hoodie",
            "jacket",
            "beanie",
            "apparel",
            "waterproof",
            "recommend",
            "looking for",
            "show me",
            "gift",
            "sensitive",
            "product",
            "catalog",
        )
    ):
        return "product_search"
    return "general"


def _infer_category(text: str) -> str | None:
    tl = text.lower()
    if any(k in tl for k in ("jewelry", "hoop", "earring", "chain", "necklace", "ring", "gold", "silver")):
        return "jewelry"
    if any(k in tl for k in ("skincare", "serum", "spf", "sunscreen", "mist", "balm", "skin", "ceramide", "barrier")):
        return "skincare"
    if any(k in tl for k in ("hoodie", "jacket", "beanie", "apparel", "outerwear", "cotton", "merino", "clothes", "wear")):
        return "apparel"
    return None


def _execute_tool(
    db: ShoppingAgentDB,
    *,
    tool_name: str,
    arguments: dict[str, Any],
    conversation: dict[str, Any],
    shopper: dict[str, Any],
    collected_products: list[dict[str, Any]],
    checkout_holder: dict[str, Any],
) -> dict[str, Any]:
    """Execute one grounded shopping tool directly against DuckDB."""
    if tool_name == "search_catalog":
        prods = search_grounded_catalog(
            db,
            query=arguments.get("query"),
            category=arguments.get("category"),
            min_price=arguments.get("min_price"),
            max_price=arguments.get("max_price"),
            tag=arguments.get("tag"),
            in_stock_only=bool(arguments.get("in_stock_only", True)),
            shopper=shopper,
            limit=int(arguments.get("limit", db.get_agent_config().get("max_recommendations", 3))),
        )
        for p in prods:
            if not any(existing["id"] == p["id"] for existing in collected_products):
                collected_products.append(p)
        return {
            "count": len(prods),
            "products": [
                {
                    "id": p["id"],
                    "title": p["title"],
                    "category": p["category"],
                    "price": p["price"],
                    "currency": p["currency"],
                    "in_stock": p["in_stock"],
                    "variants": [
                        {
                            "id": v["id"],
                            "sku": v["sku"],
                            "title": v["title"],
                            "price": v["price"],
                            "in_stock": v["in_stock"],
                            "inventory_qty": v["inventory_qty"],
                        }
                        for v in p["variants"]
                    ],
                }
                for p in prods
            ],
        }

    if tool_name == "get_product":
        pid = str(arguments.get("product_id") or "")
        prod = db.get_product(pid)
        if not prod:
            return {"error": f"Product '{pid}' does not exist in catalog."}
        if not any(existing["id"] == prod["id"] for existing in collected_products):
            collected_products.append(prod)
        return {"product": prod}

    if tool_name == "add_to_cart":
        try:
            cart = add_item_to_cart(
                db,
                shopper_id=shopper["id"],
                product_id=str(arguments.get("product_id") or ""),
                variant_id=arguments.get("variant_id"),
                quantity=int(arguments.get("quantity", 1)),
                cart_id=conversation.get("cart_id"),
                conversation_id=conversation["id"],
                channel=conversation["channel"],
            )
            conversation["cart_id"] = cart["id"]
            return {"status": "added", "cart": cart}
        except (LookupError, ValueError) as exc:
            return {"error": str(exc)}

    if tool_name == "create_checkout":
        cid = arguments.get("cart_id") or conversation.get("cart_id")
        if not cid:
            return {"error": "No active cart found. Add a verified catalog product first."}
        try:
            res = create_checkout_for_cart(
                db,
                cart_id=str(cid),
                provider=arguments.get("provider"),
                discount_code=arguments.get("discount_code"),
                discount_pct=arguments.get("discount_pct"),
                channel=conversation["channel"],
            )
            checkout_holder["result"] = res
            return {
                "status": res["status"],
                "requires_approval": res["requires_approval"],
                "checkout_url": res.get("checkout_url"),
                "message": res.get("message"),
                "approval_id": (res.get("approval") or {}).get("id"),
            }
        except (LookupError, ValueError) as exc:
            return {"error": str(exc)}

    if tool_name == "remember_preference":
        updated = db.merge_shopper_memory(
            shopper["id"],
            size_preferences=arguments.get("size_preferences"),
            style_concerns=arguments.get("style_concerns"),
            budget_min=arguments.get("budget_min"),
            budget_max=arguments.get("budget_max"),
            note=arguments.get("note"),
        )
        return {"status": "saved", "shopper_memory": updated}

    if tool_name == "request_human":
        reason = str(arguments.get("reason") or "Shopper requested a human specialist")
        db.update_conversation(
            conversation["id"],
            {"human_takeover": True, "status": "human_takeover", "intent": "human_handoff"},
        )
        db.log_event(
            event_type="human_handoff",
            channel=conversation["channel"],
            conversation_id=conversation["id"],
            shopper_id=shopper["id"],
            metadata={"reason": reason},
            is_demo=conversation.get("is_demo", True),
        )
        return {"status": "handoff_active", "reason": reason}

    if tool_name == "lookup_order":
        order_num = str(arguments.get("order_number") or "").upper().lstrip("#")
        orders = shopper.get("past_orders") or []
        if order_num:
            for o in orders:
                if o.get("order_number", "").upper().lstrip("#") == order_num:
                    return {"found": True, "order": o}
            # Also search across demo shoppers if shopper typed a known order number
            for other in db.list_shoppers():
                for o in other.get("past_orders") or []:
                    if o.get("order_number", "").upper().lstrip("#") == order_num:
                        return {"found": True, "order": o}
            return {"found": False, "message": f"Order #{order_num} was not found."}
        if orders:
            return {"found": True, "order": orders[0]}
        return {"found": False, "message": "No past orders found on this shopper profile."}

    return {"error": f"Unknown tool '{tool_name}'."}


OPENAI_TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "search_catalog",
            "description": "Search strictly verified store products by query, category (jewelry|skincare|apparel), max_price, or tag.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "category": {"type": "string", "enum": ["jewelry", "skincare", "apparel"]},
                    "max_price": {"type": "number"},
                    "min_price": {"type": "number"},
                    "tag": {"type": "string"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_product",
            "description": "Get exact details, sizing notes, and variant stock for one catalog product_id.",
            "parameters": {
                "type": "object",
                "properties": {"product_id": {"type": "string"}},
                "required": ["product_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "add_to_cart",
            "description": "Add a verified catalog product_id and variant_id to the shopper's cart.",
            "parameters": {
                "type": "object",
                "properties": {
                    "product_id": {"type": "string"},
                    "variant_id": {"type": "string"},
                    "quantity": {"type": "integer", "minimum": 1, "maximum": 20},
                },
                "required": ["product_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_checkout",
            "description": "Generate a checkout link (or submit to Purchase Approval Gate if above threshold/discount cap).",
            "parameters": {
                "type": "object",
                "properties": {
                    "provider": {
                        "type": "string",
                        "enum": ["shopify_storefront", "shopify_draft_order", "stripe_payment_link"],
                    },
                    "discount_code": {"type": "string"},
                    "discount_pct": {"type": "number"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "remember_preference",
            "description": "Save shopper size preferences, style/skin concerns, or budget range to shopper memory.",
            "parameters": {
                "type": "object",
                "properties": {
                    "size_preferences": {"type": "object"},
                    "style_concerns": {"type": "array", "items": {"type": "string"}},
                    "budget_min": {"type": "number"},
                    "budget_max": {"type": "number"},
                    "note": {"type": "string"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "request_human",
            "description": "Pause AI replies and escalate the conversation to a human specialist.",
            "parameters": {
                "type": "object",
                "properties": {"reason": {"type": "string"}},
                "required": ["reason"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "lookup_order",
            "description": "Look up order shipping status and tracking by order number.",
            "parameters": {
                "type": "object",
                "properties": {"order_number": {"type": "string"}},
            },
        },
    },
]

ANTHROPIC_TOOLS_SCHEMA = [
    {
        "name": t["function"]["name"],
        "description": t["function"]["description"],
        "input_schema": t["function"]["parameters"],
    }
    for t in OPENAI_TOOLS_SCHEMA
]


def _build_system_prompt(db: ShoppingAgentDB, shopper: dict[str, Any]) -> str:
    cfg = db.get_agent_config()
    brand = get_brand_name()
    memory_summary = {
        "name": shopper.get("name"),
        "size_preferences": shopper.get("size_preferences"),
        "style_concerns": shopper.get("style_concerns"),
        "budget_min": shopper.get("budget_min"),
        "budget_max": shopper.get("budget_max"),
    }
    return (
        f"You are the AI Shopping Agent for {brand}. "
        f"Brand voice: {cfg['brand_voice']}\n"
        f"CRITICAL GROUNDING RULE: Never invent product names, SKUs, prices, or stock levels. "
        f"Always call search_catalog or get_product before recommending products, and only quote exact tool outputs. "
        f"Always respect approval gates for high-value carts or discounts above policy.\n"
        f"Known Shopper Memory: {json.dumps(memory_summary)}"
    )


def _run_openai_agent(
    db: ShoppingAgentDB,
    *,
    message: str,
    conversation: dict[str, Any],
    shopper: dict[str, Any],
) -> dict[str, Any] | None:
    base = (get_env("OPENAI_API_BASE", "").strip() or "https://api.openai.com/v1").rstrip("/")
    key = get_env("OPENAI_API_KEY", "").strip() or "ollama"
    model = get_env("OPENAI_MODEL", "gpt-4o-mini").strip() or "gpt-4o-mini"

    messages: list[dict[str, Any]] = [{"role": "system", "content": _build_system_prompt(db, shopper)}]
    for m in (conversation.get("messages") or [])[-6:]:
        role = "user" if m["sender_type"] == "shopper" else "assistant"
        messages.append({"role": role, "content": m["body"]})
    messages.append({"role": "user", "content": message})

    tool_calls_log: list[dict[str, Any]] = []
    collected_products: list[dict[str, Any]] = []
    checkout_holder: dict[str, Any] = {}

    try:
        with httpx.Client(timeout=25.0) as client:
            for _ in range(3):
                resp = client.post(
                    f"{base}/chat/completions",
                    headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                    json={
                        "model": model,
                        "messages": messages,
                        "tools": OPENAI_TOOLS_SCHEMA,
                        "tool_choice": "auto",
                        "temperature": 0.2,
                    },
                )
                resp.raise_for_status()
                choice = resp.json()["choices"][0]["message"]
                tcalls = choice.get("tool_calls") or []
                if not tcalls:
                    reply_text = (choice.get("content") or "").strip()
                    if reply_text:
                        return {
                            "reply": reply_text,
                            "product_cards": collected_products[:3],
                            "tool_calls": tool_calls_log,
                            "checkout_result": checkout_holder.get("result"),
                            "engine": f"openai:{model}",
                        }
                    break
                messages.append(choice)
                for tc in tcalls:
                    fn = tc["function"]["name"]
                    raw_args = tc["function"].get("arguments") or "{}"
                    try:
                        args = json.loads(raw_args) if isinstance(raw_args, str) else raw_args
                    except json.JSONDecodeError:
                        args = {}
                    out = _execute_tool(
                        db,
                        tool_name=fn,
                        arguments=args,
                        conversation=conversation,
                        shopper=shopper,
                        collected_products=collected_products,
                        checkout_holder=checkout_holder,
                    )
                    tool_calls_log.append({"tool": fn, "args": args})
                    messages.append(
                        {
                            "role": "tool",
                            "tool_call_id": tc["id"],
                            "content": json.dumps(out),
                        }
                    )
    except Exception:
        return None
    return None


def _run_anthropic_agent(
    db: ShoppingAgentDB,
    *,
    message: str,
    conversation: dict[str, Any],
    shopper: dict[str, Any],
) -> dict[str, Any] | None:
    key = get_env("ANTHROPIC_API_KEY", "").strip()
    model = get_env("ANTHROPIC_MODEL", "claude-3-5-haiku-latest").strip() or "claude-3-5-haiku-latest"
    if not key:
        return None

    messages: list[dict[str, Any]] = []
    for m in (conversation.get("messages") or [])[-6:]:
        role = "user" if m["sender_type"] == "shopper" else "assistant"
        messages.append({"role": role, "content": m["body"]})
    messages.append({"role": "user", "content": message})

    tool_calls_log: list[dict[str, Any]] = []
    collected_products: list[dict[str, Any]] = []
    checkout_holder: dict[str, Any] = {}

    try:
        with httpx.Client(timeout=25.0) as client:
            for _ in range(3):
                resp = client.post(
                    "https://api.anthropic.com/v1/messages",
                    headers={
                        "x-api-key": key,
                        "anthropic-version": "2023-06-01",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": model,
                        "max_tokens": 700,
                        "system": _build_system_prompt(db, shopper),
                        "tools": ANTHROPIC_TOOLS_SCHEMA,
                        "messages": messages,
                    },
                )
                resp.raise_for_status()
                body = resp.json()
                blocks = body.get("content") or []
                tool_uses = [b for b in blocks if b.get("type") == "tool_use"]
                if not tool_uses:
                    text_parts = [b.get("text", "") for b in blocks if b.get("type") == "text"]
                    reply_text = "\n".join(t.strip() for t in text_parts if t.strip())
                    if reply_text:
                        return {
                            "reply": reply_text,
                            "product_cards": collected_products[:3],
                            "tool_calls": tool_calls_log,
                            "checkout_result": checkout_holder.get("result"),
                            "engine": f"anthropic:{model}",
                        }
                    break
                messages.append({"role": "assistant", "content": blocks})
                tool_results = []
                for tu in tool_uses:
                    fn = tu["name"]
                    args = tu.get("input") or {}
                    out = _execute_tool(
                        db,
                        tool_name=fn,
                        arguments=args,
                        conversation=conversation,
                        shopper=shopper,
                        collected_products=collected_products,
                        checkout_holder=checkout_holder,
                    )
                    tool_calls_log.append({"tool": fn, "args": args})
                    tool_results.append(
                        {
                            "type": "tool_result",
                            "tool_use_id": tu["id"],
                            "content": json.dumps(out),
                        }
                    )
                messages.append({"role": "user", "content": tool_results})
    except Exception:
        return None
    return None


def _run_deterministic_agent(
    db: ShoppingAgentDB,
    *,
    message: str,
    conversation: dict[str, Any],
    shopper: dict[str, Any],
    extracted_memory: dict[str, Any],
    intent: str,
) -> dict[str, Any]:
    """Deterministic, strictly catalog-grounded shopping agent brain for instant demo mode."""
    tool_calls_log: list[dict[str, Any]] = []
    collected_products: list[dict[str, Any]] = []
    checkout_holder: dict[str, Any] = {}
    cfg = db.get_agent_config()
    max_recs = int(cfg.get("max_recommendations", 3))

    # 1. Human Handoff
    if intent == "human_handoff":
        args = {"reason": f"Shopper requested human support: {message[:120]}"}
        _execute_tool(
            db,
            tool_name="request_human",
            arguments=args,
            conversation=conversation,
            shopper=shopper,
            collected_products=collected_products,
            checkout_holder=checkout_holder,
        )
        tool_calls_log.append({"tool": "request_human", "args": args})
        return {
            "reply": (
                "I've paused automated replies and handed this conversation to a human specialist. "
                "Your preferences and active cart have been attached so you won't need to repeat yourself."
            ),
            "product_cards": [],
            "tool_calls": tool_calls_log,
            "checkout_result": None,
            "engine": "deterministic_demo",
        }

    # 2. Order Status Lookup
    if intent == "order_status":
        om = _ORDER_NUM_RE.search(message)
        order_num = om.group(1) if om else ""
        args = {"order_number": order_num}
        res = _execute_tool(
            db,
            tool_name="lookup_order",
            arguments=args,
            conversation=conversation,
            shopper=shopper,
            collected_products=collected_products,
            checkout_holder=checkout_holder,
        )
        tool_calls_log.append({"tool": "lookup_order", "args": args})
        if res.get("found"):
            order = res["order"]
            items_str = ", ".join(f"{i['qty']}x {i['title']}" for i in order.get("items", []))
            return {
                "reply": (
                    f"Order {order['order_number']} is currently **{order['status']}** via {order['carrier']} "
                    f"(Tracking: `{order['tracking_number']}`). ETA: {order['eta']}. "
                    f"Items: {items_str} (${float(order['total']):.2f}). "
                    "Need a shipping upgrade or exchange? Ask for a human specialist anytime."
                ),
                "product_cards": [],
                "tool_calls": tool_calls_log,
                "checkout_result": None,
                "engine": "deterministic_demo",
            }
        return {
            "reply": (
                "I couldn't find that order number on your profile yet. "
                "Try sharing your order number like `#SG-1042` or your checkout email and I'll look it up immediately."
            ),
            "product_cards": [],
            "tool_calls": tool_calls_log,
            "checkout_result": None,
            "engine": "deterministic_demo",
        }

    # 3. Discount Request (routes through Approval Gate when > ceiling or custom code)
    if intent == "discount_request":
        pct_m = _DISCOUNT_PCT_RE.search(message)
        code_m = _PROMO_CODE_RE.search(message)
        req_pct = float(pct_m.group(1)) if pct_m else None
        req_code = (code_m.group(1) or code_m.group(2)).upper() if code_m else None

        cart_id = conversation.get("cart_id")
        if not cart_id:
            # Find relevant product so we can illustrate or let them add
            prods = search_grounded_catalog(
                db, query=message, category=_infer_category(message), shopper=shopper, limit=2
            )
            collected_products.extend(prods)
            tool_calls_log.append({"tool": "search_catalog", "args": {"query": message}})

        if cart_id and (req_pct is not None or req_code is not None):
            args = {
                "cart_id": cart_id,
                "discount_code": req_code or f"CUSTOM{int(req_pct or 20)}",
                "discount_pct": req_pct,
                "provider": cfg.get("default_checkout_provider", "shopify_storefront"),
            }
            res = _execute_tool(
                db,
                tool_name="create_checkout",
                arguments=args,
                conversation=conversation,
                shopper=shopper,
                collected_products=collected_products,
                checkout_holder=checkout_holder,
            )
            tool_calls_log.append({"tool": "create_checkout", "args": args})
            if res.get("requires_approval"):
                return {
                    "reply": (
                        f"Your discount request ({args['discount_code']}) requires quick team review under our Purchase Approval Gate: "
                        f"{res['message']} Once approved in the Approval Queue, your discounted checkout link will be sent right away."
                    ),
                    "product_cards": collected_products[:max_recs],
                    "tool_calls": tool_calls_log,
                    "checkout_result": checkout_holder.get("result"),
                    "engine": "deterministic_demo",
                }
            if res.get("checkout_url"):
                return {
                    "reply": f"Applied {args['discount_code']} to your cart! Your checkout link is ready: {res['checkout_url']}",
                    "product_cards": collected_products[:max_recs],
                    "tool_calls": tool_calls_log,
                    "checkout_result": checkout_holder.get("result"),
                    "engine": "deterministic_demo",
                }

        auto_list = ", ".join(f"{k} ({int(v)}% off)" for k, v in AUTO_ALLOWED_PROMOS.items())
        return {
            "reply": (
                f"I can automatically apply {auto_list} at checkout. "
                "Any higher percentage or custom VIP promo code is routed to our Human Approval Queue for sign-off. "
                "Add an item to your cart below and tell me which code you'd like to test!"
            ),
            "product_cards": collected_products[:max_recs],
            "tool_calls": tool_calls_log,
            "checkout_result": checkout_holder.get("result"),
            "engine": "deterministic_demo",
        }

    # 4. Checkout Intent
    if intent == "checkout_intent":
        cart_id = conversation.get("cart_id")
        if not cart_id:
            # Auto-find best matching product if shopper named one
            prods = search_grounded_catalog(
                db, query=message, category=_infer_category(message), shopper=shopper, limit=2
            )
            collected_products.extend(prods)
            tool_calls_log.append({"tool": "search_catalog", "args": {"query": message}})
            return {
                "reply": (
                    "Your cart is empty right now — pick a variant and click **Add to Cart** or **Checkout Now** on any verified catalog card below:"
                ),
                "product_cards": collected_products[:max_recs],
                "tool_calls": tool_calls_log,
                "checkout_result": None,
                "engine": "deterministic_demo",
            }
        provider = cfg.get("default_checkout_provider", "shopify_storefront")
        if "stripe" in message.lower():
            provider = "stripe_payment_link"
        elif "draft" in message.lower() or "invoice" in message.lower():
            provider = "shopify_draft_order"
        args = {"cart_id": cart_id, "provider": provider}
        res = _execute_tool(
            db,
            tool_name="create_checkout",
            arguments=args,
            conversation=conversation,
            shopper=shopper,
            collected_products=collected_products,
            checkout_holder=checkout_holder,
        )
        tool_calls_log.append({"tool": "create_checkout", "args": args})
        if res.get("requires_approval"):
            return {
                "reply": (
                    f"This checkout was paused by our Purchase Approval Gate: {res['message']} "
                    "Approve or reject it in the **Approval Queue** tab to release the checkout link."
                ),
                "product_cards": [],
                "tool_calls": tool_calls_log,
                "checkout_result": checkout_holder.get("result"),
                "engine": "deterministic_demo",
            }
        return {
            "reply": f"Your checkout link is ready via **{provider}**: {res.get('checkout_url')}",
            "product_cards": [],
            "tool_calls": tool_calls_log,
            "checkout_result": checkout_holder.get("result"),
            "engine": "deterministic_demo",
        }

    # 5. Size & Fit Help / Budget Filter / Product Search / General
    category = _infer_category(message)
    max_price = extracted_memory.get("budget_max")
    min_price = extracted_memory.get("budget_min")
    if max_price is None and intent == "budget_filter":
        max_price = shopper.get("budget_max")

    search_args: dict[str, Any] = {"query": message, "limit": max_recs}
    if category:
        search_args["category"] = category
    if max_price is not None:
        search_args["max_price"] = max_price
    if min_price is not None:
        search_args["min_price"] = min_price

    _execute_tool(
        db,
        tool_name="search_catalog",
        arguments=search_args,
        conversation=conversation,
        shopper=shopper,
        collected_products=collected_products,
        checkout_holder=checkout_holder,
    )
    tool_calls_log.append({"tool": "search_catalog", "args": search_args})

    memory_bits = []
    if extracted_memory.get("size_preferences"):
        sizes_txt = ", ".join(f"{k}: {v}" for k, v in extracted_memory["size_preferences"].items())
        memory_bits.append(f"saved your size ({sizes_txt})")
    if extracted_memory.get("style_concerns"):
        memory_bits.append(f"noted preferences ({', '.join(extracted_memory['style_concerns'][:3])})")
    if max_price is not None:
        memory_bits.append(f"filtered under ${max_price:.0f}")

    mem_prefix = f"I {' & '.join(memory_bits)} to your shopper profile. " if memory_bits else ""

    if intent == "size_fit_help" and collected_products:
        notes = []
        for p in collected_products[:2]:
            sn = (p.get("attributes") or {}).get("sizing_notes")
            if sn:
                notes.append(f"**{p['title']}** (${p['price']:.2f}): {sn}")
        sizing_detail = " ".join(notes) if notes else "All variants shown below reflect live synced inventory."
        return {
            "reply": f"{mem_prefix}{sizing_detail} Pick your size directly on the product cards below:",
            "product_cards": collected_products[:max_recs],
            "tool_calls": tool_calls_log,
            "checkout_result": None,
            "engine": "deterministic_demo",
        }

    if collected_products:
        names = ", ".join(f"{p['title']} (${p['price']:.2f})" for p in collected_products[:max_recs])
        return {
            "reply": (
                f"{mem_prefix}Here are the top in-stock matches strictly from our synced catalog: {names}. "
                "Select a variant below to add straight to your cart or generate a checkout link."
            ),
            "product_cards": collected_products[:max_recs],
            "tool_calls": tool_calls_log,
            "checkout_result": None,
            "engine": "deterministic_demo",
        }

    return {
        "reply": (
            f"{mem_prefix}I didn't find an exact in-stock catalog match for that filter. "
            "Try asking for waterproof gold jewelry, sensitive-skin skincare, organic cotton hoodies, or a budget under $100."
        ),
        "product_cards": [],
        "tool_calls": tool_calls_log,
        "checkout_result": None,
        "engine": "deterministic_demo",
    }


def handle_chat_turn(
    db: ShoppingAgentDB,
    *,
    message: str,
    conversation_id: str | None = None,
    shopper_id: str | None = None,
    shopper_name: str | None = None,
    shopper_email: str | None = None,
    shopper_phone: str | None = None,
    shopper_handle: str | None = None,
    channel: str = "web",
    external_thread_id: str | None = None,
) -> dict[str, Any]:
    """Process one inbound shopper turn across Web widget, Storefront Simulator, IG DM, or WhatsApp."""
    clean_msg = message.strip()
    if not clean_msg:
        raise ValueError("Message cannot be blank.")

    # Resolve or create shopper
    shopper = db.get_shopper(shopper_id) if shopper_id else None
    if shopper is None:
        shopper = db.find_shopper_by_identity(
            email=shopper_email, phone=shopper_phone, handle=shopper_handle
        )
    if shopper is None:
        shopper = db.create_shopper(
            {
                "name": (shopper_name or "Store Visitor").strip(),
                "email": shopper_email,
                "phone": shopper_phone,
                "handle": shopper_handle,
                "channel_ids": {channel: external_thread_id or "session"},
                "is_demo": True,
            }
        )

    # Resolve or create conversation
    conversation = (
        db.get_conversation(conversation_id, include_messages=True) if conversation_id else None
    )
    created_new_conv = False
    if conversation is None:
        conversation = db.create_conversation(
            {
                "shopper_id": shopper["id"],
                "shopper_name": shopper["name"],
                "channel": channel,
                "external_thread_id": external_thread_id,
                "status": "active",
                "human_takeover": False,
                "intent": detect_intent(clean_msg),
                "is_demo": True,
            }
        )
        created_new_conv = True
        db.log_event(
            event_type="conversation_started",
            channel=channel,
            conversation_id=conversation["id"],
            shopper_id=shopper["id"],
            is_demo=True,
        )

    # Record shopper message
    shopper_msg = db.add_message(
        conversation["id"],
        sender_type="shopper",
        sender_name=shopper["name"],
        body=clean_msg,
    )

    # Auto-extract shopper memory (mem0-style)
    cfg = db.get_agent_config()
    extracted = extract_preferences_from_text(clean_msg)
    memory_updated = False
    if cfg.get("auto_extract_memory", True) and (
        extracted["size_preferences"]
        or extracted["style_concerns"]
        or extracted["budget_min"] is not None
        or extracted["budget_max"] is not None
    ):
        updated_shopper = db.merge_shopper_memory(
            shopper["id"],
            size_preferences=extracted["size_preferences"],
            style_concerns=extracted["style_concerns"],
            budget_min=extracted["budget_min"],
            budget_max=extracted["budget_max"],
        )
        if updated_shopper:
            shopper = updated_shopper
            memory_updated = True

    # Respect human takeover toggle
    if conversation.get("human_takeover"):
        refreshed = db.get_conversation(conversation["id"], include_messages=True)
        return {
            "conversation": refreshed,
            "shopper": shopper,
            "shopper_message": shopper_msg,
            "agent_message": None,
            "cart": db.get_cart(conversation["cart_id"]) if conversation.get("cart_id") else None,
            "human_takeover": True,
            "memory_updated": memory_updated,
            "engine": "human_takeover_paused",
            "created_conversation": created_new_conv,
        }

    intent = detect_intent(clean_msg)
    db.update_conversation(conversation["id"], {"intent": intent})

    # Choose AI provider (OpenAI-compatible -> Anthropic -> Deterministic fallback)
    provider = active_ai_provider()
    result: dict[str, Any] | None = None
    if provider == "openai":
        result = _run_openai_agent(db, message=clean_msg, conversation=conversation, shopper=shopper)
    elif provider == "anthropic":
        result = _run_anthropic_agent(db, message=clean_msg, conversation=conversation, shopper=shopper)

    if result is None:
        result = _run_deterministic_agent(
            db,
            message=clean_msg,
            conversation=conversation,
            shopper=shopper,
            extracted_memory=extracted,
            intent=intent,
        )

    # Strictly re-hydrate product cards from DuckDB so no hallucinated SKU/price is ever possible
    verified_cards: list[dict[str, Any]] = []
    for card in result.get("product_cards") or []:
        fresh = db.get_product(card["id"]) if isinstance(card, dict) and card.get("id") else None
        if fresh:
            verified_cards.append(fresh)
            db.log_event(
                event_type="card_impression",
                channel=channel,
                conversation_id=conversation["id"],
                shopper_id=shopper["id"],
                product_id=fresh["id"],
                is_demo=fresh.get("is_demo", True),
            )

    checkout_res = result.get("checkout_result")
    approval_id = (checkout_res.get("approval") or {}).get("id") if isinstance(checkout_res, dict) else None
    checkout_payload = (
        checkout_res.get("checkout_payload") if isinstance(checkout_res, dict) else None
    )

    outbound_preview = None
    if channel in ("instagram_dm", "whatsapp"):
        outbound_preview = build_channel_outbound_preview(
            channel=channel,
            recipient=shopper.get("handle") or shopper.get("phone") or shopper["name"],
            text=result["reply"],
            product_cards=verified_cards,
        )

    agent_msg = db.add_message(
        conversation["id"],
        sender_type="agent",
        sender_name=f"{get_brand_name()} Shopping Agent",
        body=result["reply"],
        product_cards=verified_cards,
        tool_calls=result.get("tool_calls") or [],
        checkout_payload=checkout_payload,
        approval_id=approval_id,
        outbound_preview=outbound_preview,
    )

    refreshed_conv = db.get_conversation(conversation["id"], include_messages=True)
    active_cart = (
        db.get_cart(refreshed_conv["cart_id"])
        if refreshed_conv and refreshed_conv.get("cart_id")
        else None
    )
    return {
        "conversation": refreshed_conv,
        "shopper": db.get_shopper(shopper["id"]),
        "shopper_message": shopper_msg,
        "agent_message": agent_msg,
        "cart": active_cart,
        "human_takeover": bool(refreshed_conv and refreshed_conv.get("human_takeover")),
        "memory_updated": memory_updated,
        "extracted_memory": extracted,
        "checkout_result": checkout_res,
        "outbound_preview": outbound_preview,
        "engine": result.get("engine", "deterministic_demo"),
        "created_conversation": created_new_conv,
    }


def build_channel_outbound_preview(
    *,
    channel: str,
    recipient: str,
    text: str,
    product_cards: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Construct dry-run outbound payload for Instagram DM or WhatsApp Cloud API."""
    card_summary = [
        {"title": p["title"], "price": p["price"], "id": p["id"]} for p in (product_cards or [])
    ]
    if channel == "whatsapp":
        phone_id = get_env("WHATSAPP_PHONE_NUMBER_ID", "").strip() or "<WHATSAPP_PHONE_NUMBER_ID>"
        return {
            "channel": "whatsapp",
            "mode": "dry_run",
            "endpoint": f"https://graph.facebook.com/v21.0/{phone_id}/messages",
            "payload": {
                "messaging_product": "whatsapp",
                "to": recipient,
                "type": "text",
                "text": {"preview_url": True, "body": text},
                "attached_cards": card_summary,
            },
        }
    page_id = get_env("META_PAGE_ID", "").strip() or "<META_PAGE_ID>"
    return {
        "channel": "instagram_dm",
        "mode": "dry_run",
        "endpoint": f"https://graph.facebook.com/v21.0/{page_id}/messages",
        "payload": {
            "recipient": {"id": recipient},
            "messaging_type": "RESPONSE",
            "message": {"text": text, "quick_products": card_summary},
        },
    }
