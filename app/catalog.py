"""Strictly-grounded catalog service, inline SVG product art, and Shopify catalog sync."""

from __future__ import annotations

import base64
import html
import re
from typing import Any

import httpx

from app.config import (
    get_currency,
    get_env,
    has_live_shopify_admin,
    has_live_shopify_storefront,
)
from app.db import ShoppingAgentDB


def make_product_svg_uri(
    *,
    title: str,
    category: str,
    accent: str = "#10b981",
    secondary: str = "#064e3b",
    motif: str = "hoops",
) -> str:
    """Create a crisp self-contained inline SVG data URI (no external image hosts)."""
    safe_title = html.escape(title[:26])
    safe_cat = html.escape(category.upper())

    shapes = {
        "hoops": (
            f'<circle cx="140" cy="112" r="40" fill="none" stroke="{accent}" stroke-width="10"/>'
            f'<circle cx="182" cy="126" r="36" fill="none" stroke="#f5d08a" stroke-width="9"/>'
            f'<circle cx="140" cy="72" r="4" fill="#ffffff" opacity="0.85"/>'
        ),
        "chain": (
            f'<path d="M90 78 C110 155, 210 155, 230 78" fill="none" stroke="#f5d08a" stroke-width="8" stroke-linecap="round"/>'
            f'<path d="M108 92 C125 142, 195 142, 212 92" fill="none" stroke="{accent}" stroke-width="5" stroke-linecap="round"/>'
            f'<polygon points="160,136 168,148 160,160 152,148" fill="#f5d08a"/>'
        ),
        "ring": (
            f'<ellipse cx="160" cy="122" rx="44" ry="30" fill="none" stroke="#f5d08a" stroke-width="11"/>'
            f'<rect x="138" y="84" width="44" height="22" rx="8" fill="{accent}" stroke="#fde68a" stroke-width="3"/>'
        ),
        "serum": (
            f'<rect x="132" y="88" width="56" height="82" rx="14" fill="{secondary}" stroke="{accent}" stroke-width="3"/>'
            f'<rect x="147" y="64" width="26" height="24" rx="4" fill="#27272a" stroke="#52525b" stroke-width="2"/>'
            f'<rect x="155" y="48" width="10" height="18" rx="4" fill="{accent}"/>'
            f'<rect x="142" y="114" width="36" height="32" rx="4" fill="#18181b" stroke="{accent}" stroke-opacity="0.5"/>'
        ),
        "mist": (
            f'<rect x="134" y="82" width="52" height="88" rx="18" fill="{secondary}" stroke="{accent}" stroke-width="3"/>'
            f'<rect x="146" y="60" width="28" height="22" rx="5" fill="#27272a"/>'
            f'<circle cx="160" cy="126" r="16" fill="{accent}" fill-opacity="0.25" stroke="{accent}" stroke-width="2"/>'
        ),
        "balm": (
            f'<rect x="116" y="106" width="88" height="58" rx="16" fill="{secondary}" stroke="{accent}" stroke-width="3"/>'
            f'<rect x="122" y="88" width="76" height="20" rx="6" fill="#27272a" stroke="#52525b" stroke-width="2"/>'
            f'<line x1="136" y1="135" x2="184" y2="135" stroke="{accent}" stroke-width="3" stroke-linecap="round"/>'
        ),
        "hoodie": (
            f'<path d="M116 84 L138 68 Q160 80 182 68 L204 84 L220 132 L198 140 L190 112 L190 168 L130 168 L130 112 L122 140 L100 132 Z" '
            f'fill="{secondary}" stroke="{accent}" stroke-width="3" stroke-linejoin="round"/>'
            f'<line x1="152" y1="84" x2="152" y2="112" stroke="#e4e4e7" stroke-width="2.5" stroke-linecap="round"/>'
            f'<line x1="168" y1="84" x2="168" y2="112" stroke="#e4e4e7" stroke-width="2.5" stroke-linecap="round"/>'
        ),
        "jacket": (
            f'<path d="M112 82 L140 66 L160 76 L180 66 L208 82 L222 142 L198 148 L192 110 L192 170 L128 170 L128 110 L122 148 L98 142 Z" '
            f'fill="{secondary}" stroke="{accent}" stroke-width="3" stroke-linejoin="round"/>'
            f'<line x1="160" y1="76" x2="160" y2="170" stroke="{accent}" stroke-width="2.5"/>'
            f'<rect x="136" y="128" width="16" height="16" rx="2" fill="none" stroke="#a1a1aa" stroke-width="2"/>'
            f'<rect x="168" y="128" width="16" height="16" rx="2" fill="none" stroke="#a1a1aa" stroke-width="2"/>'
        ),
        "beanie": (
            f'<path d="M114 134 C114 82, 206 82, 206 134 Z" fill="{secondary}" stroke="{accent}" stroke-width="3"/>'
            f'<rect x="108" y="130" width="104" height="28" rx="10" fill="#1f2937" stroke="{accent}" stroke-width="3"/>'
            f'<line x1="130" y1="134" x2="130" y2="154" stroke="{accent}" stroke-opacity="0.5" stroke-width="2"/>'
            f'<line x1="160" y1="134" x2="160" y2="154" stroke="{accent}" stroke-opacity="0.5" stroke-width="2"/>'
            f'<line x1="190" y1="134" x2="190" y2="154" stroke="{accent}" stroke-opacity="0.5" stroke-width="2"/>'
        ),
    }

    artwork = shapes.get(motif, shapes["hoops"])
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 220" width="320" height="220">'
        "<defs>"
        '<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0%" stop-color="#111116"/>'
        '<stop offset="100%" stop-color="#18181f"/>'
        "</linearGradient>"
        "</defs>"
        '<rect width="320" height="220" rx="16" fill="url(#bg)"/>'
        f'<circle cx="160" cy="112" r="76" fill="{accent}" fill-opacity="0.08"/>'
        f"{artwork}"
        f'<text x="16" y="28" fill="{accent}" font-family="Inter,system-ui,sans-serif" font-size="11" font-weight="600" letter-spacing="1.4">{safe_cat}</text>'
        f'<text x="16" y="204" fill="#d4d4d8" font-family="Inter,system-ui,sans-serif" font-size="12" font-weight="500">{safe_title}</text>'
        "</svg>"
    )
    encoded = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return f"data:image/svg+xml;base64,{encoded}"


