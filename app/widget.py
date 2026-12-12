"""Zero-dependency vanilla JS embeddable storefront chat widget served at /widget.js."""

from __future__ import annotations

import json


def render_widget_js(brand_name: str) -> str:
    brand_json = json.dumps(brand_name)
    return f"""(function () {{
  if (window.__OPEN_SHOPPING_AGENT_LOADED__) return;
  window.__OPEN_SHOPPING_AGENT_LOADED__ = true;

  var scriptEl = document.currentScript;
  var baseOrigin = (scriptEl && scriptEl.src)
    ? new URL(scriptEl.src, window.location.href).origin
    : window.location.origin;

  var BRAND = {brand_json};
  var conversationId = null;
  var shopperId = null;
  var cartId = null;
  var isOpen = false;
  var sending = false;

  var style = document.createElement('style');
  style.textContent = [
    '.osa-launcher{{position:fixed;bottom:20px;right:20px;z-index:2147483000;background:#10b981;color:#052e16;border:none;border-radius:999px;padding:12px 18px;font:600 14px/1 Inter,system-ui,sans-serif;cursor:pointer;box-shadow:0 12px 30px rgba(0,0,0,.35);display:flex;align-items:center;gap:8px;}}',
    '.osa-launcher:hover{{background:#34d399;}}',
    '.osa-panel{{position:fixed;bottom:78px;right:20px;z-index:2147483000;width:380px;max-width:calc(100vw - 24px);height:560px;max-height:calc(100vh - 104px);background:#09090b;color:#f4f4f6;border:1px solid rgba(255,255,255,.12);border-radius:16px;box-shadow:0 24px 60px rgba(0,0,0,.55);display:none;flex-direction:column;overflow:hidden;font-family:Inter,system-ui,sans-serif;}}',
    '.osa-panel.open{{display:flex;}}',
    '.osa-hdr{{padding:14px 16px;background:#111114;border-bottom:1px solid rgba(255,255,255,.08);display:flex;justify-content:space-between;align-items:center;}}',
    '.osa-title{{font-size:14px;font-weight:600;color:#f4f4f6;}}',
    '.osa-sub{{font-size:11px;color:#9496a1;margin-top:2px;}}',
    '.osa-close{{background:transparent;border:none;color:#9496a1;font-size:18px;cursor:pointer;padding:4px 8px;}}',
    '.osa-body{{flex:1;overflow-y:auto;padding:14px;display:flex;flex-direction:column;gap:12px;}}',
    '.osa-msg{{max-width:88%;padding:10px 12px;border-radius:12px;font-size:13px;line-height:1.45;word-wrap:break-word;}}',
    '.osa-msg.shopper{{align-self:flex-end;background:#10b981;color:#052e16;font-weight:500;}}',
    '.osa-msg.agent{{align-self:flex-start;background:#18181d;border:1px solid rgba(255,255,255,.08);color:#f4f4f6;}}',
    '.osa-cards{{display:flex;flex-direction:column;gap:10px;margin-top:8px;}}',
    '.osa-card{{background:#111114;border:1px solid rgba(255,255,255,.1);border-radius:12px;overflow:hidden;}}',
    '.osa-card img{{width:100%;height:120px;object-fit:cover;display:block;background:#18181d;}}',
    '.osa-card-inner{{padding:10px;display:flex;flex-direction:column;gap:6px;}}',
    '.osa-card-top{{display:flex;justify-content:space-between;align-items:flex-start;gap:8px;}}',
    '.osa-card-title{{font-size:13px;font-weight:600;color:#f4f4f6;}}',
    '.osa-card-price{{font-size:13px;font-weight:600;color:#34d399;white-space:nowrap;}}',
    '.osa-badge{{display:inline-block;font-size:10px;padding:2px 6px;border-radius:999px;background:rgba(16,185,129,.15);color:#34d399;font-weight:600;}}',
    '.osa-select{{width:100%;background:#18181d;color:#f4f4f6;border:1px solid rgba(255,255,255,.12);border-radius:8px;padding:6px 8px;font-size:12px;}}',
    '.osa-actions{{display:flex;gap:6px;margin-top:4px;}}',
    '.osa-btn{{flex:1;padding:7px 8px;border-radius:8px;font-size:12px;font-weight:600;cursor:pointer;border:1px solid rgba(255,255,255,.12);}}',
    '.osa-btn-sec{{background:#18181d;color:#f4f4f6;}}',
    '.osa-btn-pri{{background:#10b981;color:#052e16;border-color:#10b981;}}',
    '.osa-form{{display:flex;gap:8px;padding:12px;background:#111114;border-top:1px solid rgba(255,255,255,.08);}}',
    '.osa-input{{flex:1;background:#18181d;border:1px solid rgba(255,255,255,.12);border-radius:8px;padding:9px 10px;color:#f4f4f6;font-size:13px;outline:none;}}',
    '.osa-send{{background:#10b981;color:#052e16;border:none;border-radius:8px;padding:0 14px;font-weight:600;font-size:13px;cursor:pointer;}}'
  ].join('');
  document.head.appendChild(style);

  var launcher = document.createElement('button');
  launcher.className = 'osa-launcher';
  launcher.type = 'button';
  launcher.textContent = 'Shop with AI';

  var panel = document.createElement('div');
  panel.className = 'osa-panel';
  panel.innerHTML =
    '<div class="osa-hdr">' +
      '<div><div class="osa-title">' + BRAND + ' Shopping Agent</div>' +
      '<div class="osa-sub">Verified catalog recommendations & instant cart</div></div>' +
      '<button type="button" class="osa-close" aria-label="Close">&times;</button>' +
    '</div>' +
    '<div class="osa-body"></div>' +
    '<form class="osa-form">' +
      '<input class="osa-input" type="text" placeholder="Ask about products, sizing, or orders..." />' +
      '<button class="osa-send" type="submit">Send</button>' +
    '</form>';

  document.body.appendChild(launcher);
  document.body.appendChild(panel);

  var bodyEl = panel.querySelector('.osa-body');
  var formEl = panel.querySelector('.osa-form');
  var inputEl = panel.querySelector('.osa-input');
  var closeEl = panel.querySelector('.osa-close');

  function appendMessage(role, text, cards) {{
    var wrap = document.createElement('div');
    wrap.className = 'osa-msg ' + role;
    var p = document.createElement('div');
    p.textContent = text;
    wrap.appendChild(p);

    if (cards && cards.length) {{
      var cardsEl = document.createElement('div');
      cardsEl.className = 'osa-cards';
      cards.forEach(function (prod) {{
        var card = document.createElement('div');
        card.className = 'osa-card';

        var img = document.createElement('img');
        img.src = prod.image_svg_uri || '';
        img.alt = prod.title || 'Product';
        card.appendChild(img);

        var inner = document.createElement('div');
        inner.className = 'osa-card-inner';

        var top = document.createElement('div');
        top.className = 'osa-card-top';
        var title = document.createElement('div');
        title.className = 'osa-card-title';
        title.textContent = prod.title;
        var price = document.createElement('div');
        price.className = 'osa-card-price';
        price.textContent = '$' + Number(prod.price || 0).toFixed(2);
        top.appendChild(title);
        top.appendChild(price);
        inner.appendChild(top);

        var badge = document.createElement('span');
        badge.className = 'osa-badge';
        badge.textContent = prod.in_stock ? ('In Stock (' + prod.total_inventory + ')') : 'Out of Stock';
        inner.appendChild(badge);

        var select = document.createElement('select');
        select.className = 'osa-select';
        (prod.variants || []).forEach(function (v) {{
          var opt = document.createElement('option');
          opt.value = v.id;
          opt.disabled = !v.in_stock;
          opt.textContent = v.title + ' - $' + Number(v.price).toFixed(2) + (v.in_stock ? '' : ' (Sold Out)');
          select.appendChild(opt);
        }});
        inner.appendChild(select);

        var actions = document.createElement('div');
        actions.className = 'osa-actions';

        var addBtn = document.createElement('button');
        addBtn.type = 'button';
        addBtn.className = 'osa-btn osa-btn-sec';
        addBtn.textContent = 'Add to Cart';
        addBtn.addEventListener('click', function () {{
          addToCart(prod.id, select.value, false);
        }});

        var buyBtn = document.createElement('button');
        buyBtn.type = 'button';
        buyBtn.className = 'osa-btn osa-btn-pri';
        buyBtn.textContent = 'Checkout Now';
        buyBtn.addEventListener('click', function () {{
          addToCart(prod.id, select.value, true);
        }});

        actions.appendChild(addBtn);
        actions.appendChild(buyBtn);
        inner.appendChild(actions);
        card.appendChild(inner);
        cardsEl.appendChild(card);
      }});
      wrap.appendChild(cardsEl);
    }}

    bodyEl.appendChild(wrap);
    bodyEl.scrollTop = bodyEl.scrollHeight;
  }}

  async function addToCart(productId, variantId, checkoutNow) {{
    try {{
      var res = await fetch(baseOrigin + '/api/carts/add', {{
        method: 'POST',
        headers: {{ 'Content-Type': 'application/json' }},
        body: JSON.stringify({{
          shopper_id: shopperId,
          conversation_id: conversationId,
          cart_id: cartId,
          product_id: productId,
          variant_id: variantId,
          quantity: 1
        }})
      }});
      var data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Could not add item');
      cartId = data.cart.id;
      appendMessage('agent', 'Added to cart! Current total: $' + Number(data.cart.total).toFixed(2));
      if (checkoutNow) {{
        var cRes = await fetch(baseOrigin + '/api/carts/' + encodeURIComponent(cartId) + '/checkout', {{
          method: 'POST',
          headers: {{ 'Content-Type': 'application/json' }},
          body: JSON.stringify({{ provider: 'shopify_storefront' }})
        }});
        var cData = await cRes.json();
        if (!cRes.ok) throw new Error(cData.detail || 'Checkout failed');
        if (cData.requires_approval) {{
          appendMessage('agent', cData.message);
        }} else {{
          appendMessage('agent', 'Checkout link ready: ' + cData.checkout_url);
        }}
      }}
    }} catch (err) {{
      appendMessage('agent', 'Error: ' + err.message);
    }}
  }}

  appendMessage('agent', 'Hi! Ask me for waterproof jewelry, sensitive-skin skincare, apparel sizing, or order tracking.');

  launcher.addEventListener('click', function () {{
    isOpen = !isOpen;
    panel.classList.toggle('open', isOpen);
    if (isOpen) inputEl.focus();
  }});
  closeEl.addEventListener('click', function () {{
    isOpen = false;
    panel.classList.remove('open');
  }});

  formEl.addEventListener('submit', async function (e) {{
    e.preventDefault();
    var text = inputEl.value.trim();
    if (!text || sending) return;
    sending = true;
    inputEl.value = '';
    appendMessage('shopper', text);
    try {{
      var res = await fetch(baseOrigin + '/api/chat', {{
        method: 'POST',
        headers: {{ 'Content-Type': 'application/json' }},
        body: JSON.stringify({{
          message: text,
          conversation_id: conversationId,
          shopper_id: shopperId,
          channel: 'web'
        }})
      }});
      var data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Request failed');
      conversationId = data.conversation.id;
      shopperId = data.shopper.id;
      if (data.cart) cartId = data.cart.id;
      if (data.agent_message) {{
        appendMessage('agent', data.agent_message.body, data.agent_message.product_cards);
      }} else if (data.human_takeover) {{
        appendMessage('agent', 'A human specialist is currently handling this conversation.');
      }}
    }} catch (err) {{
      appendMessage('agent', 'Could not reach shopping agent: ' + err.message);
    }} finally {{
      sending = false;
    }}
  }});
}})();
"""
