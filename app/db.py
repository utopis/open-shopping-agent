"""Thread-safe DuckDB persistence layer for Open Shopping Agent."""

from __future__ import annotations

import json
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import duckdb

from app.config import get_approval_max_discount_pct, get_approval_spend_threshold, get_currency, get_db_path

VALID_CHANNELS = {"web", "instagram_dm", "whatsapp"}
VALID_CONVERSATION_STATUSES = {"active", "human_takeover", "resolved"}
VALID_CATEGORIES = {"jewelry", "skincare", "apparel", "accessories", "general"}
VALID_CHECKOUT_PROVIDERS = {"shopify_storefront", "shopify_draft_order", "stripe_payment_link"}
VALID_APPROVAL_STATUSES = {"pending", "approved", "rejected"}

_CONN_LOCK = threading.RLock()
_CONNECTIONS: dict[str, duckdb.DuckDBPyConnection] = {}


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _json_dumps(value: Any) -> str:
    return json.dumps(value, ensure_ascii=True)


def _json_loads(raw: Any, fallback: Any) -> Any:
    if raw is None or raw == "":
        return fallback
    if isinstance(raw, (dict, list)):
        return raw
    try:
        return json.loads(raw)
    except (TypeError, json.JSONDecodeError):
        return fallback


def close_all_connections() -> None:
    with _CONN_LOCK:
        for conn in list(_CONNECTIONS.values()):
            try:
                conn.close()
            except Exception:
                pass
        _CONNECTIONS.clear()


