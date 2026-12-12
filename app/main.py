"""FastAPI backend, storefront widget, omnichannel webhooks, agentic protocols, and SPA static server."""

from __future__ import annotations

import csv
import hmac
import io
import logging
from contextlib import asynccontextmanager
from typing import Any, Literal

from fastapi import FastAPI, Header, HTTPException, Query, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

from app.agent import build_channel_outbound_preview, handle_chat_turn
from app.catalog import make_product_svg_uri, slugify_handle, sync_shopify_catalog
from app.checkout import add_item_to_cart, create_checkout_for_cart, update_cart_item_quantity
from app.config import (
    PROJECT_ROOT,
    active_ai_provider,
    get_brand_name,
    get_currency,
    get_env,
    get_integrations_status,
    get_masked_settings,
    get_port,
    get_store_url,
    has_any_live_keys,
    save_env_settings,
)
from app.db import (
    VALID_APPROVAL_STATUSES,
    VALID_CATEGORIES,
    VALID_CHANNELS,
    VALID_CONVERSATION_STATUSES,
    ShoppingAgentDB,
    close_all_connections,
)
from app.protocols import build_acp_preview, build_ucp_manifest
from app.seed import seed_demo_database
from app.widget import render_widget_js

logger = logging.getLogger(__name__)
WEB_DIST = PROJECT_ROOT / "web" / "dist"


def get_db() -> ShoppingAgentDB:
    return ShoppingAgentDB()


def _ensure_bootstrapped(db: ShoppingAgentDB) -> None:
    if db.count_products() == 0:
        seed_demo_database(db, reset=False)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    db = get_db()
    _ensure_bootstrapped(db)
    yield
    close_all_connections()


app = FastAPI(
    title="Open Shopping Agent",
    description="Free self-hosted AI shopping agent, storefront widget, omnichannel commerce inbox, and agentic protocol server.",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
    cleaned_errors = []
    for err in exc.errors():
        item = dict(err)
        if isinstance(item.get("ctx"), dict):
            item["ctx"] = {k: str(v) for k, v in item["ctx"].items()}
        cleaned_errors.append(item)
    return JSONResponse(status_code=422, content={"detail": jsonable_encoder(cleaned_errors)})


@app.exception_handler(ValueError)
async def value_error_handler(_request: Request, exc: ValueError) -> JSONResponse:
    return JSONResponse(status_code=400, content={"detail": str(exc)})


# ── Helpers ─────────────────────────────────────────────────────────────


def _rows_to_csv_response(
    rows: list[dict[str, Any]],
    filename: str,
    default_fieldnames: list[str],
) -> StreamingResponse:
    buf = io.StringIO()
    fieldnames = list(rows[0].keys()) if rows else default_fieldnames
    writer = csv.DictWriter(buf, fieldnames=fieldnames)
    writer.writeheader()
    for r in rows:
        writer.writerow({k: r.get(k, "") for k in fieldnames})
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def _verify_webhook_secret(header_secret: str | None) -> None:
    expected = get_env("WEBHOOK_SHARED_SECRET", "").strip()
    if not expected:
        return
    if not header_secret or not hmac.compare_digest(header_secret.strip(), expected):
        raise HTTPException(status_code=401, detail="Invalid or missing X-Webhook-Secret header.")


def _origin_from_request(request: Request) -> str:
    return str(request.base_url).rstrip("/")


# ── Pydantic Models ─────────────────────────────────────────────────────


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    conversation_id: str | None = Field(default=None, max_length=80)
    shopper_id: str | None = Field(default=None, max_length=80)
    shopper_name: str | None = Field(default=None, max_length=120)
    shopper_email: str | None = Field(default=None, max_length=200)
    channel: Literal["web", "instagram_dm", "whatsapp"] = "web"

    @field_validator("message")
    @classmethod
    def _non_blank_message(cls, v: str) -> str:
        s = v.strip()
        if not s:
            raise ValueError("message cannot be blank.")
        return s


class ChatEventRequest(BaseModel):
    event_type: Literal["card_impression", "card_click"]
    product_id: str = Field(..., min_length=1, max_length=100)
    conversation_id: str | None = Field(default=None, max_length=80)
    shopper_id: str | None = Field(default=None, max_length=80)
    channel: Literal["web", "instagram_dm", "whatsapp"] = "web"


class ProductVariantInput(BaseModel):
    id: str | None = Field(default=None, max_length=80)
    sku: str = Field(..., min_length=1, max_length=80)
    title: str = Field(..., min_length=1, max_length=120)
    option_name: str = Field(default="Option", max_length=60)
    option_value: str = Field(default="Default", max_length=80)
    price: float = Field(..., gt=0, le=100000)
    inventory_qty: int = Field(default=10, ge=0, le=100000)


class ProductCreateRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=160)
    handle: str | None = Field(default=None, max_length=160)
    category: Literal["jewelry", "skincare", "apparel", "accessories", "general"] = "general"
    description: str = Field(..., min_length=3, max_length=3000)
    price: float = Field(..., gt=0, le=100000)
    compare_at_price: float | None = Field(default=None, gt=0, le=100000)
    tags: list[str] = Field(default_factory=list)
    attributes: dict[str, Any] = Field(default_factory=dict)
    variants: list[ProductVariantInput] = Field(default_factory=list)

    @field_validator("title", "description")
    @classmethod
    def _strip_req(cls, v: str) -> str:
        s = v.strip()
        if not s:
            raise ValueError("Field cannot be blank.")
        return s


class ProductUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=160)
    category: Literal["jewelry", "skincare", "apparel", "accessories", "general"] | None = None
    description: str | None = Field(default=None, min_length=3, max_length=3000)
    price: float | None = Field(default=None, gt=0, le=100000)
    compare_at_price: float | None = Field(default=None, gt=0, le=100000)
    tags: list[str] | None = None
    attributes: dict[str, Any] | None = None
    variants: list[ProductVariantInput] | None = None


class CartAddRequest(BaseModel):
    shopper_id: str | None = Field(default=None, max_length=80)
    conversation_id: str | None = Field(default=None, max_length=80)
    cart_id: str | None = Field(default=None, max_length=80)
    product_id: str = Field(..., min_length=1, max_length=100)
    variant_id: str | None = Field(default=None, max_length=100)
    quantity: int = Field(default=1, ge=1, le=50)
    channel: Literal["web", "instagram_dm", "whatsapp"] = "web"


class CartItemUpdateRequest(BaseModel):
    variant_id: str = Field(..., min_length=1, max_length=100)
    quantity: int = Field(..., ge=0, le=50)


class CartCheckoutRequest(BaseModel):
    provider: Literal["shopify_storefront", "shopify_draft_order", "stripe_payment_link"] = "shopify_storefront"
    discount_code: str | None = Field(default=None, max_length=40)
    discount_pct: float | None = Field(default=None, ge=0, le=90)
    channel: Literal["web", "instagram_dm", "whatsapp"] = "web"


class ShopperCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    email: str | None = Field(default=None, max_length=200)
    phone: str | None = Field(default=None, max_length=40)
    handle: str | None = Field(default=None, max_length=120)
    size_preferences: dict[str, str] = Field(default_factory=dict)
    style_concerns: list[str] = Field(default_factory=list)
    budget_min: float | None = Field(default=None, ge=0, le=100000)
    budget_max: float | None = Field(default=None, ge=0, le=100000)
    past_orders: list[dict[str, Any]] = Field(default_factory=list)
    notes: str = Field(default="", max_length=2000)

    @field_validator("name")
    @classmethod
    def _valid_name(cls, v: str) -> str:
        s = v.strip()
        if not s:
            raise ValueError("name cannot be blank.")
        return s

    @field_validator("email")
    @classmethod
    def _valid_email(cls, v: str | None) -> str | None:
        if v is None or v.strip() == "":
            return None
        s = v.strip()
        if "@" not in s or "." not in s.split("@")[-1] or " " in s:
            raise ValueError("email must be a valid email address.")
        return s


class ShopperUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    email: str | None = Field(default=None, max_length=200)
    phone: str | None = Field(default=None, max_length=40)
    handle: str | None = Field(default=None, max_length=120)
    size_preferences: dict[str, str] | None = None
    style_concerns: list[str] | None = None
    budget_min: float | None = Field(default=None, ge=0, le=100000)
    budget_max: float | None = Field(default=None, ge=0, le=100000)
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("email")
    @classmethod
    def _valid_opt_email(cls, v: str | None) -> str | None:
        if v is None or v.strip() == "":
            return None
        s = v.strip()
        if "@" not in s or "." not in s.split("@")[-1] or " " in s:
            raise ValueError("email must be a valid email address.")
        return s


class ConversationUpdateRequest(BaseModel):
    status: Literal["active", "human_takeover", "resolved"] | None = None
    human_takeover: bool | None = None


class ConversationMessageRequest(BaseModel):
    sender_type: Literal["human", "agent", "system"] = "human"
    sender_name: str = Field(default="Store Specialist", min_length=1, max_length=100)
    body: str = Field(..., min_length=1, max_length=4000)

    @field_validator("body", "sender_name")
    @classmethod
    def _strip_msg(cls, v: str) -> str:
        s = v.strip()
        if not s:
            raise ValueError("Field cannot be blank.")
        return s


class InstagramWebhookPayload(BaseModel):
    sender_id: str = Field(..., min_length=2, max_length=120)
    sender_name: str = Field(default="Instagram Shopper", min_length=1, max_length=120)
    sender_handle: str = Field(..., min_length=2, max_length=120)
    message: str = Field(..., min_length=1, max_length=4000)
    thread_id: str | None = Field(default=None, max_length=120)