def slugify_handle(title: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return slug or "product"


def verify_product_and_variant(
    db: ShoppingAgentDB,
    *,
    product_id: str,
    variant_id: str | None = None,
    quantity: int = 1,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Strictly verify product, variant, price, and stock against the synced catalog."""
    if quantity < 1 or quantity > 50:
        raise ValueError("Quantity must be between 1 and 50.")

    product = db.get_product(product_id)
    if not product:
        raise LookupError(f"Product '{product_id}' was not found in the synced catalog.")

    variants = product.get("variants") or []
    if not variants:
        raise ValueError(f"Product '{product['title']}' has no purchasable variants.")

    selected = None
    if variant_id:
        for v in variants:
            if v.get("id") == variant_id or v.get("sku") == variant_id:
                selected = v
                break
        if selected is None:
            raise LookupError(
                f"Variant '{variant_id}' does not exist on product '{product['title']}'."
            )
    else:
        # Pick first in-stock variant by default
        for v in variants:
            if int(v.get("inventory_qty", 0)) > 0:
                selected = v
                break
        if selected is None:
            selected = variants[0]

    avail = int(selected.get("inventory_qty", 0))
    if avail <= 0 or not selected.get("in_stock", avail > 0):
        raise ValueError(
            f"Variant '{selected.get('title', selected.get('sku'))}' of '{product['title']}' is currently out of stock."
        )
    if quantity > avail:
        raise ValueError(
            f"Only {avail} units of '{product['title']} ({selected.get('title')})' are currently in stock."
        )

    return product, selected


def search_grounded_catalog(
    db: ShoppingAgentDB,
    *,
    query: str | None = None,
    category: str | None = None,
    min_price: float | None = None,
    max_price: float | None = None,
    tag: str | None = None,
    in_stock_only: bool = True,
    shopper: dict[str, Any] | None = None,
    limit: int = 3,
) -> list[dict[str, Any]]:
    """Search the synced catalog and score matches using shopper memory preferences."""
    candidates = db.list_products(
        q=query,
        category=category,
        min_price=min_price,
        max_price=max_price,
        in_stock_only=in_stock_only,
        tag=tag,
    )
    # If strict query returned nothing, relax query but keep category/budget filters
    if not candidates and query:
        candidates = db.list_products(
            category=category,
            min_price=min_price,
            max_price=max_price,
            in_stock_only=in_stock_only,
        )

    query_tokens = [tok.lower() for tok in re.findall(r"[a-zA-Z0-9]+", query or "") if len(tok) >= 2]
    concerns = [str(c).lower() for c in (shopper or {}).get("style_concerns", [])]
    sizes = (shopper or {}).get("size_preferences", {})
    budget_max = (shopper or {}).get("budget_max")

    scored: list[tuple[float, dict[str, Any]]] = []
    for p in candidates:
        score = 0.0
        haystack = " ".join(
            [
                p["title"],
                p["category"],
                p["description"],
                " ".join(str(t) for t in p["tags"]),
                " ".join(f"{k} {v}" for k, v in p["attributes"].items()),
            ]
        ).lower()
        for tok in query_tokens:
            if tok in p["title"].lower():
                score += 4.0
            elif tok in p["category"].lower():
                score += 3.0
            elif tok in haystack:
                score += 2.0
        for concern in concerns:
            if concern in haystack:
                score += 1.5
        if budget_max is not None and p["price"] <= float(budget_max):
            score += 1.0
        # Boost if preferred size variant is in stock
        if sizes:
            pref_vals = {str(v).lower() for v in sizes.values()}
            for v in p["variants"]:
                if v.get("in_stock") and str(v.get("option_value", "")).lower() in pref_vals:
                    score += 1.25
                    break
        if p["in_stock"]:
            score += 0.5
        scored.append((score, p))

    scored.sort(key=lambda pair: (-pair[0], pair[1]["price"]))
    return [item[1] for item in scored[: max(1, min(limit, 12))]]


def _guess_motif(category: str, title: str) -> str:
    tl = title.lower()
    if "ring" in tl:
        return "ring"
    if "chain" in tl or "necklace" in tl:
        return "chain"
    if "hoop" in tl or "earring" in tl or category == "jewelry":
        return "hoops"
    if "mist" in tl or "spf" in tl or "spray" in tl:
        return "mist"
    if "balm" in tl or "cream" in tl:
        return "balm"
    if "serum" in tl or category == "skincare":
        return "serum"
    if "jacket" in tl:
        return "jacket"
    if "beanie" in tl or "hat" in tl:
        return "beanie"
    return "hoodie"


def sync_shopify_catalog(db: ShoppingAgentDB) -> dict[str, Any]:
    """Sync products from Shopify Admin or Storefront GraphQL API; clearly report demo fallback."""
    domain = get_env("SHOPIFY_SHOP_DOMAIN", "").strip()
    version = get_env("SHOPIFY_API_VERSION", "2025-01").strip() or "2025-01"

    if has_live_shopify_admin():
        token = get_env("SHOPIFY_ADMIN_TOKEN", "").strip()
        url = f"https://{domain}/admin/api/{version}/graphql.json"
        query = """
        query SyncCatalog {
          products(first: 25) {
            edges {
              node {
                id
                handle
                title
                productType
                description
                tags
                variants(first: 10) {
                  edges {
                    node {
                      id
                      title
                      sku
                      price
                      compareAtPrice
                      inventoryQuantity
                    }
                  }
                }
              }
            }
          }
        }
        """
        try:
            with httpx.Client(timeout=15.0) as client:
                resp = client.post(
                    url,
                    headers={"X-Shopify-Access-Token": token, "Content-Type": "application/json"},
                    json={"query": query},
                )
                resp.raise_for_status()
                body = resp.json()
            edges = body.get("data", {}).get("products", {}).get("edges", [])
            synced = 0
            for edge in edges:
                node = edge.get("node", {})
                v_edges = node.get("variants", {}).get("edges", [])
                variants = []
                prices = []
                for ve in v_edges:
                    vn = ve.get("node", {})
                    price_val = float(vn.get("price") or 0.0)
                    prices.append(price_val)
                    qty = int(vn.get("inventoryQuantity") or 0)
                    variants.append(
                        {
                            "id": vn.get("id", f"var_{synced}"),
                            "sku": vn.get("sku") or f"SHP-{synced+1}",
                            "title": vn.get("title") or "Default",
                            "option_name": "Option",
                            "option_value": vn.get("title") or "Default",
                            "price": price_val,
                            "inventory_qty": max(0, qty),
                            "in_stock": qty > 0,
                        }
                    )
                if not variants:
                    continue
                cat = (node.get("productType") or "general").lower()
                if cat not in {"jewelry", "skincare", "apparel", "accessories"}:
                    cat = "general"
                title = node.get("title") or "Shopify Product"
                db.upsert_product(
                    {
                        "id": f"shp_{node.get('handle') or synced}",
                        "handle": node.get("handle") or slugify_handle(title),
                        "title": title,
                        "category": cat,
                        "description": node.get("description") or "Synced from Shopify Admin API.",
                        "price": min(prices) if prices else 0.0,
                        "currency": get_currency(),
                        "image_svg_uri": make_product_svg_uri(
                            title=title, category=cat, motif=_guess_motif(cat, title)
                        ),
                        "tags": node.get("tags") or [],
                        "attributes": {"source": "shopify_admin"},
                        "variants": variants,
                        "source": "shopify",
                        "shopify_gid": node.get("id"),
                        "is_demo": False,
                    }
                )
                synced += 1
            return {
                "mode": "live",
                "provider": "shopify_admin",
                "synced_count": synced,
                "message": f"Synced {synced} products from {domain} via Shopify Admin API.",
            }
        except Exception as exc:
            return {
                "mode": "live_error",
                "provider": "shopify_admin",
                "synced_count": 0,
                "message": f"Shopify Admin sync failed: {exc}",
            }

    if has_live_shopify_storefront():
        token = get_env("SHOPIFY_STOREFRONT_TOKEN", "").strip()
        url = f"https://{domain}/api/{version}/graphql.json"
        query = """
        query SyncStorefrontCatalog {
          products(first: 25) {
            edges {
              node {
                id
                handle
                title
                productType
                description
                tags
                variants(first: 10) {
                  edges {
                    node {
                      id
                      title
                      sku
                      availableForSale
                      price { amount currencyCode }
                    }
                  }
                }
              }
            }
          }
        }
        """
        try:
            with httpx.Client(timeout=15.0) as client:
                resp = client.post(
                    url,
                    headers={
                        "X-Shopify-Storefront-Access-Token": token,
                        "Content-Type": "application/json",
                    },
                    json={"query": query},
                )
                resp.raise_for_status()
                body = resp.json()
            edges = body.get("data", {}).get("products", {}).get("edges", [])
            synced = 0
            for edge in edges:
                node = edge.get("node", {})
                v_edges = node.get("variants", {}).get("edges", [])
                variants = []
                prices = []
                for ve in v_edges:
                    vn = ve.get("node", {})
                    price_val = float((vn.get("price") or {}).get("amount") or 0.0)
                    prices.append(price_val)
                    avail = bool(vn.get("availableForSale", True))
                    variants.append(
                        {
                            "id": vn.get("id", f"sf_{synced}"),
                            "sku": vn.get("sku") or f"SF-{synced+1}",
                            "title": vn.get("title") or "Default",
                            "option_name": "Option",
                            "option_value": vn.get("title") or "Default",
                            "price": price_val,
                            "inventory_qty": 25 if avail else 0,
                            "in_stock": avail,
                        }
                    )
                if not variants:
                    continue
                cat = (node.get("productType") or "general").lower()
                if cat not in {"jewelry", "skincare", "apparel", "accessories"}:
                    cat = "general"
                title = node.get("title") or "Shopify Product"
                db.upsert_product(
                    {
                        "id": f"sf_{node.get('handle') or synced}",
                        "handle": node.get("handle") or slugify_handle(title),
                        "title": title,
                        "category": cat,
                        "description": node.get("description") or "Synced from Shopify Storefront API.",
                        "price": min(prices) if prices else 0.0,
                        "currency": get_currency(),
                        "image_svg_uri": make_product_svg_uri(
                            title=title, category=cat, motif=_guess_motif(cat, title)
                        ),
                        "tags": node.get("tags") or [],
                        "attributes": {"source": "shopify_storefront"},
                        "variants": variants,
                        "source": "shopify",
                        "shopify_gid": node.get("id"),
                        "is_demo": False,
                    }
                )
                synced += 1
            return {
                "mode": "live",
                "provider": "shopify_storefront",
                "synced_count": synced,
                "message": f"Synced {synced} products from {domain} via Shopify Storefront API.",
            }
        except Exception as exc:
            return {
                "mode": "live_error",
                "provider": "shopify_storefront",
                "synced_count": 0,
                "message": f"Shopify Storefront sync failed: {exc}",
            }

    return {
        "mode": "demo",
        "provider": "demo_catalog",
        "synced_count": db.count_products(),
        "message": "Shopify keys not configured — verified strictly-grounded DEMO catalog (configure SHOPIFY_SHOP_DOMAIN + token in Settings for live sync).",
    }