class ShoppingAgentDB:
    """Thread-safe DuckDB data access object for products, shoppers, chats, carts, approvals, and analytics."""

    def __init__(self, db_path: Path | str | None = None) -> None:
        resolved = Path(db_path) if db_path is not None else get_db_path()
        resolved.parent.mkdir(parents=True, exist_ok=True)
        self.db_path = str(resolved.resolve())
        with _CONN_LOCK:
            conn = _CONNECTIONS.get(self.db_path)
            if conn is None:
                conn = duckdb.connect(self.db_path)
                _CONNECTIONS[self.db_path] = conn
                self._init_schema(conn)
            self._conn = conn

    def _init_schema(self, conn: duckdb.DuckDBPyConnection) -> None:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS products (
                id VARCHAR PRIMARY KEY,
                handle VARCHAR NOT NULL,
                title VARCHAR NOT NULL,
                category VARCHAR NOT NULL,
                description VARCHAR NOT NULL,
                price DOUBLE NOT NULL,
                compare_at_price DOUBLE,
                currency VARCHAR NOT NULL,
                image_svg_uri VARCHAR NOT NULL,
                tags_json VARCHAR NOT NULL,
                attributes_json VARCHAR NOT NULL,
                variants_json VARCHAR NOT NULL,
                source VARCHAR NOT NULL,
                shopify_gid VARCHAR,
                is_demo BOOLEAN NOT NULL,
                created_at VARCHAR NOT NULL,
                updated_at VARCHAR NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS shoppers (
                id VARCHAR PRIMARY KEY,
                name VARCHAR NOT NULL,
                email VARCHAR,
                phone VARCHAR,
                handle VARCHAR,
                channel_ids_json VARCHAR NOT NULL,
                size_preferences_json VARCHAR NOT NULL,
                style_concerns_json VARCHAR NOT NULL,
                budget_min DOUBLE,
                budget_max DOUBLE,
                past_orders_json VARCHAR NOT NULL,
                notes VARCHAR,
                is_demo BOOLEAN NOT NULL,
                created_at VARCHAR NOT NULL,
                updated_at VARCHAR NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS conversations (
                id VARCHAR PRIMARY KEY,
                shopper_id VARCHAR NOT NULL,
                shopper_name VARCHAR NOT NULL,
                channel VARCHAR NOT NULL,
                external_thread_id VARCHAR,
                status VARCHAR NOT NULL,
                human_takeover BOOLEAN NOT NULL,
                intent VARCHAR NOT NULL,
                cart_id VARCHAR,
                attributed_revenue DOUBLE NOT NULL,
                is_demo BOOLEAN NOT NULL,
                created_at VARCHAR NOT NULL,
                updated_at VARCHAR NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS messages (
                id VARCHAR PRIMARY KEY,
                conversation_id VARCHAR NOT NULL,
                sender_type VARCHAR NOT NULL,
                sender_name VARCHAR NOT NULL,
                body VARCHAR NOT NULL,
                product_cards_json VARCHAR NOT NULL,
                tool_calls_json VARCHAR NOT NULL,
                checkout_payload_json VARCHAR,
                approval_id VARCHAR,
                outbound_preview_json VARCHAR,
                created_at VARCHAR NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS carts (
                id VARCHAR PRIMARY KEY,
                conversation_id VARCHAR,
                shopper_id VARCHAR NOT NULL,
                items_json VARCHAR NOT NULL,
                discount_code VARCHAR,
                discount_pct DOUBLE NOT NULL,
                subtotal DOUBLE NOT NULL,
                discount_amount DOUBLE NOT NULL,
                total DOUBLE NOT NULL,
                currency VARCHAR NOT NULL,
                status VARCHAR NOT NULL,
                checkout_provider VARCHAR NOT NULL,
                checkout_url VARCHAR,
                checkout_payload_json VARCHAR,
                is_demo BOOLEAN NOT NULL,
                created_at VARCHAR NOT NULL,
                updated_at VARCHAR NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS approvals (
                id VARCHAR PRIMARY KEY,
                conversation_id VARCHAR,
                cart_id VARCHAR,
                shopper_id VARCHAR NOT NULL,
                shopper_name VARCHAR NOT NULL,
                request_type VARCHAR NOT NULL,
                status VARCHAR NOT NULL,
                amount DOUBLE NOT NULL,
                discount_pct DOUBLE NOT NULL,
                promo_code VARCHAR,
                reason VARCHAR NOT NULL,
                triggered_rule VARCHAR NOT NULL,
                proposed_payload_json VARCHAR NOT NULL,
                checkout_provider VARCHAR NOT NULL,
                decided_by VARCHAR,
                decision_note VARCHAR,
                decided_at VARCHAR,
                created_at VARCHAR NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS approval_rules (
                id VARCHAR PRIMARY KEY,
                name VARCHAR NOT NULL,
                rule_type VARCHAR NOT NULL,
                threshold_value DOUBLE NOT NULL,
                enabled BOOLEAN NOT NULL,
                description VARCHAR NOT NULL,
                updated_at VARCHAR NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS approval_audit_logs (
                id VARCHAR PRIMARY KEY,
                approval_id VARCHAR NOT NULL,
                action VARCHAR NOT NULL,
                actor VARCHAR NOT NULL,
                note VARCHAR NOT NULL,
                payload_json VARCHAR NOT NULL,
                created_at VARCHAR NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS analytics_events (
                id VARCHAR PRIMARY KEY,
                event_type VARCHAR NOT NULL,
                conversation_id VARCHAR,
                shopper_id VARCHAR,
                product_id VARCHAR,
                channel VARCHAR NOT NULL,
                amount DOUBLE NOT NULL,
                metadata_json VARCHAR NOT NULL,
                is_demo BOOLEAN NOT NULL,
                created_at VARCHAR NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS agent_config (
                id VARCHAR PRIMARY KEY,
                brand_voice VARCHAR NOT NULL,
                greeting_message VARCHAR NOT NULL,
                max_recommendations INTEGER NOT NULL,
                enforce_catalog_grounding BOOLEAN NOT NULL,
                auto_extract_memory BOOLEAN NOT NULL,
                default_checkout_provider VARCHAR NOT NULL,
                updated_at VARCHAR NOT NULL
            )
            """
        )
        self._ensure_defaults(conn)

    def _ensure_defaults(self, conn: duckdb.DuckDBPyConnection) -> None:
        row = conn.execute("SELECT COUNT(*) FROM agent_config").fetchone()
        if not row or row[0] == 0:
            now = utc_now_iso()
            conn.execute(
                """
                INSERT INTO agent_config VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    "default",
                    "Warm, direct, knowledgeable DTC shopping concierge. Quote exact product titles, prices, and stock strictly from catalog tool results. Never invent SKUs or promise unauthorized discounts.",
                    "Hi! I can help you find the right size, compare waterproof jewelry, skincare, or apparel, check an order, or build a cart ready for checkout.",
                    3,
                    True,
                    True,
                    "shopify_storefront",
                    now,
                ],
            )
        rules_row = conn.execute("SELECT COUNT(*) FROM approval_rules").fetchone()
        if not rules_row or rules_row[0] == 0:
            now = utc_now_iso()
            default_rules = [
                (
                    "rule_spend_threshold",
                    "High-Value Order Approval",
                    "spend_threshold",
                    get_approval_spend_threshold(),
                    True,
                    "Require human approval before generating checkout links for carts exceeding this dollar total.",
                    now,
                ),
                (
                    "rule_discount_cap",
                    "Discount Percentage Ceiling",
                    "discount_pct",
                    get_approval_max_discount_pct(),
                    True,
                    "Require human approval whenever a shopper or agent requests a discount above this percentage.",
                    now,
                ),
                (
                    "rule_custom_promo",
                    "Custom Promo Code Gate",
                    "custom_promo",
                    1.0,
                    True,
                    "Require human approval before applying unverified or custom VIP promo codes.",
                    now,
                ),
            ]
            for r in default_rules:
                conn.execute(
                    "INSERT INTO approval_rules VALUES (?, ?, ?, ?, ?, ?, ?)",
                    list(r),
                )

    def clear_all_data(self) -> None:
        with _CONN_LOCK:
            for tbl in (
                "messages",
                "conversations",
                "carts",
                "approvals",
                "approval_audit_logs",
                "analytics_events",
                "shoppers",
                "products",
                "approval_rules",
                "agent_config",
            ):
                self._conn.execute(f"DELETE FROM {tbl}")
            self._ensure_defaults(self._conn)

    # ── Products ────────────────────────────────────────────────────────

    def _row_to_product(self, row: tuple[Any, ...]) -> dict[str, Any]:
        variants = _json_loads(row[11], [])
        total_inventory = sum(int(v.get("inventory_qty", 0)) for v in variants)
        return {
            "id": row[0],
            "handle": row[1],
            "title": row[2],
            "category": row[3],
            "description": row[4],
            "price": float(row[5]),
            "compare_at_price": float(row[6]) if row[6] is not None else None,
            "currency": row[7],
            "image_svg_uri": row[8],
            "tags": _json_loads(row[9], []),
            "attributes": _json_loads(row[10], {}),
            "variants": variants,
            "in_stock": total_inventory > 0,
            "total_inventory": total_inventory,
            "source": row[12],
            "shopify_gid": row[13],
            "is_demo": bool(row[14]),
            "created_at": row[15],
            "updated_at": row[16],
        }

    def count_products(self) -> int:
        with _CONN_LOCK:
            row = self._conn.execute("SELECT COUNT(*) FROM products").fetchone()
            return int(row[0]) if row else 0

    def list_products(
        self,
        *,
        q: str | None = None,
        category: str | None = None,
        min_price: float | None = None,
        max_price: float | None = None,
        in_stock_only: bool = False,
        tag: str | None = None,
    ) -> list[dict[str, Any]]:
        with _CONN_LOCK:
            rows = self._conn.execute(
                "SELECT * FROM products ORDER BY category ASC, price ASC, title ASC"
            ).fetchall()
        products = [self._row_to_product(r) for r in rows]
        results: list[dict[str, Any]] = []
        q_tokens = [tok.strip().lower() for tok in (q or "").split() if len(tok.strip()) >= 2]
        tag_l = (tag or "").strip().lower()
        cat_l = (category or "").strip().lower()

        for p in products:
            if cat_l and p["category"].lower() != cat_l:
                continue
            if min_price is not None and p["price"] < min_price:
                continue
            if max_price is not None and p["price"] > max_price:
                continue
            if in_stock_only and not p["in_stock"]:
                continue
            if tag_l and not any(tag_l in str(t).lower() for t in p["tags"]):
                continue
            if q_tokens:
                haystack = " ".join(
                    [
                        p["title"],
                        p["handle"],
                        p["category"],
                        p["description"],
                        " ".join(str(t) for t in p["tags"]),
                        json.dumps(p["attributes"]),
                        " ".join(f"{v.get('title','')} {v.get('sku','')}" for v in p["variants"]),
                    ]
                ).lower()
                if not any(tok in haystack for tok in q_tokens):
                    continue
            results.append(p)
        return results

    def get_product(self, product_id: str) -> dict[str, Any] | None:
        with _CONN_LOCK:
            row = self._conn.execute(
                "SELECT * FROM products WHERE id = ? OR handle = ? LIMIT 1",
                [product_id, product_id],
            ).fetchone()
        return self._row_to_product(row) if row else None

    def upsert_product(self, data: dict[str, Any]) -> dict[str, Any]:
        now = utc_now_iso()
        pid = data.get("id") or f"prod_{uuid.uuid4().hex[:10]}"
        existing = self.get_product(pid)
        created_at = existing["created_at"] if existing else data.get("created_at", now)
        with _CONN_LOCK:
            self._conn.execute("DELETE FROM products WHERE id = ?", [pid])
            self._conn.execute(
                """
                INSERT INTO products VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    pid,
                    data["handle"],
                    data["title"],
                    data.get("category", "general"),
                    data.get("description", ""),
                    float(data["price"]),
                    float(data["compare_at_price"]) if data.get("compare_at_price") is not None else None,
                    data.get("currency", get_currency()),
                    data["image_svg_uri"],
                    _json_dumps(data.get("tags", [])),
                    _json_dumps(data.get("attributes", {})),
                    _json_dumps(data.get("variants", [])),
                    data.get("source", "demo"),
                    data.get("shopify_gid"),
                    bool(data.get("is_demo", True)),
                    created_at,
                    now,
                ],
            )
        return self.get_product(pid)  # type: ignore[return-value]

    def delete_product(self, product_id: str) -> bool:
        with _CONN_LOCK:
            existing = self.get_product(product_id)
            if not existing:
                return False
            self._conn.execute("DELETE FROM products WHERE id = ?", [existing["id"]])
            return True

    # ── Shoppers (mem0-style preference memory) ─────────────────────────

    def _row_to_shopper(self, row: tuple[Any, ...]) -> dict[str, Any]:
        return {
            "id": row[0],
            "name": row[1],
            "email": row[2],
            "phone": row[3],
            "handle": row[4],
            "channel_ids": _json_loads(row[5], {}),
            "size_preferences": _json_loads(row[6], {}),
            "style_concerns": _json_loads(row[7], []),
            "budget_min": float(row[8]) if row[8] is not None else None,
            "budget_max": float(row[9]) if row[9] is not None else None,
            "past_orders": _json_loads(row[10], []),
            "notes": row[11] or "",
            "is_demo": bool(row[12]),
            "created_at": row[13],
            "updated_at": row[14],
        }

    def list_shoppers(self, q: str | None = None) -> list[dict[str, Any]]:
        with _CONN_LOCK:
            rows = self._conn.execute("SELECT * FROM shoppers ORDER BY updated_at DESC").fetchall()
        items = [self._row_to_shopper(r) for r in rows]
        if not q:
            return items
        ql = q.strip().lower()
        return [
            s
            for s in items
            if ql
            in " ".join(
                [
                    s["name"],
                    s.get("email") or "",
                    s.get("phone") or "",
                    s.get("handle") or "",
                    " ".join(s.get("style_concerns", [])),
                    s.get("notes") or "",
                ]
            ).lower()
        ]

    def get_shopper(self, shopper_id: str) -> dict[str, Any] | None:
        with _CONN_LOCK:
            row = self._conn.execute("SELECT * FROM shoppers WHERE id = ?", [shopper_id]).fetchone()
        return self._row_to_shopper(row) if row else None

    def find_shopper_by_identity(
        self,
        *,
        email: str | None = None,
        phone: str | None = None,
        handle: str | None = None,
    ) -> dict[str, Any] | None:
        with _CONN_LOCK:
            if email:
                row = self._conn.execute(
                    "SELECT * FROM shoppers WHERE LOWER(email) = LOWER(?) LIMIT 1", [email.strip()]
                ).fetchone()
                if row:
                    return self._row_to_shopper(row)
            if phone:
                row = self._conn.execute(
                    "SELECT * FROM shoppers WHERE phone = ? LIMIT 1", [phone.strip()]
                ).fetchone()
                if row:
                    return self._row_to_shopper(row)
            if handle:
                row = self._conn.execute(
                    "SELECT * FROM shoppers WHERE LOWER(handle) = LOWER(?) LIMIT 1", [handle.strip()]
                ).fetchone()
                if row:
                    return self._row_to_shopper(row)
        return None

    def create_shopper(self, data: dict[str, Any]) -> dict[str, Any]:
        now = utc_now_iso()
        sid = data.get("id") or f"shp_{uuid.uuid4().hex[:10]}"
        with _CONN_LOCK:
            self._conn.execute(
                """
                INSERT INTO shoppers VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    sid,
                    data["name"],
                    data.get("email"),
                    data.get("phone"),
                    data.get("handle"),
                    _json_dumps(data.get("channel_ids", {})),
                    _json_dumps(data.get("size_preferences", {})),
                    _json_dumps(data.get("style_concerns", [])),
                    float(data["budget_min"]) if data.get("budget_min") is not None else None,
                    float(data["budget_max"]) if data.get("budget_max") is not None else None,
                    _json_dumps(data.get("past_orders", [])),
                    data.get("notes", ""),
                    bool(data.get("is_demo", True)),
                    data.get("created_at", now),
                    data.get("updated_at", now),
                ],
            )
        return self.get_shopper(sid)  # type: ignore[return-value]

    def update_shopper(self, shopper_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
        existing = self.get_shopper(shopper_id)
        if not existing:
            return None
        merged = {**existing, **updates, "id": shopper_id, "updated_at": utc_now_iso()}
        with _CONN_LOCK:
            self._conn.execute("DELETE FROM shoppers WHERE id = ?", [shopper_id])
            self._conn.execute(
                """
                INSERT INTO shoppers VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    merged["id"],
                    merged["name"],
                    merged.get("email"),
                    merged.get("phone"),
                    merged.get("handle"),
                    _json_dumps(merged.get("channel_ids", {})),
                    _json_dumps(merged.get("size_preferences", {})),
                    _json_dumps(merged.get("style_concerns", [])),
                    float(merged["budget_min"]) if merged.get("budget_min") is not None else None,
                    float(merged["budget_max"]) if merged.get("budget_max") is not None else None,
                    _json_dumps(merged.get("past_orders", [])),
                    merged.get("notes", ""),
                    bool(merged.get("is_demo", True)),
                    merged["created_at"],
                    merged["updated_at"],
                ],
            )
        return self.get_shopper(shopper_id)

    def merge_shopper_memory(
        self,
        shopper_id: str,
        *,
        size_preferences: dict[str, str] | None = None,
        style_concerns: list[str] | None = None,
        budget_min: float | None = None,
        budget_max: float | None = None,
        note: str | None = None,
    ) -> dict[str, Any] | None:
        existing = self.get_shopper(shopper_id)
        if not existing:
            return None
        sizes = dict(existing.get("size_preferences") or {})
        if size_preferences:
            sizes.update({k: str(v) for k, v in size_preferences.items() if v})
        concerns = list(existing.get("style_concerns") or [])
        if style_concerns:
            seen = {c.lower() for c in concerns}
            for item in style_concerns:
                cleaned = item.strip()
                if cleaned and cleaned.lower() not in seen:
                    concerns.append(cleaned)
                    seen.add(cleaned.lower())
        notes = existing.get("notes") or ""
        if note and note.strip() and note.strip() not in notes:
            notes = f"{notes}\n{note.strip()}".strip()
        return self.update_shopper(
            shopper_id,
            {
                "size_preferences": sizes,
                "style_concerns": concerns,
                "budget_min": budget_min if budget_min is not None else existing.get("budget_min"),
                "budget_max": budget_max if budget_max is not None else existing.get("budget_max"),
                "notes": notes,
            },
        )

    def delete_shopper(self, shopper_id: str) -> bool:
        with _CONN_LOCK:
            if not self.get_shopper(shopper_id):
                return False
            self._conn.execute("DELETE FROM shoppers WHERE id = ?", [shopper_id])
            return True

    # ── Conversations & Messages ────────────────────────────────────────

    def _row_to_message(self, row: tuple[Any, ...]) -> dict[str, Any]:
        return {
            "id": row[0],
            "conversation_id": row[1],
            "sender_type": row[2],
            "sender_name": row[3],
            "body": row[4],
            "product_cards": _json_loads(row[5], []),
            "tool_calls": _json_loads(row[6], []),
            "checkout_payload": _json_loads(row[7], None),
            "approval_id": row[8],
            "outbound_preview": _json_loads(row[9], None),
            "created_at": row[10],
        }

    def _row_to_conversation(
        self, row: tuple[Any, ...], include_messages: bool = False
    ) -> dict[str, Any]:
        conv: dict[str, Any] = {
            "id": row[0],
            "shopper_id": row[1],
            "shopper_name": row[2],
            "channel": row[3],
            "external_thread_id": row[4],
            "status": row[5],
            "human_takeover": bool(row[6]),
            "intent": row[7],
            "cart_id": row[8],
            "attributed_revenue": float(row[9]),
            "is_demo": bool(row[10]),
            "created_at": row[11],
            "updated_at": row[12],
        }
        with _CONN_LOCK:
            msg_rows = self._conn.execute(
                "SELECT * FROM messages WHERE conversation_id = ? ORDER BY created_at ASC, id ASC",
                [conv["id"]],
            ).fetchall()
        msgs = [self._row_to_message(m) for m in msg_rows]
        conv["message_count"] = len(msgs)
        conv["last_message"] = msgs[-1]["body"] if msgs else ""
        if include_messages:
            conv["messages"] = msgs
        return conv

    def count_conversations(self) -> int:
        with _CONN_LOCK:
            row = self._conn.execute("SELECT COUNT(*) FROM conversations").fetchone()
            return int(row[0]) if row else 0

    def list_conversations(
        self,
        *,
        channel: str | None = None,
        status: str | None = None,
        q: str | None = None,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        with _CONN_LOCK:
            rows = self._conn.execute(
                "SELECT * FROM conversations ORDER BY updated_at DESC LIMIT ?", [limit]
            ).fetchall()
        convs = [self._row_to_conversation(r, include_messages=False) for r in rows]
        out: list[dict[str, Any]] = []
        ql = (q or "").strip().lower()
        for c in convs:
            if channel and c["channel"] != channel:
                continue
            if status and c["status"] != status:
                continue
            if ql:
                hay = f"{c['shopper_name']} {c['channel']} {c['intent']} {c['last_message']}".lower()
                if ql not in hay:
                    continue
            out.append(c)
        return out

    def get_conversation(
        self, conversation_id: str, include_messages: bool = True
    ) -> dict[str, Any] | None:
        with _CONN_LOCK:
            row = self._conn.execute(
                "SELECT * FROM conversations WHERE id = ?", [conversation_id]
            ).fetchone()
        if not row:
            return None
        return self._row_to_conversation(row, include_messages=include_messages)

    def create_conversation(self, data: dict[str, Any]) -> dict[str, Any]:
        now = utc_now_iso()
        cid = data.get("id") or f"conv_{uuid.uuid4().hex[:10]}"
        with _CONN_LOCK:
            self._conn.execute(
                """
                INSERT INTO conversations VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    cid,
                    data["shopper_id"],
                    data["shopper_name"],
                    data.get("channel", "web"),
                    data.get("external_thread_id"),
                    data.get("status", "active"),
                    bool(data.get("human_takeover", False)),
                    data.get("intent", "general"),
                    data.get("cart_id"),
                    float(data.get("attributed_revenue", 0.0)),
                    bool(data.get("is_demo", True)),
                    data.get("created_at", now),
                    data.get("updated_at", now),
                ],
            )
        return self.get_conversation(cid, include_messages=True)  # type: ignore[return-value]

    def update_conversation(
        self, conversation_id: str, updates: dict[str, Any]
    ) -> dict[str, Any] | None:
        existing = self.get_conversation(conversation_id, include_messages=False)
        if not existing:
            return None
        merged = {**existing, **updates, "id": conversation_id, "updated_at": utc_now_iso()}
        with _CONN_LOCK:
            self._conn.execute("DELETE FROM conversations WHERE id = ?", [conversation_id])
            self._conn.execute(
                """
                INSERT INTO conversations VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    merged["id"],
                    merged["shopper_id"],
                    merged["shopper_name"],
                    merged["channel"],
                    merged.get("external_thread_id"),
                    merged["status"],
                    bool(merged["human_takeover"]),
                    merged["intent"],
                    merged.get("cart_id"),
                    float(merged.get("attributed_revenue", 0.0)),
                    bool(merged.get("is_demo", True)),
                    merged["created_at"],
                    merged["updated_at"],
                ],
            )
        return self.get_conversation(conversation_id, include_messages=True)

    def delete_conversation(self, conversation_id: str) -> bool:
        with _CONN_LOCK:
            if not self.get_conversation(conversation_id, include_messages=False):
                return False
            self._conn.execute("DELETE FROM messages WHERE conversation_id = ?", [conversation_id])
            self._conn.execute("DELETE FROM conversations WHERE id = ?", [conversation_id])
            return True

    def add_message(
        self,
        conversation_id: str,
        *,
        sender_type: str,
        sender_name: str,
        body: str,
        product_cards: list[dict[str, Any]] | None = None,
        tool_calls: list[dict[str, Any]] | None = None,
        checkout_payload: dict[str, Any] | None = None,
        approval_id: str | None = None,
        outbound_preview: dict[str, Any] | None = None,
        created_at: str | None = None,
    ) -> dict[str, Any]:
        now = created_at or utc_now_iso()
        mid = f"msg_{uuid.uuid4().hex[:12]}"
        with _CONN_LOCK:
            self._conn.execute(
                """
                INSERT INTO messages VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    mid,
                    conversation_id,
                    sender_type,
                    sender_name,
                    body,
                    _json_dumps(product_cards or []),
                    _json_dumps(tool_calls or []),
                    _json_dumps(checkout_payload) if checkout_payload is not None else None,
                    approval_id,
                    _json_dumps(outbound_preview) if outbound_preview is not None else None,
                    now,
                ],
            )
            self._conn.execute(
                "UPDATE conversations SET updated_at = ? WHERE id = ?",
                [now, conversation_id],
            )
            row = self._conn.execute("SELECT * FROM messages WHERE id = ?", [mid]).fetchone()
        return self._row_to_message(row)  # type: ignore[arg-type]

    # ── Carts ───────────────────────────────────────────────────────────

    def _row_to_cart(self, row: tuple[Any, ...]) -> dict[str, Any]:
        return {
            "id": row[0],
            "conversation_id": row[1],
            "shopper_id": row[2],
            "items": _json_loads(row[3], []),
            "discount_code": row[4],
            "discount_pct": float(row[5]),
            "subtotal": float(row[6]),
            "discount_amount": float(row[7]),
            "total": float(row[8]),
            "currency": row[9],
            "status": row[10],
            "checkout_provider": row[11],
            "checkout_url": row[12],
            "checkout_payload": _json_loads(row[13], None),
            "is_demo": bool(row[14]),
            "created_at": row[15],
            "updated_at": row[16],
        }

    def get_cart(self, cart_id: str) -> dict[str, Any] | None:
        with _CONN_LOCK:
            row = self._conn.execute("SELECT * FROM carts WHERE id = ?", [cart_id]).fetchone()
        return self._row_to_cart(row) if row else None

    def upsert_cart(self, data: dict[str, Any]) -> dict[str, Any]:
        now = utc_now_iso()
        cid = data.get("id") or f"cart_{uuid.uuid4().hex[:10]}"
        items = data.get("items", [])
        subtotal = round(sum(float(i["unit_price"]) * int(i["quantity"]) for i in items), 2)
        discount_pct = float(data.get("discount_pct", 0.0))
        discount_amount = round(subtotal * (discount_pct / 100.0), 2)
        total = round(max(0.0, subtotal - discount_amount), 2)
        existing = self.get_cart(cid)
        created_at = existing["created_at"] if existing else data.get("created_at", now)
        with _CONN_LOCK:
            self._conn.execute("DELETE FROM carts WHERE id = ?", [cid])
            self._conn.execute(
                """
                INSERT INTO carts VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    cid,
                    data.get("conversation_id"),
                    data["shopper_id"],
                    _json_dumps(items),
                    data.get("discount_code"),
                    discount_pct,
                    subtotal,
                    discount_amount,
                    total,
                    data.get("currency", get_currency()),
                    data.get("status", "open"),
                    data.get("checkout_provider", "shopify_storefront"),
                    data.get("checkout_url"),
                    _json_dumps(data["checkout_payload"]) if data.get("checkout_payload") is not None else None,
                    bool(data.get("is_demo", True)),
                    created_at,
                    now,
                ],
            )
        return self.get_cart(cid)  # type: ignore[return-value]

    # ── Approvals & Rules & Audit Logs ──────────────────────────────────

    def _row_to_approval(self, row: tuple[Any, ...]) -> dict[str, Any]:
        return {
            "id": row[0],
            "conversation_id": row[1],
            "cart_id": row[2],
            "shopper_id": row[3],
            "shopper_name": row[4],
            "request_type": row[5],
            "status": row[6],
            "amount": float(row[7]),
            "discount_pct": float(row[8]),
            "promo_code": row[9],
            "reason": row[10],
            "triggered_rule": row[11],
            "proposed_payload": _json_loads(row[12], {}),
            "checkout_provider": row[13],
            "decided_by": row[14],
            "decision_note": row[15],
            "decided_at": row[16],
            "created_at": row[17],
        }

    def list_approvals(self, status: str | None = None) -> list[dict[str, Any]]:
        with _CONN_LOCK:
            if status:
                rows = self._conn.execute(
                    "SELECT * FROM approvals WHERE status = ? ORDER BY created_at DESC", [status]
                ).fetchall()
            else:
                rows = self._conn.execute(
                    "SELECT * FROM approvals ORDER BY created_at DESC"
                ).fetchall()
        return [self._row_to_approval(r) for r in rows]

    def get_approval(self, approval_id: str) -> dict[str, Any] | None:
        with _CONN_LOCK:
            row = self._conn.execute("SELECT * FROM approvals WHERE id = ?", [approval_id]).fetchone()
        return self._row_to_approval(row) if row else None

    def create_approval(self, data: dict[str, Any]) -> dict[str, Any]:
        now = data.get("created_at") or utc_now_iso()
        aid = data.get("id") or f"apr_{uuid.uuid4().hex[:10]}"
        with _CONN_LOCK:
            self._conn.execute(
                """
                INSERT INTO approvals VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    aid,
                    data.get("conversation_id"),
                    data.get("cart_id"),
                    data["shopper_id"],
                    data["shopper_name"],
                    data["request_type"],
                    data.get("status", "pending"),
                    float(data.get("amount", 0.0)),
                    float(data.get("discount_pct", 0.0)),
                    data.get("promo_code"),
                    data["reason"],
                    data["triggered_rule"],
                    _json_dumps(data.get("proposed_payload", {})),
                    data.get("checkout_provider", "shopify_storefront"),
                    data.get("decided_by"),
                    data.get("decision_note"),
                    data.get("decided_at"),
                    now,
                ],
            )
        self.add_approval_audit_log(
            approval_id=aid,
            action="requested",
            actor="Shopping Agent",
            note=data["reason"],
            payload={"triggered_rule": data["triggered_rule"], "amount": float(data.get("amount", 0.0))},
            created_at=now,
        )
        return self.get_approval(aid)  # type: ignore[return-value]

    def decide_approval(
        self,
        approval_id: str,
        *,
        status: str,
        actor: str,
        note: str,
        payload: dict[str, Any] | None = None,
    ) -> dict[str, Any] | None:
        existing = self.get_approval(approval_id)
        if not existing:
            return None
        now = utc_now_iso()
        with _CONN_LOCK:
            self._conn.execute(
                """
                UPDATE approvals
                SET status = ?, decided_by = ?, decision_note = ?, decided_at = ?
                WHERE id = ?
                """,
                [status, actor, note, now, approval_id],
            )
        self.add_approval_audit_log(
            approval_id=approval_id,
            action=status,
            actor=actor,
            note=note,
            payload=payload or {},
            created_at=now,
        )
        return self.get_approval(approval_id)

    def add_approval_audit_log(
        self,
        *,
        approval_id: str,
        action: str,
        actor: str,
        note: str,
        payload: dict[str, Any] | None = None,
        created_at: str | None = None,
    ) -> dict[str, Any]:
        now = created_at or utc_now_iso()
        lid = f"alog_{uuid.uuid4().hex[:10]}"
        with _CONN_LOCK:
            self._conn.execute(
                "INSERT INTO approval_audit_logs VALUES (?, ?, ?, ?, ?, ?, ?)",
                [lid, approval_id, action, actor, note, _json_dumps(payload or {}), now],
            )
        return {
            "id": lid,
            "approval_id": approval_id,
            "action": action,
            "actor": actor,
            "note": note,
            "payload": payload or {},
            "created_at": now,
        }

    def list_approval_audit_logs(self, limit: int = 100) -> list[dict[str, Any]]:
        with _CONN_LOCK:
            rows = self._conn.execute(
                "SELECT * FROM approval_audit_logs ORDER BY created_at DESC LIMIT ?", [limit]
            ).fetchall()
        return [
            {
                "id": r[0],
                "approval_id": r[1],
                "action": r[2],
                "actor": r[3],
                "note": r[4],
                "payload": _json_loads(r[5], {}),
                "created_at": r[6],
            }
            for r in rows
        ]

    def list_approval_rules(self) -> list[dict[str, Any]]:
        with _CONN_LOCK:
            rows = self._conn.execute("SELECT * FROM approval_rules ORDER BY id ASC").fetchall()
        return [
            {
                "id": r[0],
                "name": r[1],
                "rule_type": r[2],
                "threshold_value": float(r[3]),
                "enabled": bool(r[4]),
                "description": r[5],
                "updated_at": r[6],
            }
            for r in rows
        ]

    def update_approval_rule(
        self, rule_id: str, *, threshold_value: float | None = None, enabled: bool | None = None
    ) -> dict[str, Any] | None:
        rules = {r["id"]: r for r in self.list_approval_rules()}
        if rule_id not in rules:
            return None
        current = rules[rule_id]
        new_threshold = float(threshold_value) if threshold_value is not None else current["threshold_value"]
        new_enabled = bool(enabled) if enabled is not None else current["enabled"]
        now = utc_now_iso()
        with _CONN_LOCK:
            self._conn.execute(
                "UPDATE approval_rules SET threshold_value = ?, enabled = ?, updated_at = ? WHERE id = ?",
                [new_threshold, new_enabled, now, rule_id],
            )
        return {**current, "threshold_value": new_threshold, "enabled": new_enabled, "updated_at": now}

    # ── Agent Config ────────────────────────────────────────────────────

    def get_agent_config(self) -> dict[str, Any]:
        with _CONN_LOCK:
            row = self._conn.execute("SELECT * FROM agent_config WHERE id = 'default'").fetchone()
        if not row:
            self._ensure_defaults(self._conn)
            with _CONN_LOCK:
                row = self._conn.execute("SELECT * FROM agent_config WHERE id = 'default'").fetchone()
        return {
            "id": row[0],
            "brand_voice": row[1],
            "greeting_message": row[2],
            "max_recommendations": int(row[3]),
            "enforce_catalog_grounding": bool(row[4]),
            "auto_extract_memory": bool(row[5]),
            "default_checkout_provider": row[6],
            "updated_at": row[7],
        }

    def update_agent_config(self, updates: dict[str, Any]) -> dict[str, Any]:
        current = self.get_agent_config()
        merged = {**current, **updates, "updated_at": utc_now_iso()}
        with _CONN_LOCK:
            self._conn.execute("DELETE FROM agent_config WHERE id = 'default'")
            self._conn.execute(
                "INSERT INTO agent_config VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                [
                    "default",
                    merged["brand_voice"],
                    merged["greeting_message"],
                    int(merged["max_recommendations"]),
                    bool(merged["enforce_catalog_grounding"]),
                    bool(merged["auto_extract_memory"]),
                    merged["default_checkout_provider"],
                    merged["updated_at"],
                ],
            )
        return self.get_agent_config()

    # ── Analytics Events ────────────────────────────────────────────────

    def log_event(
        self,
        *,
        event_type: str,
        channel: str = "web",
        conversation_id: str | None = None,
        shopper_id: str | None = None,
        product_id: str | None = None,
        amount: float = 0.0,
        metadata: dict[str, Any] | None = None,
        is_demo: bool = True,
        created_at: str | None = None,
    ) -> dict[str, Any]:
        now = created_at or utc_now_iso()
        eid = f"evt_{uuid.uuid4().hex[:12]}"
        with _CONN_LOCK:
            self._conn.execute(
                "INSERT INTO analytics_events VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                [
                    eid,
                    event_type,
                    conversation_id,
                    shopper_id,
                    product_id,
                    channel,
                    float(amount),
                    _json_dumps(metadata or {}),
                    bool(is_demo),
                    now,
                ],
            )
        return {
            "id": eid,
            "event_type": event_type,
            "channel": channel,
            "conversation_id": conversation_id,
            "shopper_id": shopper_id,
            "product_id": product_id,
            "amount": float(amount),
            "metadata": metadata or {},
            "is_demo": bool(is_demo),
            "created_at": now,
        }

    def list_analytics_events(self, limit: int = 5000) -> list[dict[str, Any]]:
        with _CONN_LOCK:
            rows = self._conn.execute(
                "SELECT * FROM analytics_events ORDER BY created_at ASC LIMIT ?", [limit]
            ).fetchall()
        return [
            {
                "id": r[0],
                "event_type": r[1],
                "conversation_id": r[2],
                "shopper_id": r[3],
                "product_id": r[4],
                "channel": r[5],
                "amount": float(r[6]),
                "metadata": _json_loads(r[7], {}),
                "is_demo": bool(r[8]),
                "created_at": r[9],
            }
            for r in rows
        ]

    def get_analytics_overview(self, is_demo_mode: bool) -> dict[str, Any]:
        events = self.list_analytics_events(limit=10000)
        conversations = self.list_conversations(limit=1000)
        approvals = self.list_approvals()

        counts: dict[str, int] = {}
        attributed_revenue = 0.0
        by_day: dict[str, dict[str, Any]] = {}
        by_channel: dict[str, dict[str, Any]] = {
            "web": {"channel": "web", "conversations": 0, "checkouts": 0, "revenue": 0.0},
            "instagram_dm": {"channel": "instagram_dm", "conversations": 0, "checkouts": 0, "revenue": 0.0},
            "whatsapp": {"channel": "whatsapp", "conversations": 0, "checkouts": 0, "revenue": 0.0},
        }
        product_perf: dict[str, dict[str, Any]] = {}

        for e in events:
            et = e["event_type"]
            counts[et] = counts.get(et, 0) + 1
            day = str(e["created_at"])[:10]
            if day not in by_day:
                by_day[day] = {
                    "date": day,
                    "conversations": 0,
                    "impressions": 0,
                    "clicks": 0,
                    "add_to_cart": 0,
                    "checkouts": 0,
                    "revenue": 0.0,
                }
            ch = e["channel"] if e["channel"] in by_channel else "web"

            if et == "conversation_started":
                by_day[day]["conversations"] += 1
                by_channel[ch]["conversations"] += 1
            elif et == "card_impression":
                by_day[day]["impressions"] += 1
            elif et == "card_click":
                by_day[day]["clicks"] += 1
            elif et == "add_to_cart":
                by_day[day]["add_to_cart"] += 1
            elif et == "checkout_created":
                by_day[day]["checkouts"] += 1
                by_channel[ch]["checkouts"] += 1
            elif et == "order_attributed":
                attributed_revenue += float(e["amount"])
                by_day[day]["revenue"] = round(by_day[day]["revenue"] + float(e["amount"]), 2)
                by_channel[ch]["revenue"] = round(by_channel[ch]["revenue"] + float(e["amount"]), 2)

            pid = e.get("product_id")
            if pid:
                if pid not in product_perf:
                    product_perf[pid] = {
                        "product_id": pid,
                        "impressions": 0,
                        "clicks": 0,
                        "add_to_cart": 0,
                    }
                if et == "card_impression":
                    product_perf[pid]["impressions"] += 1
                elif et == "card_click":
                    product_perf[pid]["clicks"] += 1
                elif et == "add_to_cart":
                    product_perf[pid]["add_to_cart"] += 1

        total_conversations = max(counts.get("conversation_started", 0), len(conversations))
        impressions = counts.get("card_impression", 0)
        clicks = counts.get("card_click", 0)
        add_to_carts = counts.get("add_to_cart", 0)
        checkouts = counts.get("checkout_created", 0)
        handoffs = counts.get("human_handoff", 0)

        ctr = round((clicks / impressions) * 100, 1) if impressions > 0 else 0.0
        atc_rate = round((add_to_carts / impressions) * 100, 1) if impressions > 0 else 0.0
        checkout_rate = round((checkouts / total_conversations) * 100, 1) if total_conversations > 0 else 0.0
        handoff_rate = round((handoffs / total_conversations) * 100, 1) if total_conversations > 0 else 0.0

        products_by_id = {p["id"]: p for p in self.list_products()}
        top_products = []
        for pid, stats in product_perf.items():
            prod = products_by_id.get(pid)
            imp = stats["impressions"]
            top_products.append(
                {
                    "product_id": pid,
                    "title": prod["title"] if prod else pid,
                    "category": prod["category"] if prod else "general",
                    "price": prod["price"] if prod else 0.0,
                    "impressions": imp,
                    "clicks": stats["clicks"],
                    "add_to_cart": stats["add_to_cart"],
                    "ctr": round((stats["clicks"] / imp) * 100, 1) if imp > 0 else 0.0,
                }
            )
        top_products.sort(key=lambda x: (x["add_to_cart"], x["clicks"], x["impressions"]), reverse=True)

        daily_series = [by_day[k] for k in sorted(by_day.keys())]

        return {
            "is_demo_data": is_demo_mode,
            "kpis": {
                "conversations": total_conversations,
                "card_impressions": impressions,
                "card_clicks": clicks,
                "card_ctr_pct": ctr,
                "add_to_cart_count": add_to_carts,
                "add_to_cart_rate_pct": atc_rate,
                "checkouts_created": checkouts,
                "checkout_conversion_pct": checkout_rate,
                "attributed_revenue": round(attributed_revenue, 2),
                "handoff_count": handoffs,
                "handoff_rate_pct": handoff_rate,
                "pending_approvals": sum(1 for a in approvals if a["status"] == "pending"),
            },
            "funnel": [
                {"stage": "Conversations", "value": total_conversations},
                {"stage": "Card Impressions", "value": impressions},
                {"stage": "Card Clicks", "value": clicks},
                {"stage": "Add to Cart", "value": add_to_carts},
                {"stage": "Checkout Links", "value": checkouts},
            ],
            "daily_series": daily_series,
            "channel_breakdown": list(by_channel.values()),
            "top_products": top_products[:8],
        }