class WhatsAppWebhookPayload(BaseModel):
    from_phone: str = Field(..., min_length=5, max_length=40)
    profile_name: str = Field(default="WhatsApp Shopper", min_length=1, max_length=120)
    message: str = Field(..., min_length=1, max_length=4000)
    message_id: str | None = Field(default=None, max_length=120)


class ApprovalDecisionRequest(BaseModel):
    decision: Literal["approved", "rejected"]
    actor: str = Field(default="Brand Ops Manager", min_length=1, max_length=100)
    note: str = Field(..., min_length=2, max_length=1000)

    @field_validator("actor", "note")
    @classmethod
    def _non_blank(cls, v: str) -> str:
        s = v.strip()
        if not s:
            raise ValueError("Field cannot be blank.")
        return s


class ApprovalRuleUpdateRequest(BaseModel):
    threshold_value: float | None = Field(default=None, ge=0, le=100000)
    enabled: bool | None = None


class AgentConfigUpdateRequest(BaseModel):
    brand_voice: str | None = Field(default=None, min_length=5, max_length=2000)
    greeting_message: str | None = Field(default=None, min_length=5, max_length=1000)
    max_recommendations: int | None = Field(default=None, ge=1, le=6)
    enforce_catalog_grounding: bool | None = None
    auto_extract_memory: bool | None = None
    default_checkout_provider: Literal["shopify_storefront", "shopify_draft_order", "stripe_payment_link"] | None = None


class SettingsUpdateRequest(BaseModel):
    values: dict[str, Any]


# ── Health & Embeddable Widget ──────────────────────────────────────────


@app.get("/api/health")
def health() -> dict[str, Any]:
    db = get_db()
    live_keys = has_any_live_keys()
    return {
        "status": "ok",
        "app": "Open Shopping Agent",
        "version": "0.1.0",
        "port": get_port(),
        "brand_name": get_brand_name(),
        "store_url": get_store_url(),
        "currency": get_currency(),
        "ai_provider": active_ai_provider(),
        "is_demo_data": not live_keys,
        "has_live_keys": live_keys,
        "counts": {
            "products": db.count_products(),
            "shoppers": len(db.list_shoppers()),
            "conversations": db.count_conversations(),
            "pending_approvals": len(db.list_approvals(status="pending")),
        },
        "integrations": get_integrations_status(),
    }


@app.get("/widget.js")
def serve_widget_js() -> PlainTextResponse:
    return PlainTextResponse(
        render_widget_js(get_brand_name()),
        media_type="application/javascript; charset=utf-8",
        headers={"Cache-Control": "no-cache"},
    )


# ── Chat & Storefront Simulator ─────────────────────────────────────────


@app.post("/api/chat")
def post_chat(req: ChatRequest) -> dict[str, Any]:
    db = get_db()
    return handle_chat_turn(
        db,
        message=req.message,
        conversation_id=req.conversation_id,
        shopper_id=req.shopper_id,
        shopper_name=req.shopper_name,
        shopper_email=req.shopper_email,
        channel=req.channel,
    )


@app.post("/api/chat/events", status_code=201)
def log_chat_event(req: ChatEventRequest) -> dict[str, Any]:
    db = get_db()
    prod = db.get_product(req.product_id)
    if not prod:
        raise HTTPException(status_code=404, detail=f"Product '{req.product_id}' not found.")
    evt = db.log_event(
        event_type=req.event_type,
        channel=req.channel,
        conversation_id=req.conversation_id,
        shopper_id=req.shopper_id,
        product_id=prod["id"],
        is_demo=not has_any_live_keys(),
    )
    return {"event": evt}


# ── Grounded Catalog ────────────────────────────────────────────────────


@app.get("/api/catalog")
def list_catalog(
    q: str | None = Query(default=None),
    category: str | None = Query(default=None),
    min_price: float | None = Query(default=None, ge=0),
    max_price: float | None = Query(default=None, ge=0),
    in_stock_only: bool = Query(default=False),
    tag: str | None = Query(default=None),
) -> dict[str, Any]:
    if category and category not in VALID_CATEGORIES:
        raise HTTPException(status_code=400, detail=f"Invalid category '{category}'.")
    if min_price is not None and max_price is not None and min_price > max_price:
        raise HTTPException(status_code=400, detail="min_price cannot exceed max_price.")
    db = get_db()
    products = db.list_products(
        q=q,
        category=category,
        min_price=min_price,
        max_price=max_price,
        in_stock_only=in_stock_only,
        tag=tag,
    )
    return {
        "products": products,
        "total": len(products),
        "is_demo_data": not has_any_live_keys(),
        "grounding": "strict_catalog_verified",
    }


@app.get("/api/catalog/{product_id}")
def get_catalog_product(product_id: str) -> dict[str, Any]:
    db = get_db()
    prod = db.get_product(product_id)
    if not prod:
        raise HTTPException(status_code=404, detail="Product not found in catalog.")
    return {"product": prod}


