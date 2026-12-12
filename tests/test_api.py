"""Comprehensive pytest suite covering every Open Shopping Agent API route, CRUD, exports, and 4xx validation."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.db import close_all_connections
from app.main import app


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path / "test_shopping_agent.duckdb"
    env_file = tmp_path / ".env"
    env_file.write_text("PORT=8112\nBRAND_NAME=Solstice Goods\n", encoding="utf-8")

    monkeypatch.setenv("DB_PATH", str(db_file))
    monkeypatch.setenv("SHOPPING_AGENT_ENV_PATH", str(env_file))
    # Clear any accidental live keys in test environment
    for key in (
        "OPENAI_API_KEY",
        "OPENAI_API_BASE",
        "ANTHROPIC_API_KEY",
        "SHOPIFY_SHOP_DOMAIN",
        "SHOPIFY_STOREFRONT_TOKEN",
        "SHOPIFY_ADMIN_TOKEN",
        "STRIPE_SECRET_KEY",
        "META_PAGE_ID",
        "META_PAGE_ACCESS_TOKEN",
        "WHATSAPP_PHONE_NUMBER_ID",
        "WHATSAPP_ACCESS_TOKEN",
        "WEBHOOK_SHARED_SECRET",
    ):
        monkeypatch.delenv(key, raising=False)

    close_all_connections()
    with TestClient(app) as tc:
        yield tc
    close_all_connections()


def test_health_and_widget(client: TestClient):
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["app"] == "Open Shopping Agent"
    assert body["is_demo_data"] is True
    assert body["counts"]["products"] >= 9
    assert body["counts"]["shoppers"] >= 5

    w_res = client.get("/widget.js")
    assert w_res.status_code == 200
    assert "javascript" in w_res.headers["content-type"]
    assert "/api/chat" in w_res.text
    assert "/api/carts/add" in w_res.text


def test_catalog_crud_and_sync_and_bad_input(client: TestClient):
    res = client.get("/api/catalog")
    assert res.status_code == 200
    initial_total = res.json()["total"]
    assert initial_total >= 9

    # Filter
    f_res = client.get("/api/catalog?category=jewelry&max_price=70")
    assert f_res.status_code == 200
    assert all(p["category"] == "jewelry" and p["price"] <= 70 for p in f_res.json()["products"])

    # Invalid category & inverted price range -> 400
    assert client.get("/api/catalog?category=invalid_cat").status_code == 400
    assert client.get("/api/catalog?min_price=100&max_price=50").status_code == 400

    # Create
    c_res = client.post(
        "/api/catalog",
        json={
            "title": "Waterproof Pearl Cuff",
            "category": "jewelry",
            "description": "18k gold waterproof ear cuff with freshwater pearl accent.",
            "price": 46.0,
            "tags": ["waterproof", "gold", "pearl"],
            "variants": [
                {
                    "sku": "SG-TEST-CUFF-1",
                    "title": "One Size / Gold",
                    "option_name": "Finish",
                    "option_value": "Gold",
                    "price": 46.0,
                    "inventory_qty": 12,
                }
            ],
        },
    )
    assert c_res.status_code == 201
    prod = c_res.json()["product"]
    pid = prod["id"]
    assert prod["image_svg_uri"].startswith("data:image/svg+xml;base64,")

    # Get single
    g_res = client.get(f"/api/catalog/{pid}")
    assert g_res.status_code == 200
    assert g_res.json()["product"]["title"] == "Waterproof Pearl Cuff"

    # Update
    u_res = client.patch(f"/api/catalog/{pid}", json={"price": 52.0})
    assert u_res.status_code == 200
    assert u_res.json()["product"]["price"] == 52.0

    # Delete
    d_res = client.delete(f"/api/catalog/{pid}")
    assert d_res.status_code == 200
    assert client.get(f"/api/catalog/{pid}").status_code == 404
    assert client.delete("/api/catalog/nonexistent").status_code == 404

    # Sync in demo mode
    s_res = client.post("/api/catalog/sync")
    assert s_res.status_code == 200
    assert s_res.json()["mode"] == "demo"

    # Bad create input -> 422
    assert client.post("/api/catalog", json={"title": "", "price": -5, "description": ""}).status_code == 422


def test_chat_grounding_memory_and_intents(client: TestClient):
    catalog_ids = {p["id"] for p in client.get("/api/catalog").json()["products"]}

    # 1. Product search + budget + size memory extraction
    res = client.post(
        "/api/chat",
        json={
            "message": "I wear size M and want waterproof gold jewelry under $80",
            "shopper_name": "Taylor Reid",
            "channel": "web",
        },
    )
    assert res.status_code == 200
    data = res.json()
    conv_id = data["conversation"]["id"]
    shopper = data["shopper"]
    assert shopper["size_preferences"].get("apparel") == "M"
    assert shopper["budget_max"] == 80.0
    assert "waterproof" in shopper["style_concerns"]

    cards = data["agent_message"]["product_cards"]
    assert len(cards) >= 1
    for card in cards:
        assert card["id"] in catalog_ids
        assert card["price"] <= 80.0

    # Log card click event
    ev_res = client.post(
        "/api/chat/events",
        json={
            "event_type": "card_click",
            "product_id": cards[0]["id"],
            "conversation_id": conv_id,
            "shopper_id": shopper["id"],
        },
    )
    assert ev_res.status_code == 201
    assert (
        client.post("/api/chat/events", json={"event_type": "card_click", "product_id": "fake_sku"}).status_code
        == 404
    )

    # 2. Order status lookup
    ord_res = client.post(
        "/api/chat",
        json={"message": "Where is my order #SG-1042?", "conversation_id": conv_id, "shopper_id": shopper["id"]},
    )
    assert ord_res.status_code == 200
    assert "#SG-1042" in ord_res.json()["agent_message"]["body"]

    # 3. Human handoff pauses AI replies
    ho_res = client.post(
        "/api/chat",
        json={"message": "Let me speak to a human specialist", "conversation_id": conv_id, "shopper_id": shopper["id"]},
    )
    assert ho_res.status_code == 200
    assert ho_res.json()["human_takeover"] is True

    paused_res = client.post(
        "/api/chat",
        json={"message": "Hello again?", "conversation_id": conv_id, "shopper_id": shopper["id"]},
    )
    assert paused_res.status_code == 200
    assert paused_res.json()["agent_message"] is None
    assert paused_res.json()["human_takeover"] is True

    # Blank message -> 422
    assert client.post("/api/chat", json={"message": "   "}).status_code == 422


def test_cart_checkout_adapters_and_approval_gate(client: TestClient):
    # Reject invented product ID (strict grounding)
    bad_add = client.post("/api/carts/add", json={"product_id": "invented_sku_999", "quantity": 1})
    assert bad_add.status_code == 404

    # Reject sold-out variant (Ring Size 8 has 0 inventory)
    sold_out = client.post(
        "/api/carts/add",
        json={"product_id": "prod_signet_ring", "variant_id": "var_ring_8", "quantity": 1},
    )
    assert sold_out.status_code == 400

    # Valid add + checkout below spend threshold with Shopify Storefront adapter
    add1 = client.post(
        "/api/carts/add",
        json={"shopper_id": "shp_maya", "product_id": "prod_gold_hoops", "variant_id": "var_hoops_18mm", "quantity": 1},
    )
    assert add1.status_code == 201
    cart_id = add1.json()["cart"]["id"]
    assert add1.json()["cart"]["total"] == 58.0

    # Get & update cart item
    assert client.get(f"/api/carts/{cart_id}").status_code == 200
    upd = client.patch(f"/api/carts/{cart_id}/item", json={"variant_id": "var_hoops_18mm", "quantity": 2})
    assert upd.status_code == 200
    assert upd.json()["cart"]["total"] == 116.0

    # Storefront checkout (auto-approved with WELCOME10)
    chk_sf = client.post(
        f"/api/carts/{cart_id}/checkout",
        json={"provider": "shopify_storefront", "discount_code": "WELCOME10"},
    )
    assert chk_sf.status_code == 200
    body_sf = chk_sf.json()
    assert body_sf["requires_approval"] is False
    assert "demo=true" in body_sf["checkout_url"]
    assert body_sf["checkout_payload"]["payload"]["operation"] == "cartCreate"

    # Stripe Payment Link adapter
    chk_stripe = client.post(
        f"/api/carts/{cart_id}/checkout",
        json={"provider": "stripe_payment_link"},
    )
    assert chk_stripe.status_code == 200
    assert chk_stripe.json()["checkout_payload"]["payload"]["endpoint"] == "https://api.stripe.com/v1/payment_links"

    # Trigger Approval Gate via spend threshold ($195 x 2 = $390 > $250)
    add_big = client.post(
        "/api/carts/add",
        json={"shopper_id": "shp_devon", "product_id": "prod_ripstop_jacket", "variant_id": "var_jkt_m", "quantity": 2},
    )
    assert add_big.status_code == 201
    big_cart_id = add_big.json()["cart"]["id"]
    chk_big = client.post(
        f"/api/carts/{big_cart_id}/checkout",
        json={"provider": "shopify_draft_order"},
    )
    assert chk_big.status_code == 200
    big_body = chk_big.json()
    assert big_body["requires_approval"] is True
    assert big_body["checkout_url"] is None
    approval_id = big_body["approval"]["id"]

    # Approve it -> releases checkout link + audit log
    dec = client.post(
        f"/api/approvals/{approval_id}/decide",
        json={"decision": "approved", "actor": "Ops Lead", "note": "Verified wholesale VIP order."},
    )
    assert dec.status_code == 200
    assert dec.json()["approval"]["status"] == "approved"
    assert dec.json()["checkout_result"]["checkout_url"] is not None

    # Double decision -> 400
    assert (
        client.post(
            f"/api/approvals/{approval_id}/decide",
            json={"decision": "rejected", "actor": "Ops Lead", "note": "Too late"},
        ).status_code
        == 400
    )

    # Approval rules & audit logs
    rules_res = client.get("/api/approvals/rules")
    assert rules_res.status_code == 200
    assert len(rules_res.json()["rules"]) >= 3
    patch_rule = client.patch("/api/approvals/rules/rule_spend_threshold", json={"threshold_value": 300.0})
    assert patch_rule.status_code == 200
    assert patch_rule.json()["rule"]["threshold_value"] == 300.0
    assert client.patch("/api/approvals/rules/nonexistent", json={"enabled": False}).status_code == 404

    logs_res = client.get("/api/approvals/audit-logs")
    assert logs_res.status_code == 200
    assert any(l["approval_id"] == approval_id for l in logs_res.json()["logs"])


def test_shoppers_crud_and_validation(client: TestClient):
    c_res = client.post(
        "/api/shoppers",
        json={
            "name": "Nora Vance",
            "email": "nora@example.com",
            "size_preferences": {"apparel": "S", "ring": "6"},
            "style_concerns": ["sensitive skin", "gold"],
            "budget_min": 40,
            "budget_max": 140,
            "notes": "Prefers fragrance-free formulas.",
        },
    )
    assert c_res.status_code == 201
    sid = c_res.json()["shopper"]["id"]

    assert client.get(f"/api/shoppers/{sid}").status_code == 200
    u_res = client.patch(f"/api/shoppers/{sid}", json={"budget_max": 180})
    assert u_res.status_code == 200
    assert u_res.json()["shopper"]["budget_max"] == 180.0

    # Bad email / inverted budget -> 4xx
    assert client.post("/api/shoppers", json={"name": "Bad", "email": "not-an-email"}).status_code == 422
    assert client.post("/api/shoppers", json={"name": "Bad", "budget_min": 200, "budget_max": 50}).status_code == 400

    assert client.delete(f"/api/shoppers/{sid}").status_code == 200
    assert client.get(f"/api/shoppers/{sid}").status_code == 404


def test_omnichannel_inbox_and_webhooks(client: TestClient, monkeypatch: pytest.MonkeyPatch):
    # Meta GET verification challenge
    v_res = client.get("/api/webhooks/meta?hub.mode=subscribe&hub.challenge=98765")
    assert v_res.status_code == 200
    assert v_res.text == "98765"
    assert client.get("/api/webhooks/meta?hub.mode=wrong").status_code == 400

    # Instagram DM inbound webhook
    ig_res = client.post(
        "/api/webhooks/instagram",
        json={
            "sender_id": "ig_user_77",
            "sender_name": "Sienna Cole",
            "sender_handle": "@siennacole",
            "message": "Do you have fragrance-free skincare for sensitive skin?",
        },
    )
    assert ig_res.status_code == 201
    ig_conv_id = ig_res.json()["conversation"]["id"]
    assert ig_res.json()["outbound_preview"]["channel"] == "instagram_dm"

    # WhatsApp inbound webhook
    wa_res = client.post(
        "/api/webhooks/whatsapp",
        json={
            "from_phone": "+14155550123",
            "profile_name": "Mateo Cruz",
            "message": "Show me waterproof jewelry under $65",
        },
    )
    assert wa_res.status_code == 201
    assert wa_res.json()["outbound_preview"]["channel"] == "whatsapp"

    # Human takeover + specialist reply + delete
    t_res = client.patch(f"/api/conversations/{ig_conv_id}", json={"human_takeover": True})
    assert t_res.status_code == 200
    assert t_res.json()["conversation"]["human_takeover"] is True

    m_res = client.post(
        f"/api/conversations/{ig_conv_id}/messages",
        json={"sender_type": "human", "sender_name": "Alex", "body": "Happy to help with your skincare routine!"},
    )
    assert m_res.status_code == 201
    assert m_res.json()["outbound_preview"]["mode"] == "dry_run"

    assert client.delete(f"/api/conversations/{ig_conv_id}").status_code == 200
    assert client.get(f"/api/conversations/{ig_conv_id}").status_code == 404

    # Webhook secret enforcement
    monkeypatch.setenv("WEBHOOK_SHARED_SECRET", "top-secret-123")
    unauth = client.post(
        "/api/webhooks/whatsapp",
        json={"from_phone": "+14155550123", "profile_name": "Test", "message": "Hi"},
    )
    assert unauth.status_code == 401
    auth = client.post(
        "/api/webhooks/whatsapp",
        headers={"X-Webhook-Secret": "top-secret-123"},
        json={"from_phone": "+14155550123", "profile_name": "Test", "message": "Hi"},
    )
    assert auth.status_code == 201


def test_protocols_ucp_and_acp(client: TestClient):
    wk = client.get("/.well-known/ucp")
    assert wk.status_code == 200
    wk_json = wk.json()
    assert wk_json["protocol"] == "universal-commerce-protocol"
    assert len(wk_json["capabilities"]) >= 4

    ucp = client.get("/api/protocols/ucp")
    assert ucp.status_code == 200
    assert ucp.json()["merchant"]["catalog_grounding"] == "strict_verified_skus_only"

    search = client.get("/api/protocols/ucp/search?q=waterproof&category=jewelry")
    assert search.status_code == 200
    assert search.json()["total"] >= 1

    acp = client.get("/api/protocols/acp")
    assert acp.status_code == 200
    assert acp.json()["protocol"] == "agentic-commerce-protocol"
    assert len(acp.json()["sample_checkout_session"]["line_items"]) >= 1


def test_analytics_and_csv_exports(client: TestClient):
    ov = client.get("/api/analytics/overview")
    assert ov.status_code == 200
    body = ov.json()
    assert body["is_demo_data"] is True
    assert body["kpis"]["conversations"] > 0
    assert len(body["daily_series"]) >= 1

    for path in (
        "/api/exports/conversations.csv",
        "/api/exports/shoppers.csv",
        "/api/exports/analytics.csv",
    ):
        res = client.get(path)
        assert res.status_code == 200
        assert "text/csv" in res.headers["content-type"]
        lines = [ln for ln in res.text.strip().splitlines() if ln]
        assert len(lines) >= 2


def test_settings_masking_injection_guard_and_agent_config(client: TestClient):
    # Agent config
    cfg = client.get("/api/agent/config")
    assert cfg.status_code == 200
    upd_cfg = client.patch("/api/agent/config", json={"max_recommendations": 4})
    assert upd_cfg.status_code == 200
    assert upd_cfg.json()["config"]["max_recommendations"] == 4

    # Settings save masks secrets and never echoes raw value
    raw_secret = "sk-test-super-secret-value-987654"
    s_put = client.put(
        "/api/settings",
        json={
            "values": {
                "BRAND_NAME": "Solstice Test",
                "OPENAI_API_KEY": raw_secret,
                "APPROVAL_SPEND_THRESHOLD": "325",
            }
        },
    )
    assert s_put.status_code == 200
    assert raw_secret not in s_put.text
    key_row = next(r for r in s_put.json()["settings"] if r["key"] == "OPENAI_API_KEY")
    assert key_row["configured"] is True
    assert "••••••" in key_row["masked_value"]

    # Reject newline / .env injection / bad domain / unknown key -> 400
    assert (
        client.put("/api/settings", json={"values": {"BRAND_NAME": "Good\nEVIL_KEY=1"}}).status_code == 400
    )
    assert (
        client.put("/api/settings", json={"values": {"OPENAI_API_BASE": "not-a-url"}}).status_code == 400
    )
    assert (
        client.put("/api/settings", json={"values": {"SHOPIFY_SHOP_DOMAIN": "evil.com"}}).status_code == 400
    )
    assert (
        client.put("/api/settings", json={"values": {"UNKNOWN_KEY": "abc"}}).status_code == 400
    )

    # Reset demo data & unknown API route 404
    assert client.post("/api/demo/reset").status_code == 200
    assert client.get("/api/does-not-exist").status_code == 404
