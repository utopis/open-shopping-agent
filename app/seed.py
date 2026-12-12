"""Deterministic, clearly-labeled DEMO DATA seeder for Open Shopping Agent."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from app.catalog import make_product_svg_uri
from app.checkout import build_checkout_request_payload
from app.db import ShoppingAgentDB


def _iso_days_ago(days_ago: int, hour: int = 15, minute: int = 0) -> str:
    base = datetime.now(timezone.utc).replace(hour=hour, minute=minute, second=0, microsecond=0)
    dt = base - timedelta(days=days_ago)
    return dt.isoformat().replace("+00:00", "Z")


def build_demo_products() -> list[dict[str, Any]]:
    return [
        {
            "id": "prod_gold_hoops",
            "handle": "solstice-waterproof-sculpted-hoops",
            "title": "Waterproof Sculpted Gold Hoops",
            "category": "jewelry",
            "description": "18k gold PVD over surgical 316L stainless steel. Tarnish-free, sweatproof, and safe for ocean swims and daily showers.",
            "price": 58.0,
            "compare_at_price": 74.0,
            "currency": "USD",
            "image_svg_uri": make_product_svg_uri(
                title="Sculpted Gold Hoops", category="jewelry", accent="#10b981", secondary="#1c1917", motif="hoops"
            ),
            "tags": ["waterproof", "gold", "hypoallergenic", "bestseller", "giftable", "minimalist"],
            "attributes": {
                "material": "18k Gold PVD / 316L Stainless Steel",
                "waterproof": "Yes — shower, sweat, ocean safe",
                "weight": "4.2g featherlight",
                "sizing_notes": "18mm hugs close to the lobe; 26mm is an everyday statement hoop.",
            },
            "variants": [
                {
                    "id": "var_hoops_18mm",
                    "sku": "SG-JWL-HOOP-18G",
                    "title": "18mm / 18k Gold",
                    "option_name": "Size",
                    "option_value": "18mm",
                    "price": 58.0,
                    "inventory_qty": 42,
                    "in_stock": True,
                },
                {
                    "id": "var_hoops_26mm",
                    "sku": "SG-JWL-HOOP-26G",
                    "title": "26mm / 18k Gold",
                    "option_name": "Size",
                    "option_value": "26mm",
                    "price": 64.0,
                    "inventory_qty": 19,
                    "in_stock": True,
                },
                {
                    "id": "var_hoops_silver",
                    "sku": "SG-JWL-HOOP-18S",
                    "title": "18mm / Brushed Silver",
                    "option_name": "Size",
                    "option_value": "18mm Silver",
                    "price": 54.0,
                    "inventory_qty": 4,
                    "in_stock": True,
                },
            ],
            "source": "demo",
            "is_demo": True,
        },
        {
            "id": "prod_herringbone_chain",
            "handle": "waterproof-herringbone-chain",
            "title": "Waterproof Herringbone Chain",
            "category": "jewelry",
            "description": "Liquid-drape 4mm flat herringbone necklace in waterproof 18k gold PVD. Zero green skin, lifetime tarnish warranty.",
            "price": 78.0,
            "compare_at_price": 96.0,
            "currency": "USD",
            "image_svg_uri": make_product_svg_uri(
                title="Herringbone Chain", category="jewelry", accent="#f59e0b", secondary="#1c1917", motif="chain"
            ),
            "tags": ["waterproof", "gold", "necklace", "layering", "minimalist"],
            "attributes": {
                "material": "18k Gold PVD / 316L Steel",
                "waterproof": "Yes — waterproof & sweatproof",
                "clasp": "2-inch adjustable lobster extender",
                "sizing_notes": "16in sits at collarbone; 18in layers cleanly under crewnecks.",
            },
            "variants": [
                {
                    "id": "var_chain_16in",
                    "sku": "SG-JWL-CHN-16G",
                    "title": "16 inch / 18k Gold",
                    "option_name": "Length",
                    "option_value": "16in",
                    "price": 78.0,
                    "inventory_qty": 27,
                    "in_stock": True,
                },
                {
                    "id": "var_chain_18in",
                    "sku": "SG-JWL-CHN-18G",
                    "title": "18 inch / 18k Gold",
                    "option_name": "Length",
                    "option_value": "18in",
                    "price": 82.0,
                    "inventory_qty": 14,
                    "in_stock": True,
                },
            ],
            "source": "demo",
            "is_demo": True,
        },
        {
            "id": "prod_signet_ring",
            "handle": "tarnish-free-dome-signet-ring",
            "title": "Tarnish-Free Dome Signet Ring",
            "category": "jewelry",
            "description": "Sculptural low-profile dome signet ring engineered for daily handwashing without fading or nickel irritation.",
            "price": 49.0,
            "compare_at_price": None,
            "currency": "USD",
            "image_svg_uri": make_product_svg_uri(
                title="Dome Signet Ring", category="jewelry", accent="#eab308", secondary="#18181b", motif="ring"
            ),
            "tags": ["waterproof", "ring", "gold", "hypoallergenic", "under-50"],
            "attributes": {
                "material": "18k Gold PVD Titanium",
                "waterproof": "Yes",
                "sizing_notes": "True to standard US ring sizes 6, 7, and 8. Size up if between sizes.",
            },
            "variants": [
                {
                    "id": "var_ring_6",
                    "sku": "SG-JWL-RNG-6",
                    "title": "Ring Size 6 / Gold",
                    "option_name": "Ring Size",
                    "option_value": "6",
                    "price": 49.0,
                    "inventory_qty": 16,
                    "in_stock": True,
                },
                {
                    "id": "var_ring_7",
                    "sku": "SG-JWL-RNG-7",
                    "title": "Ring Size 7 / Gold",
                    "option_name": "Ring Size",
                    "option_value": "7",
                    "price": 49.0,
                    "inventory_qty": 22,
                    "in_stock": True,
                },
                {
                    "id": "var_ring_8",
                    "sku": "SG-JWL-RNG-8",
                    "title": "Ring Size 8 / Gold",
                    "option_name": "Ring Size",
                    "option_value": "8",
                    "price": 49.0,
                    "inventory_qty": 0,
                    "in_stock": False,
                },
            ],
            "source": "demo",
            "is_demo": True,
        },
        {
            "id": "prod_ceramide_serum",
            "handle": "ceramide-barrier-repair-serum",
            "title": "Ceramide Barrier Repair Serum",
            "category": "skincare",
            "description": "Fragrance-free 5-ceramide + 4% niacinamide recovery serum formulated for sensitive, dry, or retinoid-stressed skin.",
            "price": 54.0,
            "compare_at_price": 62.0,
            "currency": "USD",
            "image_svg_uri": make_product_svg_uri(
                title="Ceramide Barrier Serum", category="skincare", accent="#10b981", secondary="#064e3b", motif="serum"
            ),
            "tags": ["skincare", "sensitive skin", "fragrance-free", "barrier", "hydrating", "bestseller"],
            "attributes": {
                "skin_type": "Sensitive, dry, combination, acne-prone",
                "actives": "5 Bio-Identical Ceramides, 4% Niacinamide, Ectoin",
                "fragrance_free": "Yes — dermatologist tested",
                "sizing_notes": "30ml lasts ~60 days; 60ml value bottle lasts ~4 months.",
            },
            "variants": [
                {
                    "id": "var_serum_30ml",
                    "sku": "SG-SKN-SRM-30",
                    "title": "30ml Dropper Bottle",
                    "option_name": "Volume",
                    "option_value": "30ml",
                    "price": 54.0,
                    "inventory_qty": 55,
                    "in_stock": True,
                },
                {
                    "id": "var_serum_60ml",
                    "sku": "SG-SKN-SRM-60",
                    "title": "60ml Value Bottle",
                    "option_name": "Volume",
                    "option_value": "60ml",
                    "price": 86.0,
                    "inventory_qty": 21,
                    "in_stock": True,
                },
            ],
            "source": "demo",
            "is_demo": True,
        },
        {
            "id": "prod_spf_mist",
            "handle": "invisible-mineral-spf-40-mist",
            "title": "Invisible Mineral SPF 40 Mist",
            "category": "skincare",
            "description": "Zero-white-cast zinc oxide sunscreen mist that sets over makeup without stinging eyes or clogging pores.",
            "price": 38.0,
            "compare_at_price": None,
            "currency": "USD",
            "image_svg_uri": make_product_svg_uri(
                title="Mineral SPF 40 Mist", category="skincare", accent="#34d399", secondary="#065f46", motif="mist"
            ),
            "tags": ["skincare", "spf", "sensitive skin", "fragrance-free", "reef-safe", "under-50"],
            "attributes": {
                "skin_type": "All skin types including sensitive",
                "finish": "Natural satin, zero white cast",
                "water_resistance": "80 minutes",
            },
            "variants": [
                {
                    "id": "var_spf_75ml",
                    "sku": "SG-SKN-SPF-75",
                    "title": "75ml Travel + Daily",
                    "option_name": "Volume",
                    "option_value": "75ml",
                    "price": 38.0,
                    "inventory_qty": 64,
                    "in_stock": True,
                },
                {
                    "id": "var_spf_duo",
                    "sku": "SG-SKN-SPF-DUO",
                    "title": "2-Pack Duo (2x75ml)",
                    "option_name": "Bundle",
                    "option_value": "Duo",
                    "price": 68.0,
                    "inventory_qty": 18,
                    "in_stock": True,
                },
            ],
            "source": "demo",
            "is_demo": True,
        },
        {
            "id": "prod_night_balm",
            "handle": "squalane-recovery-night-balm",
            "title": "Squalane Recovery Night Balm",
            "category": "skincare",
            "description": "Rich non-comedogenic plant squalane & panthenol overnight mask that locks in hydration without heavy grease.",
            "price": 62.0,
            "compare_at_price": None,
            "currency": "USD",
            "image_svg_uri": make_product_svg_uri(
                title="Squalane Night Balm", category="skincare", accent="#2dd4bf", secondary="#115e59", motif="balm"
            ),
            "tags": ["skincare", "dry skin", "sensitive skin", "fragrance-free", "overnight"],
            "attributes": {
                "skin_type": "Dry, dehydrated, sensitive",
                "actives": "10% Sugarcane Squalane, 2% Panthenol, Bisabolol",
            },
            "variants": [
                {
                    "id": "var_balm_50ml",
                    "sku": "SG-SKN-BLM-50",
                    "title": "50ml Glass Jar",
                    "option_name": "Volume",
                    "option_value": "50ml",
                    "price": 62.0,
                    "inventory_qty": 31,
                    "in_stock": True,
                }
            ],
            "source": "demo",
            "is_demo": True,
        },
        {
            "id": "prod_cotton_hoodie",
            "handle": "heavyweight-organic-cotton-hoodie",
            "title": "Heavyweight Organic Cotton Hoodie",
            "category": "apparel",
            "description": "480gsm combed organic French terry hoodie with structured double-lined hood and pre-shrunk relaxed fit.",
            "price": 118.0,
            "compare_at_price": 135.0,
            "currency": "USD",
            "image_svg_uri": make_product_svg_uri(
                title="Organic Cotton Hoodie", category="apparel", accent="#10b981", secondary="#1f2937", motif="hoodie"
            ),
            "tags": ["apparel", "organic cotton", "hoodie", "heavyweight", "bestseller", "minimalist"],
            "attributes": {
                "fabric": "100% GOTS Organic Cotton, 480gsm",
                "fit": "Relaxed boxy drape; pre-shrunk",
                "sizing_notes": "True to size for relaxed fit; size down for tailored fit. S fits 36-38in chest, M fits 39-41in, L fits 42-44in, XL fits 45-47in.",
            },
            "variants": [
                {
                    "id": "var_hoodie_s",
                    "sku": "SG-APP-HDY-OBS-S",
                    "title": "Obsidian / S",
                    "option_name": "Size",
                    "option_value": "S",
                    "price": 118.0,
                    "inventory_qty": 15,
                    "in_stock": True,
                },
                {
                    "id": "var_hoodie_m",
                    "sku": "SG-APP-HDY-OBS-M",
                    "title": "Obsidian / M",
                    "option_name": "Size",
                    "option_value": "M",
                    "price": 118.0,
                    "inventory_qty": 29,
                    "in_stock": True,
                },
                {
                    "id": "var_hoodie_l",
                    "sku": "SG-APP-HDY-OBS-L",
                    "title": "Obsidian / L",
                    "option_name": "Size",
                    "option_value": "L",
                    "price": 118.0,
                    "inventory_qty": 11,
                    "in_stock": True,
                },
                {
                    "id": "var_hoodie_xl",
                    "sku": "SG-APP-HDY-OBS-XL",
                    "title": "Obsidian / XL",
                    "option_name": "Size",
                    "option_value": "XL",
                    "price": 118.0,
                    "inventory_qty": 3,
                    "in_stock": True,
                },
            ],
            "source": "demo",
            "is_demo": True,
        },
        {
            "id": "prod_ripstop_jacket",
            "handle": "all-weather-ripstop-utility-jacket",
            "title": "All-Weather Ripstop Utility Jacket",
            "category": "apparel",
            "description": "Breathable 3-layer DWR waterproof shell with sealed seams, matte hardware, and four zippered travel pockets.",
            "price": 195.0,
            "compare_at_price": 230.0,
            "currency": "USD",
            "image_svg_uri": make_product_svg_uri(
                title="Ripstop Utility Jacket", category="apparel", accent="#10b981", secondary="#0f172a", motif="jacket"
            ),
            "tags": ["apparel", "waterproof", "jacket", "outerwear", "travel"],
            "attributes": {
                "fabric": "3-Layer Recycled Nylon Ripstop, 15,000mm waterproof",
                "fit": "Standard athletic fit with room for a hoodie underneath",
                "sizing_notes": "Order your usual jacket size; M fits 39-41in chest with layering room.",
            },
            "variants": [
                {
                    "id": "var_jkt_s",
                    "sku": "SG-APP-JKT-SLT-S",
                    "title": "Slate Black / S",
                    "option_name": "Size",
                    "option_value": "S",
                    "price": 195.0,
                    "inventory_qty": 9,
                    "in_stock": True,
                },
                {
                    "id": "var_jkt_m",
                    "sku": "SG-APP-JKT-SLT-M",
                    "title": "Slate Black / M",
                    "option_name": "Size",
                    "option_value": "M",
                    "price": 195.0,
                    "inventory_qty": 17,
                    "in_stock": True,
                },
                {
                    "id": "var_jkt_l",
                    "sku": "SG-APP-JKT-SLT-L",
                    "title": "Slate Black / L",
                    "option_name": "Size",
                    "option_value": "L",
                    "price": 195.0,
                    "inventory_qty": 12,
                    "in_stock": True,
                },
            ],
            "source": "demo",
            "is_demo": True,
        },
        {
            "id": "prod_merino_beanie",
            "handle": "fine-rib-merino-beanie",
            "title": "Fine-Rib Merino Beanie",
            "category": "apparel",
            "description": "Itch-free 100% extra-fine merino wool fisherman beanie that regulates warmth from crisp mornings to winter travel.",
            "price": 42.0,
            "compare_at_price": None,
            "currency": "USD",
            "image_svg_uri": make_product_svg_uri(
                title="Fine-Rib Merino Beanie", category="apparel", accent="#34d399", secondary="#1f2937", motif="beanie"
            ),
            "tags": ["apparel", "merino", "beanie", "giftable", "under-50"],
            "attributes": {
                "fabric": "100% Extra-Fine Merino Wool (19.5 micron)",
                "sizing_notes": "One size stretches comfortably (54-61cm head circumference).",
            },
            "variants": [
                {
                    "id": "var_beanie_charcoal",
                    "sku": "SG-APP-BNI-CHR",
                    "title": "Charcoal / One Size",
                    "option_name": "Color",
                    "option_value": "Charcoal",
                    "price": 42.0,
                    "inventory_qty": 38,
                    "in_stock": True,
                },
                {
                    "id": "var_beanie_pine",
                    "sku": "SG-APP-BNI-PIN",
                    "title": "Forest Pine / One Size",
                    "option_name": "Color",
                    "option_value": "Forest Pine",
                    "price": 42.0,
                    "inventory_qty": 14,
                    "in_stock": True,
                },
            ],
            "source": "demo",
            "is_demo": True,
        },
    ]


def seed_demo_database(db: ShoppingAgentDB, reset: bool = False) -> dict[str, Any]:
    """Seed deterministic, clearly-labeled DEMO DATA into DuckDB."""
    if reset:
        db.clear_all_data()

    # 1. Products
    products = build_demo_products()
    for p in products:
        db.upsert_product(p)
    prod_map = {p["id"]: db.get_product(p["id"]) for p in products}

    # 2. Shopper Profiles (mem0-style memory)
    shoppers_seed = [
        {
            "id": "shp_maya",
            "name": "Maya Linwood",
            "email": "maya.linwood@example.com",
            "phone": "+14155550142",
            "handle": "@mayalinwood",
            "channel_ids": {"web": "web_maya_01", "instagram_dm": "ig_maya_991"},
            "size_preferences": {"ring": "7", "apparel": "M", "necklace": "16in"},
            "style_concerns": ["waterproof", "minimalist", "gold", "sensitive skin"],
            "budget_min": 40.0,
            "budget_max": 120.0,
            "past_orders": [
                {
                    "order_number": "#SG-1042",
                    "date": _iso_days_ago(9)[:10],
                    "status": "In Transit",
                    "carrier": "USPS Priority",
                    "tracking_number": "94001118992238471042",
                    "eta": "Arriving tomorrow by 6:00 PM",
                    "total": 112.0,
                    "items": [
                        {"title": "Waterproof Sculpted Gold Hoops (18mm)", "qty": 1, "price": 58.0},
                        {"title": "Ceramide Barrier Repair Serum (30ml)", "qty": 1, "price": 54.0},
                    ],
                }
            ],
            "notes": "Prefers fragrance-free skincare and waterproof gold jewelry for daily swim workouts.",
            "is_demo": True,
            "created_at": _iso_days_ago(14),
            "updated_at": _iso_days_ago(1),
        },
        {
            "id": "shp_devon",
            "name": "Devon Brooks",
            "email": "devon.brooks@example.com",
            "phone": "+13125550198",
            "handle": "@devonbrooks",
            "channel_ids": {"whatsapp": "+13125550198"},
            "size_preferences": {"apparel": "L"},
            "style_concerns": ["waterproof", "travel", "heavyweight", "organic cotton"],
            "budget_min": 100.0,
            "budget_max": 350.0,
            "past_orders": [
                {
                    "order_number": "#SG-1038",
                    "date": _iso_days_ago(18)[:10],
                    "status": "Delivered",
                    "carrier": "UPS Ground",
                    "tracking_number": "1Z999AA10123451038",
                    "eta": "Delivered",
                    "total": 118.0,
                    "items": [
                        {"title": "Heavyweight Organic Cotton Hoodie (Obsidian / L)", "qty": 1, "price": 118.0}
                    ],
                }
            ],
            "notes": "Frequent traveler looking for packable rain shells and gift sets for team.",
            "is_demo": True,
            "created_at": _iso_days_ago(20),
            "updated_at": _iso_days_ago(2),
        },
        {
            "id": "shp_elena",
            "name": "Elena Navarro",
            "email": "elena.navarro@example.com",
            "phone": "+16465550164",
            "handle": "@elenanavarro",
            "channel_ids": {"instagram_dm": "ig_elena_404"},
            "size_preferences": {"apparel": "S", "ring": "6"},
            "style_concerns": ["sensitive skin", "fragrance-free", "spf", "dry skin"],
            "budget_min": 35.0,
            "budget_max": 100.0,
            "past_orders": [
                {
                    "order_number": "#SG-1029",
                    "date": _iso_days_ago(32)[:10],
                    "status": "Delivered",
                    "carrier": "USPS First Class",
                    "tracking_number": "94001118992238471029",
                    "eta": "Delivered",
                    "total": 92.0,
                    "items": [
                        {"title": "Ceramide Barrier Repair Serum (30ml)", "qty": 1, "price": 54.0},
                        {"title": "Invisible Mineral SPF 40 Mist (75ml)", "qty": 1, "price": 38.0},
                    ],
                }
            ],
            "notes": "Entered via Instagram comment-to-DM skincare reel. Reorders barrier serum every 60 days.",
            "is_demo": True,
            "created_at": _iso_days_ago(35),
            "updated_at": _iso_days_ago(1),
        },
        {
            "id": "shp_marcus",
            "name": "Marcus Vance",
            "email": "marcus.vance@example.com",
            "phone": "+15125550177",
            "handle": "@marcusvance",
            "channel_ids": {"web": "web_marcus_88"},
            "size_preferences": {"apparel": "M"},
            "style_concerns": ["giftable", "gold", "waterproof"],
            "budget_min": 50.0,
            "budget_max": 200.0,
            "past_orders": [],
            "notes": "Shopping for anniversary jewelry + cozy apparel bundle.",
            "is_demo": True,
            "created_at": _iso_days_ago(6),
            "updated_at": _iso_days_ago(1),
        },
        {
            "id": "shp_priya",
            "name": "Priya Patel",
            "email": "priya.patel@example.com",
            "phone": "+12065550131",
            "handle": "@priyapatel",
            "channel_ids": {"whatsapp": "+12065550131"},
            "size_preferences": {"apparel": "S", "ring": "7"},
            "style_concerns": ["sensitive skin", "minimalist", "merino"],
            "budget_min": 40.0,
            "budget_max": 160.0,
            "past_orders": [
                {
                    "order_number": "#SG-1047",
                    "date": _iso_days_ago(3)[:10],
                    "status": "Processing",
                    "carrier": "UPS 2nd Day Air",
                    "tracking_number": "Pending label scan",
                    "eta": "Ships within 24 hours",
                    "total": 140.0,
                    "items": [
                        {"title": "Squalane Recovery Night Balm (50ml)", "qty": 1, "price": 62.0},
                        {"title": "Waterproof Herringbone Chain (16in)", "qty": 1, "price": 78.0},
                    ],
                }
            ],
            "notes": "VIP repeat buyer; asked about expedited shipping on WhatsApp.",
            "is_demo": True,
            "created_at": _iso_days_ago(12),
            "updated_at": _iso_days_ago(0),
        },
    ]
    for s in shoppers_seed:
        if not db.get_shopper(s["id"]):
            db.create_shopper(s)

    # 3. Demo Carts & Conversations
    cart_maya = db.upsert_cart(
        {
            "id": "cart_demo_maya",
            "conversation_id": "conv_demo_web_1",
            "shopper_id": "shp_maya",
            "items": [
                {
                    "product_id": "prod_gold_hoops",
                    "variant_id": "var_hoops_18mm",
                    "sku": "SG-JWL-HOOP-18G",
                    "title": "Waterproof Sculpted Gold Hoops",
                    "variant_title": "18mm / 18k Gold",
                    "unit_price": 58.0,
                    "quantity": 1,
                    "image_svg_uri": prod_map["prod_gold_hoops"]["image_svg_uri"],
                },
                {
                    "product_id": "prod_herringbone_chain",
                    "variant_id": "var_chain_16in",
                    "sku": "SG-JWL-CHN-16G",
                    "title": "Waterproof Herringbone Chain",
                    "variant_title": "16 inch / 18k Gold",
                    "unit_price": 78.0,
                    "quantity": 1,
                    "image_svg_uri": prod_map["prod_herringbone_chain"]["image_svg_uri"],
                },
            ],
            "discount_code": "WELCOME10",
            "discount_pct": 10.0,
            "currency": "USD",
            "status": "checkout_created",
            "checkout_provider": "shopify_storefront",
            "checkout_url": "https://solsticegoods.example/demo-checkout/storefront-cart/cart_demo_maya?demo=true",
            "is_demo": True,
            "created_at": _iso_days_ago(1, 14, 10),
        }
    )

    cart_devon_high = db.upsert_cart(
        {
            "id": "cart_demo_devon_high",
            "conversation_id": "conv_demo_wa_1",
            "shopper_id": "shp_devon",
            "items": [
                {
                    "product_id": "prod_ripstop_jacket",
                    "variant_id": "var_jkt_l",
                    "sku": "SG-APP-JKT-SLT-L",
                    "title": "All-Weather Ripstop Utility Jacket",
                    "variant_title": "Slate Black / L",
                    "unit_price": 195.0,
                    "quantity": 2,
                    "image_svg_uri": prod_map["prod_ripstop_jacket"]["image_svg_uri"],
                }
            ],
            "discount_code": None,
            "discount_pct": 0.0,
            "currency": "USD",
            "status": "pending_approval",
            "checkout_provider": "shopify_draft_order",
            "is_demo": True,
            "created_at": _iso_days_ago(0, 11, 20),
        }
    )

    cart_marcus_disc = db.upsert_cart(
        {
            "id": "cart_demo_marcus_disc",
            "conversation_id": "conv_demo_web_2",
            "shopper_id": "shp_marcus",
            "items": [
                {
                    "product_id": "prod_cotton_hoodie",
                    "variant_id": "var_hoodie_m",
                    "sku": "SG-APP-HDY-OBS-M",
                    "title": "Heavyweight Organic Cotton Hoodie",
                    "variant_title": "Obsidian / M",
                    "unit_price": 118.0,
                    "quantity": 1,
                    "image_svg_uri": prod_map["prod_cotton_hoodie"]["image_svg_uri"],
                },
                {
                    "product_id": "prod_gold_hoops",
                    "variant_id": "var_hoops_26mm",
                    "sku": "SG-JWL-HOOP-26G",
                    "title": "Waterproof Sculpted Gold Hoops",
                    "variant_title": "26mm / 18k Gold",
                    "unit_price": 64.0,
                    "quantity": 1,
                    "image_svg_uri": prod_map["prod_gold_hoops"]["image_svg_uri"],
                },
            ],
            "discount_code": "VIP25",
            "discount_pct": 25.0,
            "currency": "USD",
            "status": "pending_approval",
            "checkout_provider": "stripe_payment_link",
            "is_demo": True,
            "created_at": _iso_days_ago(0, 12, 45),
        }
    )

    conversations_seed = [
        (
            {
                "id": "conv_demo_web_1",
                "shopper_id": "shp_maya",
                "shopper_name": "Maya Linwood",
                "channel": "web",
                "status": "active",
                "human_takeover": False,
                "intent": "product_search",
                "cart_id": cart_maya["id"],
                "attributed_revenue": cart_maya["total"],
                "is_demo": True,
                "created_at": _iso_days_ago(1, 14, 0),
                "updated_at": _iso_days_ago(1, 14, 15),
            },
            [
                (
                    "shopper",
                    "Maya Linwood",
                    "Looking for waterproof gold jewelry under $80 that won't tarnish when I swim.",
                    [],
                    [],
                    None,
                    _iso_days_ago(1, 14, 2),
                ),
                (
                    "agent",
                    "Solstice Shopping Agent",
                    "All of our 18k gold PVD jewelry is waterproof and sweatproof. Based on your minimalist gold preference and $80 ceiling, here are two in-stock matches from our synced catalog:",
                    [prod_map["prod_gold_hoops"], prod_map["prod_herringbone_chain"]],
                    [{"tool": "search_catalog", "args": {"category": "jewelry", "max_price": 80, "tag": "waterproof"}}],
                    None,
                    _iso_days_ago(1, 14, 3),
                ),
                (
                    "agent",
                    "Solstice Shopping Agent",
                    "I added the 18mm Hoops + 16in Herringbone Chain with WELCOME10 (10% off) — your total is $122.40. Ready to check out whenever you are!",
                    [],
                    [{"tool": "create_checkout", "args": {"provider": "shopify_storefront", "discount_code": "WELCOME10"}}],
                    {
                        "mode": "demo_dry_run",
                        "checkout_url": cart_maya["checkout_url"],
                        "payload": build_checkout_request_payload(
                            cart_maya, provider="shopify_storefront", shopper=db.get_shopper("shp_maya")
                        ),
                    },
                    _iso_days_ago(1, 14, 12),
                ),
            ],
        ),
        (
            {
                "id": "conv_demo_ig_1",
                "shopper_id": "shp_elena",
                "shopper_name": "Elena Navarro",
                "channel": "instagram_dm",
                "external_thread_id": "ig_dm_elena_8821",
                "status": "active",
                "human_takeover": False,
                "intent": "product_search",
                "cart_id": None,
                "attributed_revenue": 92.0,
                "is_demo": True,
                "created_at": _iso_days_ago(1, 16, 10),
                "updated_at": _iso_days_ago(1, 16, 18),
            },
            [
                (
                    "shopper",
                    "Elena Navarro (@elenanavarro)",
                    "GLOW — saw your reel! Is the barrier serum safe for sensitive skin and does the SPF mist leave a white cast?",
                    [],
                    [],
                    None,
                    _iso_days_ago(1, 16, 10),
                ),
                (
                    "agent",
                    "Solstice Shopping Agent",
                    "Welcome back Elena! Yes — our Ceramide Barrier Repair Serum ($54) is 100% fragrance-free for sensitive skin, and the Invisible Mineral SPF 40 Mist ($38) dries down clear with zero white cast. Both are in stock:",
                    [prod_map["prod_ceramide_serum"], prod_map["prod_spf_mist"]],
                    [{"tool": "search_catalog", "args": {"category": "skincare", "tag": "sensitive skin"}}],
                    None,
                    _iso_days_ago(1, 16, 12),
                ),
            ],
        ),
        (
            {
                "id": "conv_demo_wa_1",
                "shopper_id": "shp_devon",
                "shopper_name": "Devon Brooks",
                "channel": "whatsapp",
                "external_thread_id": "wa_13125550198",
                "status": "active",
                "human_takeover": False,
                "intent": "checkout_intent",
                "cart_id": cart_devon_high["id"],
                "attributed_revenue": 0.0,
                "is_demo": True,
                "created_at": _iso_days_ago(0, 11, 15),
                "updated_at": _iso_days_ago(0, 11, 25),
            },
            [
                (
                    "shopper",
                    "Devon Brooks",
                    "Hey, I loved my Size L hoodie. Can you set up a checkout for 2 of the All-Weather Ripstop Jackets in size L?",
                    [],
                    [],
                    None,
                    _iso_days_ago(0, 11, 15),
                ),
                (
                    "agent",
                    "Solstice Shopping Agent",
                    "Great pick Devon — 2x All-Weather Ripstop Utility Jacket (Slate Black / L) comes to $390.00. Because this exceeds our $250.00 automated checkout threshold, I've routed your Draft Order invoice to our Approval Queue for a quick human sign-off.",
                    [prod_map["prod_ripstop_jacket"]],
                    [{"tool": "create_checkout", "args": {"provider": "shopify_draft_order"}}],
                    None,
                    _iso_days_ago(0, 11, 21),
                ),
            ],
        ),
        (
            {
                "id": "conv_demo_web_2",
                "shopper_id": "shp_marcus",
                "shopper_name": "Marcus Vance",
                "channel": "web",
                "status": "active",
                "human_takeover": False,
                "intent": "discount_request",
                "cart_id": cart_marcus_disc["id"],
                "attributed_revenue": 0.0,
                "is_demo": True,
                "created_at": _iso_days_ago(0, 12, 40),
                "updated_at": _iso_days_ago(0, 12, 48),
            },
            [
                (
                    "shopper",
                    "Marcus Vance",
                    "I'm buying an anniversary bundle (Hoodie M + 26mm Hoops). Can you apply VIP25 for 25% off?",
                    [],
                    [],
                    None,
                    _iso_days_ago(0, 12, 40),
                ),
                (
                    "agent",
                    "Solstice Shopping Agent",
                    "I can apply WELCOME10 (10%) or BUNDLE15 (15%) instantly, while custom 25% VIP25 discounts need a quick team approval. I've submitted your $182.00 cart with VIP25 (25% off -> $136.50) to our Approval Queue!",
                    [prod_map["prod_cotton_hoodie"], prod_map["prod_gold_hoops"]],
                    [{"tool": "create_checkout", "args": {"provider": "stripe_payment_link", "discount_code": "VIP25", "discount_pct": 25}}],
                    None,
                    _iso_days_ago(0, 12, 46),
                ),
            ],
        ),
        (
            {
                "id": "conv_demo_wa_2",
                "shopper_id": "shp_priya",
                "shopper_name": "Priya Patel",
                "channel": "whatsapp",
                "external_thread_id": "wa_12065550131",
                "status": "human_takeover",
                "human_takeover": True,
                "intent": "human_handoff",
                "cart_id": None,
                "attributed_revenue": 140.0,
                "is_demo": True,
                "created_at": _iso_days_ago(0, 10, 5),
                "updated_at": _iso_days_ago(0, 10, 22),
            },
            [
                (
                    "shopper",
                    "Priya Patel",
                    "Can I speak to a real person about upgrading shipping on #SG-1047 to overnight?",
                    [],
                    [],
                    None,
                    _iso_days_ago(0, 10, 5),
                ),
                (
                    "agent",
                    "Solstice Shopping Agent",
                    "I've paused automated replies and brought a specialist into this thread with your order #SG-1047 details.",
                    [],
                    [{"tool": "request_human", "args": {"reason": "Overnight shipping upgrade on #SG-1047"}}],
                    None,
                    _iso_days_ago(0, 10, 6),
                ),
                (
                    "human",
                    "Jordan (Concierge)",
                    "Hi Priya! I checked #SG-1047 — it hasn't left the warehouse yet so I can upgrade it to overnight at no extra charge for being a VIP.",
                    [],
                    [],
                    None,
                    _iso_days_ago(0, 10, 20),
                ),
            ],
        ),
    ]

    for conv_data, msgs in conversations_seed:
        if not db.get_conversation(conv_data["id"], include_messages=False):
            db.create_conversation(conv_data)
            for sender_type, sender_name, body, cards, tools, checkout_pl, ts in msgs:
                db.add_message(
                    conv_data["id"],
                    sender_type=sender_type,
                    sender_name=sender_name,
                    body=body,
                    product_cards=cards,
                    tool_calls=tools,
                    checkout_payload=checkout_pl,
                    created_at=ts,
                )

    # 4. Approvals Queue (2 pending, 1 approved with audit trail)
    if not db.list_approvals():
        db.create_approval(
            {
                "id": "apr_demo_high_spend",
                "conversation_id": "conv_demo_wa_1",
                "cart_id": cart_devon_high["id"],
                "shopper_id": "shp_devon",
                "shopper_name": "Devon Brooks",
                "request_type": "spend_threshold",
                "status": "pending",
                "amount": 390.0,
                "discount_pct": 0.0,
                "promo_code": None,
                "reason": "Checkout total ($390.00) exceeds the $250.00 human approval spend threshold.",
                "triggered_rule": "Order total $390.00 exceeds $250.00 spend gate",
                "proposed_payload": build_checkout_request_payload(
                    cart_devon_high, provider="shopify_draft_order", shopper=db.get_shopper("shp_devon")
                ),
                "checkout_provider": "shopify_draft_order",
                "created_at": _iso_days_ago(0, 11, 21),
            }
        )
        db.create_approval(
            {
                "id": "apr_demo_vip_discount",
                "conversation_id": "conv_demo_web_2",
                "cart_id": cart_marcus_disc["id"],
                "shopper_id": "shp_marcus",
                "shopper_name": "Marcus Vance",
                "request_type": "discount_rule",
                "status": "pending",
                "amount": 136.5,
                "discount_pct": 25.0,
                "promo_code": "VIP25",
                "reason": "Shopper requested 25% discount (VIP25), exceeding the 15% automated ceiling.",
                "triggered_rule": "Discount 25% exceeds 15% auto-approval cap",
                "proposed_payload": build_checkout_request_payload(
                    cart_marcus_disc, provider="stripe_payment_link", shopper=db.get_shopper("shp_marcus")
                ),
                "checkout_provider": "stripe_payment_link",
                "created_at": _iso_days_ago(0, 12, 46),
            }
        )
        approved_item = db.create_approval(
            {
                "id": "apr_demo_resolved",
                "conversation_id": "conv_demo_ig_1",
                "cart_id": None,
                "shopper_id": "shp_elena",
                "shopper_name": "Elena Navarro",
                "request_type": "custom_promo",
                "status": "pending",
                "amount": 92.0,
                "discount_pct": 20.0,
                "promo_code": "CREATOR20",
                "reason": "Instagram creator collaboration promo code CREATOR20 requested in DM.",
                "triggered_rule": "Custom promo code 'CREATOR20' requires human approval",
                "proposed_payload": {"provider": "shopify_storefront", "discount_code": "CREATOR20"},
                "checkout_provider": "shopify_storefront",
                "created_at": _iso_days_ago(2, 17, 10),
            }
        )
        db.decide_approval(
            approved_item["id"],
            status="approved",
            actor="Jordan (Brand Ops)",
            note="Verified active creator campaign — approved 20% discount link.",
            payload={"checkout_url": "https://solsticegoods.example/demo-checkout/creator20?demo=true"},
        )

    # 5. Deterministic 10-day Analytics Events (DEMO DATA)
    if not db.list_analytics_events(limit=5):
        day_profiles = [
            # (days_ago, convs, impressions, clicks, atc, checkouts, revenue, handoffs, channel_cycle)
            (9, 14, 38, 15, 7, 4, 312.0, 1),
            (8, 17, 46, 19, 9, 5, 428.0, 1),
            (7, 15, 41, 17, 8, 4, 366.0, 2),
            (6, 21, 58, 25, 12, 7, 618.0, 1),
            (5, 24, 66, 29, 14, 8, 744.0, 2),
            (4, 19, 52, 22, 10, 6, 518.0, 1),
            (3, 26, 71, 32, 16, 9, 862.0, 2),
            (2, 29, 79, 36, 18, 11, 1046.0, 2),
            (1, 31, 86, 40, 20, 12, 1184.0, 1),
            (0, 22, 62, 28, 14, 8, 792.0, 1),
        ]
        channels = ["web", "web", "instagram_dm", "whatsapp"]
        prod_ids = [
            "prod_gold_hoops",
            "prod_ceramide_serum",
            "prod_cotton_hoodie",
            "prod_herringbone_chain",
            "prod_spf_mist",
            "prod_ripstop_jacket",
        ]
        for days_ago, convs, imps, clicks, atcs, checkouts, rev, handoffs in day_profiles:
            ts = _iso_days_ago(days_ago, 13, 0)
            for i in range(convs):
                db.log_event(
                    event_type="conversation_started",
                    channel=channels[i % len(channels)],
                    is_demo=True,
                    created_at=ts,
                )
            for i in range(imps):
                db.log_event(
                    event_type="card_impression",
                    channel=channels[i % len(channels)],
                    product_id=prod_ids[i % len(prod_ids)],
                    is_demo=True,
                    created_at=ts,
                )
            for i in range(clicks):
                db.log_event(
                    event_type="card_click",
                    channel=channels[i % len(channels)],
                    product_id=prod_ids[i % len(prod_ids)],
                    is_demo=True,
                    created_at=ts,
                )
            for i in range(atcs):
                db.log_event(
                    event_type="add_to_cart",
                    channel=channels[i % len(channels)],
                    product_id=prod_ids[i % len(prod_ids)],
                    is_demo=True,
                    created_at=ts,
                )
            per_checkout_rev = round(rev / max(1, checkouts), 2)
            for i in range(checkouts):
                ch = channels[i % len(channels)]
                db.log_event(
                    event_type="checkout_created",
                    channel=ch,
                    amount=per_checkout_rev,
                    is_demo=True,
                    created_at=ts,
                )
                db.log_event(
                    event_type="order_attributed",
                    channel=ch,
                    amount=per_checkout_rev,
                    is_demo=True,
                    created_at=ts,
                )
            for i in range(handoffs):
                db.log_event(
                    event_type="human_handoff",
                    channel=channels[(i + 2) % len(channels)],
                    is_demo=True,
                    created_at=ts,
                )

    return {
        "products": db.count_products(),
        "shoppers": len(db.list_shoppers()),
        "conversations": db.count_conversations(),
        "approvals": len(db.list_approvals()),
    }


if __name__ == "__main__":
    database = ShoppingAgentDB()
    summary = seed_demo_database(database, reset=True)
    print(f"Demo database reset complete: {summary}")