@app.post("/api/catalog", status_code=201)
def create_catalog_product(req: ProductCreateRequest) -> dict[str, Any]:
    db = get_db()
    handle = (req.handle or slugify_handle(req.title)).strip().lower()
    variants = []
    if req.variants:
        for idx, v in enumerate(req.variants):
            variants.append(
                {
                    "id": v.id or f"var_{handle}_{idx+1}",
                    "sku": v.sku.strip(),
                    "title": v.title.strip(),
                    "option_name": v.option_name.strip(),
                    "option_value": v.option_value.strip(),
                    "price": float(v.price),
                    "inventory_qty": int(v.inventory_qty),
                    "in_stock": int(v.inventory_qty) > 0,
                }
            )
    else:
        variants.append(
            {
                "id": f"var_{handle}_default",
                "sku": f"SKU-{handle[:12].upper()}",
                "title": "Standard",
                "option_name": "Option",
                "option_value": "Standard",
                "price": float(req.price),
                "inventory_qty": 25,
                "in_stock": True,
            }
        )

    motif = "hoops" if req.category == "jewelry" else ("serum" if req.category == "skincare" else "hoodie")
    prod = db.upsert_product(
        {
            "handle": handle,
            "title": req.title,
            "category": req.category,
            "description": req.description,
            "price": float(req.price),
            "compare_at_price": req.compare_at_price,
            "currency": get_currency(),
            "image_svg_uri": make_product_svg_uri(title=req.title, category=req.category, motif=motif),
            "tags": [t.strip() for t in req.tags if t.strip()],
            "attributes": req.attributes,
            "variants": variants,
            "source": "manual",
            "is_demo": not has_any_live_keys(),
        }
    )
    return {"product": prod}


@app.patch("/api/catalog/{product_id}")
def update_catalog_product(product_id: str, req: ProductUpdateRequest) -> dict[str, Any]:
    db = get_db()
    existing = db.get_product(product_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Product not found.")
    updates = req.model_dump(exclude_unset=True)
    if "variants" in updates and updates["variants"] is not None:
        formatted = []
        for idx, v in enumerate(req.variants or []):
            formatted.append(
                {
                    "id": v.id or f"var_{existing['handle']}_{idx+1}",
                    "sku": v.sku.strip(),
                    "title": v.title.strip(),
                    "option_name": v.option_name.strip(),
                    "option_value": v.option_value.strip(),
                    "price": float(v.price),
                    "inventory_qty": int(v.inventory_qty),
                    "in_stock": int(v.inventory_qty) > 0,
                }
            )
        updates["variants"] = formatted
    merged = {**existing, **updates, "id": existing["id"]}
    updated = db.upsert_product(merged)
    return {"product": updated}


@app.delete("/api/catalog/{product_id}")
def delete_catalog_product(product_id: str) -> dict[str, Any]:
    db = get_db()
    if not db.delete_product(product_id):
        raise HTTPException(status_code=404, detail="Product not found.")
    return {"status": "deleted", "product_id": product_id}


@app.post("/api/catalog/sync")
def trigger_catalog_sync() -> dict[str, Any]:
    db = get_db()
    return sync_shopify_catalog(db)


# ── Cart & Checkout-Link Engine ─────────────────────────────────────────


@app.post("/api/carts/add", status_code=201)
def cart_add_item(req: CartAddRequest) -> dict[str, Any]:
    db = get_db()
    shopper_id = req.shopper_id
    if not shopper_id:
        if req.conversation_id:
            conv = db.get_conversation(req.conversation_id, include_messages=False)
            if conv:
                shopper_id = conv["shopper_id"]
    if not shopper_id:
        guest = db.create_shopper({"name": "Store Visitor", "is_demo": not has_any_live_keys()})
        shopper_id = guest["id"]

    try:
        cart = add_item_to_cart(
            db,
            shopper_id=shopper_id,
            product_id=req.product_id,
            variant_id=req.variant_id,
            quantity=req.quantity,
            cart_id=req.cart_id,
            conversation_id=req.conversation_id,
            channel=req.channel,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"cart": cart}


@app.get("/api/carts/{cart_id}")
def get_cart(cart_id: str) -> dict[str, Any]:
    db = get_db()
    cart = db.get_cart(cart_id)
    if not cart:
        raise HTTPException(status_code=404, detail="Cart not found.")
    return {"cart": cart}


@app.patch("/api/carts/{cart_id}/item")
def patch_cart_item(cart_id: str, req: CartItemUpdateRequest) -> dict[str, Any]:
    db = get_db()
    try:
        cart = update_cart_item_quantity(
            db, cart_id=cart_id, variant_id=req.variant_id, quantity=req.quantity
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"cart": cart}


@app.post("/api/carts/{cart_id}/checkout")
def checkout_cart(cart_id: str, req: CartCheckoutRequest) -> dict[str, Any]:
    db = get_db()
    try:
        res = create_checkout_for_cart(
            db,
            cart_id=cart_id,
            provider=req.provider,
            discount_code=req.discount_code,
            discount_pct=req.discount_pct,
            channel=req.channel,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return res


# ── Shopper Profiles (mem0-style Memory) ────────────────────────────────


@app.get("/api/shoppers")
def list_shoppers(q: str | None = Query(default=None)) -> dict[str, Any]:
    db = get_db()
    shoppers = db.list_shoppers(q=q)
    return {"shoppers": shoppers, "total": len(shoppers)}


@app.get("/api/shoppers/{shopper_id}")
def get_shopper(shopper_id: str) -> dict[str, Any]:
    db = get_db()
    shopper = db.get_shopper(shopper_id)
    if not shopper:
        raise HTTPException(status_code=404, detail="Shopper profile not found.")
    return {"shopper": shopper}


@app.post("/api/shoppers", status_code=201)
def create_shopper(req: ShopperCreateRequest) -> dict[str, Any]:
    if req.budget_min is not None and req.budget_max is not None and req.budget_min > req.budget_max:
        raise HTTPException(status_code=400, detail="budget_min cannot exceed budget_max.")
    db = get_db()
    shopper = db.create_shopper(
        {
            **req.model_dump(),
            "is_demo": not has_any_live_keys(),
        }
    )
    return {"shopper": shopper}


@app.patch("/api/shoppers/{shopper_id}")
def update_shopper(shopper_id: str, req: ShopperUpdateRequest) -> dict[str, Any]:
    db = get_db()
    existing = db.get_shopper(shopper_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Shopper profile not found.")
    updates = req.model_dump(exclude_unset=True)
    bmin = updates.get("budget_min", existing.get("budget_min"))
    bmax = updates.get("budget_max", existing.get("budget_max"))
    if bmin is not None and bmax is not None and float(bmin) > float(bmax):
        raise HTTPException(status_code=400, detail="budget_min cannot exceed budget_max.")
    updated = db.update_shopper(shopper_id, updates)
    return {"shopper": updated}


@app.delete("/api/shoppers/{shopper_id}")
def delete_shopper(shopper_id: str) -> dict[str, Any]:
    db = get_db()
    if not db.delete_shopper(shopper_id):
        raise HTTPException(status_code=404, detail="Shopper profile not found.")
    return {"status": "deleted", "shopper_id": shopper_id}


# ── Omnichannel Conversations & Inbox ───────────────────────────────────


@app.get("/api/conversations")
def list_conversations(
    channel: str | None = Query(default=None),
    status: str | None = Query(default=None),
    q: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
) -> dict[str, Any]:
    if channel and channel not in VALID_CHANNELS:
        raise HTTPException(status_code=400, detail=f"Invalid channel '{channel}'.")
    if status and status not in VALID_CONVERSATION_STATUSES:
        raise HTTPException(status_code=400, detail=f"Invalid status '{status}'.")
    db = get_db()
    items = db.list_conversations(channel=channel, status=status, q=q, limit=limit)
    all_convs = db.list_conversations(limit=500)
    channel_counts = {"web": 0, "instagram_dm": 0, "whatsapp": 0}
    for c in all_convs:
        if c["channel"] in channel_counts:
            channel_counts[c["channel"]] += 1
    return {
        "conversations": items,
        "total": len(items),
        "facets": {
            "channels": channel_counts,
            "human_takeover_count": sum(1 for c in all_convs if c["human_takeover"]),
        },
    }


@app.get("/api/conversations/{conversation_id}")
def get_conversation(conversation_id: str) -> dict[str, Any]:
    db = get_db()
    conv = db.get_conversation(conversation_id, include_messages=True)
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    shopper = db.get_shopper(conv["shopper_id"])
    cart = db.get_cart(conv["cart_id"]) if conv.get("cart_id") else None
    return {"conversation": conv, "shopper": shopper, "cart": cart}


@app.patch("/api/conversations/{conversation_id}")
def update_conversation(conversation_id: str, req: ConversationUpdateRequest) -> dict[str, Any]:
    db = get_db()
    existing = db.get_conversation(conversation_id, include_messages=False)
    if not existing:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    updates = req.model_dump(exclude_unset=True)
    if "human_takeover" in updates and "status" not in updates:
        updates["status"] = "human_takeover" if updates["human_takeover"] else "active"
    if updates.get("human_takeover") and not existing["human_takeover"]:
        db.log_event(
            event_type="human_handoff",
            channel=existing["channel"],
            conversation_id=conversation_id,
            shopper_id=existing["shopper_id"],
            metadata={"trigger": "inbox_toggle"},
            is_demo=existing["is_demo"],
        )
    updated = db.update_conversation(conversation_id, updates)
    return {"conversation": updated}


@app.post("/api/conversations/{conversation_id}/messages", status_code=201)
def post_conversation_message(
    conversation_id: str, req: ConversationMessageRequest
) -> dict[str, Any]:
    db = get_db()
    conv = db.get_conversation(conversation_id, include_messages=False)
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    shopper = db.get_shopper(conv["shopper_id"])
    outbound_preview = None
    if conv["channel"] in ("instagram_dm", "whatsapp"):
        recipient = (
            (shopper or {}).get("handle")
            or (shopper or {}).get("phone")
            or conv["shopper_name"]
        )
        outbound_preview = build_channel_outbound_preview(
            channel=conv["channel"], recipient=recipient, text=req.body
        )
    msg = db.add_message(
        conversation_id,
        sender_type=req.sender_type,
        sender_name=req.sender_name,
        body=req.body,
        outbound_preview=outbound_preview,
    )
    updated = db.get_conversation(conversation_id, include_messages=True)
    return {"message": msg, "conversation": updated, "outbound_preview": outbound_preview}


@app.delete("/api/conversations/{conversation_id}")
def delete_conversation(conversation_id: str) -> dict[str, Any]:
    db = get_db()
    if not db.delete_conversation(conversation_id):
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return {"status": "deleted", "conversation_id": conversation_id}


# ── Inbound Omnichannel Webhooks (Instagram DM & WhatsApp) ──────────────


@app.get("/api/webhooks/meta")
def webhook_meta_verify(
    hub_mode: str | None = Query(default=None, alias="hub.mode"),
    hub_verify_token: str | None = Query(default=None, alias="hub.verify_token"),
    hub_challenge: str | None = Query(default=None, alias="hub.challenge"),
) -> PlainTextResponse:
    expected = get_env("META_WEBHOOK_VERIFY_TOKEN", "").strip()
    if hub_mode != "subscribe" or not hub_challenge:
        raise HTTPException(status_code=400, detail="Missing hub.mode=subscribe or hub.challenge.")
    if expected and (not hub_verify_token or not hmac.compare_digest(hub_verify_token, expected)):
        raise HTTPException(status_code=403, detail="Meta webhook verify token mismatch.")
    return PlainTextResponse(hub_challenge)


@app.post("/api/webhooks/instagram", status_code=201)
def webhook_instagram_dm(
    payload: InstagramWebhookPayload,
    x_webhook_secret: str | None = Header(default=None),
) -> dict[str, Any]:
    _verify_webhook_secret(x_webhook_secret)
    db = get_db()
    turn = handle_chat_turn(
        db,
        message=payload.message,
        shopper_name=payload.sender_name,
        shopper_handle=payload.sender_handle,
        channel="instagram_dm",
        external_thread_id=payload.thread_id or payload.sender_id,
    )
    return {
        "status": "received",
        "channel": "instagram_dm",
        "conversation": turn["conversation"],
        "agent_message": turn["agent_message"],
        "outbound_preview": turn.get("outbound_preview"),
    }


@app.post("/api/webhooks/whatsapp", status_code=201)
def webhook_whatsapp(
    payload: WhatsAppWebhookPayload,
    x_webhook_secret: str | None = Header(default=None),
) -> dict[str, Any]:
    _verify_webhook_secret(x_webhook_secret)
    db = get_db()
    turn = handle_chat_turn(
        db,
        message=payload.message,
        shopper_name=payload.profile_name,
        shopper_phone=payload.from_phone,
        channel="whatsapp",
        external_thread_id=payload.message_id or payload.from_phone,
    )
    return {
        "status": "received",
        "channel": "whatsapp",
        "conversation": turn["conversation"],
        "agent_message": turn["agent_message"],
        "outbound_preview": turn.get("outbound_preview"),
    }


# ── Human-in-the-Loop Purchase Approval Gate ────────────────────────────


@app.get("/api/approvals")
def list_approvals(status: str | None = Query(default=None)) -> dict[str, Any]:
    if status and status not in VALID_APPROVAL_STATUSES:
        raise HTTPException(status_code=400, detail=f"Invalid approval status '{status}'.")
    db = get_db()
    approvals = db.list_approvals(status=status)
    return {
        "approvals": approvals,
        "total": len(approvals),
        "pending_count": sum(1 for a in db.list_approvals() if a["status"] == "pending"),
    }


@app.post("/api/approvals/{approval_id}/decide")
def decide_approval(approval_id: str, req: ApprovalDecisionRequest) -> dict[str, Any]:
    db = get_db()
    existing = db.get_approval(approval_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Approval request not found.")
    if existing["status"] != "pending":
        raise HTTPException(
            status_code=400,
            detail=f"Approval '{approval_id}' was already {existing['status']}.",
        )

    checkout_result = None
    audit_payload: dict[str, Any] = {}

    if req.decision == "approved" and existing.get("cart_id"):
        try:
            checkout_result = create_checkout_for_cart(
                db,
                cart_id=existing["cart_id"],
                provider=existing["checkout_provider"],
                discount_code=existing.get("promo_code"),
                discount_pct=existing.get("discount_pct"),
                bypass_approval=True,
            )
            audit_payload["checkout_url"] = checkout_result.get("checkout_url")
            audit_payload["mode"] = checkout_result.get("mode")
        except (LookupError, ValueError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    updated = db.decide_approval(
        approval_id,
        status=req.decision,
        actor=req.actor,
        note=req.note,
        payload=audit_payload,
    )

    # Notify conversation thread
    if existing.get("conversation_id") and db.get_conversation(existing["conversation_id"], include_messages=False):
        if req.decision == "approved":
            link_text = (
                f" Checkout link released: {checkout_result['checkout_url']}"
                if checkout_result and checkout_result.get("checkout_url")
                else ""
            )
            db.add_message(
                existing["conversation_id"],
                sender_type="system",
                sender_name=f"Approval Gate ({req.actor})",
                body=f"Approved ({req.note}).{link_text}",
                checkout_payload=checkout_result.get("checkout_payload") if checkout_result else None,
                approval_id=approval_id,
            )
        else:
            db.add_message(
                existing["conversation_id"],
                sender_type="system",
                sender_name=f"Approval Gate ({req.actor})",
                body=f"Request declined: {req.note}. Please adjust the cart or promo code to proceed.",
                approval_id=approval_id,
            )

    db.log_event(
        event_type=f"approval_{req.decision}",
        conversation_id=existing.get("conversation_id"),
        shopper_id=existing["shopper_id"],
        amount=existing["amount"],
        metadata={"approval_id": approval_id, "actor": req.actor},
        is_demo=not has_any_live_keys(),
    )

    return {"approval": updated, "checkout_result": checkout_result}


@app.get("/api/approvals/rules")
def list_approval_rules() -> dict[str, Any]:
    db = get_db()
    return {"rules": db.list_approval_rules()}


@app.patch("/api/approvals/rules/{rule_id}")
def update_approval_rule(rule_id: str, req: ApprovalRuleUpdateRequest) -> dict[str, Any]:
    db = get_db()
    if req.threshold_value is None and req.enabled is None:
        raise HTTPException(status_code=400, detail="Provide threshold_value or enabled to update.")
    updated = db.update_approval_rule(
        rule_id, threshold_value=req.threshold_value, enabled=req.enabled
    )
    if not updated:
        raise HTTPException(status_code=404, detail="Approval rule not found.")
    return {"rule": updated}


@app.get("/api/approvals/audit-logs")
def list_approval_audit_logs(limit: int = Query(default=100, ge=1, le=500)) -> dict[str, Any]:
    db = get_db()
    return {"logs": db.list_approval_audit_logs(limit=limit)}


# ── Agentic Commerce Protocols (UCP & ACP) ──────────────────────────────


@app.get("/.well-known/ucp")
def well_known_ucp(request: Request) -> dict[str, Any]:
    db = get_db()
    db.log_event(
        event_type="protocol_discovery",
        channel="web",
        metadata={"protocol": "ucp", "path": "/.well-known/ucp"},
        is_demo=not has_any_live_keys(),
    )
    return build_ucp_manifest(db, base_url=_origin_from_request(request))


@app.get("/api/protocols/ucp")
def api_protocols_ucp(request: Request) -> dict[str, Any]:
    db = get_db()
    return build_ucp_manifest(db, base_url=_origin_from_request(request))


@app.get("/api/protocols/ucp/search")
def ucp_catalog_search(
    q: str | None = Query(default=None),
    category: str | None = Query(default=None),
    min_price: float | None = Query(default=None, ge=0),
    max_price: float | None = Query(default=None, ge=0),
    in_stock_only: bool = Query(default=True),
) -> dict[str, Any]:
    if category and category not in VALID_CATEGORIES:
        raise HTTPException(status_code=400, detail=f"Invalid category '{category}'.")
    db = get_db()
    items = db.list_products(
        q=q,
        category=category,
        min_price=min_price,
        max_price=max_price,
        in_stock_only=in_stock_only,
    )
    return {
        "protocol": "universal-commerce-protocol",
        "capability": "dev.ucp.shopping.catalog.search",
        "total": len(items),
        "items": [
            {
                "id": p["id"],
                "handle": p["handle"],
                "title": p["title"],
                "category": p["category"],
                "price": {"amount": p["price"], "currency": p["currency"]},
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
            for p in items
        ],
    }


@app.get("/api/protocols/acp")
def api_protocols_acp(request: Request) -> dict[str, Any]:
    db = get_db()
    return build_acp_preview(db, base_url=_origin_from_request(request))


# ── Analytics & CSV Exports ─────────────────────────────────────────────


@app.get("/api/analytics/overview")
def analytics_overview() -> dict[str, Any]:
    db = get_db()
    return db.get_analytics_overview(is_demo_mode=not has_any_live_keys())


@app.get("/api/exports/conversations.csv")
def export_conversations_csv() -> StreamingResponse:
    db = get_db()
    convs = db.list_conversations(limit=1000)
    rows = [
        {
            "id": c["id"],
            "shopper_id": c["shopper_id"],
            "shopper_name": c["shopper_name"],
            "channel": c["channel"],
            "status": c["status"],
            "human_takeover": c["human_takeover"],
            "intent": c["intent"],
            "message_count": c["message_count"],
            "attributed_revenue": c["attributed_revenue"],
            "is_demo": c["is_demo"],
            "created_at": c["created_at"],
            "updated_at": c["updated_at"],
        }
        for c in convs
    ]
    return _rows_to_csv_response(
        rows,
        "open-shopping-agent-conversations.csv",
        [
            "id",
            "shopper_id",
            "shopper_name",
            "channel",
            "status",
            "human_takeover",
            "intent",
            "message_count",
            "attributed_revenue",
            "is_demo",
            "created_at",
            "updated_at",
        ],
    )


@app.get("/api/exports/shoppers.csv")
def export_shoppers_csv() -> StreamingResponse:
    db = get_db()
    shoppers = db.list_shoppers()
    rows = [
        {
            "id": s["id"],
            "name": s["name"],
            "email": s.get("email") or "",
            "phone": s.get("phone") or "",
            "handle": s.get("handle") or "",
            "size_preferences": "; ".join(f"{k}={v}" for k, v in (s.get("size_preferences") or {}).items()),
            "style_concerns": "; ".join(s.get("style_concerns") or []),
            "budget_min": s.get("budget_min") if s.get("budget_min") is not None else "",
            "budget_max": s.get("budget_max") if s.get("budget_max") is not None else "",
            "past_orders_count": len(s.get("past_orders") or []),
            "notes": s.get("notes") or "",
            "updated_at": s["updated_at"],
        }
        for s in shoppers
    ]
    return _rows_to_csv_response(
        rows,
        "open-shopping-agent-shoppers.csv",
        [
            "id",
            "name",
            "email",
            "phone",
            "handle",
            "size_preferences",
            "style_concerns",
            "budget_min",
            "budget_max",
            "past_orders_count",
            "notes",
            "updated_at",
        ],
    )


@app.get("/api/exports/analytics.csv")
def export_analytics_csv() -> StreamingResponse:
    db = get_db()
    overview = db.get_analytics_overview(is_demo_mode=not has_any_live_keys())
    return _rows_to_csv_response(
        overview["daily_series"],
        "open-shopping-agent-analytics.csv",
        ["date", "conversations", "impressions", "clicks", "add_to_cart", "checkouts", "revenue"],
    )


# ── Agent Config, Settings & Demo Reset ─────────────────────────────────


@app.get("/api/agent/config")
def get_agent_config() -> dict[str, Any]:
    db = get_db()
    return {"config": db.get_agent_config()}


@app.patch("/api/agent/config")
def patch_agent_config(req: AgentConfigUpdateRequest) -> dict[str, Any]:
    db = get_db()
    updates = req.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(status_code=400, detail="No agent config fields provided.")
    return {"config": db.update_agent_config(updates)}


@app.get("/api/settings")
def get_settings() -> dict[str, Any]:
    return {
        "settings": get_masked_settings(),
        "integrations": get_integrations_status(),
        "is_demo_data": not has_any_live_keys(),
    }


@app.put("/api/settings")
def update_settings(req: SettingsUpdateRequest) -> dict[str, Any]:
    try:
        result = save_env_settings(req.values)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {
        **result,
        "settings": get_masked_settings(),
        "integrations": get_integrations_status(),
        "is_demo_data": not has_any_live_keys(),
    }


@app.post("/api/demo/reset")
def reset_demo_data() -> dict[str, Any]:
    db = get_db()
    summary = seed_demo_database(db, reset=True)
    return {"status": "reset", "summary": summary}


# ── Frontend SPA Static Serving ─────────────────────────────────────────


if (WEB_DIST / "assets").exists():
    app.mount("/assets", StaticFiles(directory=str(WEB_DIST / "assets")), name="assets")


@app.get("/{full_path:path}")
def serve_spa(full_path: str):
    if full_path.startswith("api/"):
        raise HTTPException(status_code=404, detail="API endpoint not found.")
    if full_path:
        candidate = (WEB_DIST / full_path).resolve()
        if candidate.is_relative_to(WEB_DIST.resolve()) and candidate.is_file():
            return FileResponse(candidate)
    index_file = WEB_DIST / "index.html"
    if index_file.is_file():
        return FileResponse(index_file)
    return JSONResponse(
        status_code=200,
        content={
            "app": "Open Shopping Agent",
            "status": "backend_running",
            "hint": "Build frontend with: cd web && npm install && npm run build",
        },
    )
