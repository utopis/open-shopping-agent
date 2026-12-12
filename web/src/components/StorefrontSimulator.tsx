import { useEffect, useRef, useState } from 'react';
import {
  AlertTriangle,
  Bot,
  Brain,
  Check,
  Code2,
  Copy,
  ExternalLink,
  Minus,
  Plus,
  RotateCcw,
  Send,
  ShieldAlert,
  ShoppingCart,
  Sparkles,
  User,
} from 'lucide-react';
import { api } from '../api';
import type { Cart, Conversation, Message, Shopper } from '../types';
import { ProductCard } from './ProductCard';

interface StorefrontSimulatorProps {
  brandName: string;
  onDataChanged: () => void;
  onJumpToApprovals: () => void;
}

const QUICK_PROMPTS = [
  'Waterproof gold jewelry under $80',
  'I wear size M, looking for a heavyweight hoodie',
  'Sensitive skin fragrance-free skincare',
  'Where is my order #SG-1042?',
  'Can I get 25% off with VIP25?',
  'I want to talk to a human specialist',
];

export function StorefrontSimulator({
  brandName,
  onDataChanged,
  onJumpToApprovals,
}: StorefrontSimulatorProps) {
  const [shoppers, setShoppers] = useState<Shopper[]>([]);
  const [selectedShopperId, setSelectedShopperId] = useState<string>('');
  const [activeShopper, setActiveShopper] = useState<Shopper | null>(null);
  const [conversation, setConversation] = useState<Conversation | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [cart, setCart] = useState<Cart | null>(null);
  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [engineLabel, setEngineLabel] = useState<string>('deterministic_demo');

  const [provider, setProvider] = useState<
    'shopify_storefront' | 'shopify_draft_order' | 'stripe_payment_link'
  >('shopify_storefront');
  const [promoCode, setPromoCode] = useState('');
  const [discountPct, setDiscountPct] = useState('');
  const [checkoutBanner, setCheckoutBanner] = useState<{
    status: string;
    requires_approval: boolean;
    message: string;
    checkout_url: string | null;
    payload: Record<string, unknown>;
  } | null>(null);
  const [checkingOut, setCheckingOut] = useState(false);
  const [copiedEmbed, setCopiedEmbed] = useState(false);

  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    api
      .listShoppers()
      .then((res) => {
        setShoppers(res.shoppers);
        if (res.shoppers.length > 0) {
          setSelectedShopperId(res.shoppers[0].id);
          setActiveShopper(res.shoppers[0]);
        }
      })
      .catch((err) => setError(err.message));
  }, []);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages.length]);

  const handleSelectPersona = (sid: string) => {
    setSelectedShopperId(sid);
    const found = shoppers.find((s) => s.id === sid) || null;
    setActiveShopper(found);
    setConversation(null);
    setMessages([]);
    setCart(null);
    setCheckoutBanner(null);
    setError(null);
  };

  const resetSession = () => {
    setConversation(null);
    setMessages([]);
    setCart(null);
    setCheckoutBanner(null);
    setPromoCode('');
    setDiscountPct('');
    setError(null);
  };

  const sendMessage = async (textToSend?: string) => {
    const text = (textToSend ?? input).trim();
    if (!text || sending) return;
    setSending(true);
    setError(null);
    if (!textToSend) setInput('');

    try {
      const res = await api.sendChat({
        message: text,
        conversation_id: conversation?.id || null,
        shopper_id: selectedShopperId || null,
        shopper_name: activeShopper?.name || 'Guest Shopper',
        channel: 'web',
      });
      setConversation(res.conversation);
      setActiveShopper(res.shopper);
      setSelectedShopperId(res.shopper.id);
      setMessages(res.conversation.messages || []);
      setEngineLabel(res.engine);
      if (res.cart) setCart(res.cart);
      onDataChanged();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to reach shopping agent.');
    } finally {
      setSending(false);
    }
  };

  const handleAddToCart = async (productId: string, variantId: string) => {
    setError(null);
    const res = await api.addToCart({
      shopper_id: activeShopper?.id || selectedShopperId || null,
      conversation_id: conversation?.id || null,
      cart_id: cart?.id || null,
      product_id: productId,
      variant_id: variantId,
      quantity: 1,
      channel: 'web',
    });
    setCart(res.cart);
    onDataChanged();
  };

  const handleCheckoutNow = async (productId: string, variantId: string) => {
    setError(null);
    const added = await api.addToCart({
      shopper_id: activeShopper?.id || selectedShopperId || null,
      conversation_id: conversation?.id || null,
      cart_id: cart?.id || null,
      product_id: productId,
      variant_id: variantId,
      quantity: 1,
      channel: 'web',
    });
    setCart(added.cart);
    await runCheckout(added.cart.id);
  };

  const handleCartQty = async (variantId: string, nextQty: number) => {
    if (!cart) return;
    try {
      const res = await api.updateCartItem(cart.id, variantId, nextQty);
      setCart(res.cart);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not update cart.');
    }
  };

  const runCheckout = async (targetCartId?: string) => {
    const cid = targetCartId || cart?.id;
    if (!cid) return;
    setCheckingOut(true);
    setError(null);
    try {
      const pctNum = discountPct.trim() ? Number(discountPct) : null;
      const res = await api.createCheckout(cid, {
        provider,
        discount_code: promoCode.trim() || null,
        discount_pct: pctNum !== null && !Number.isNaN(pctNum) ? pctNum : null,
        channel: 'web',
      });
      setCart(res.cart);
      setCheckoutBanner({
        status: res.status,
        requires_approval: res.requires_approval,
        message: res.message,
        checkout_url: res.checkout_url,
        payload: res.checkout_payload,
      });
      onDataChanged();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Checkout failed.');
    } finally {
      setCheckingOut(false);
    }
  };

  const embedSnippet = `<script src="${window.location.origin}/widget.js" defer></script>`;

  const copyEmbed = () => {
    navigator.clipboard?.writeText(embedSnippet).catch(() => {});
    setCopiedEmbed(true);
    setTimeout(() => setCopiedEmbed(false), 1600);
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold tracking-tight">Storefront Shopping Agent Simulator</h1>
          <p className="text-sm text-[var(--text-muted)]">
            Test catalog-grounded product cards, shopper preference memory, checkout link generation, and purchase approval gates live.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <select
            aria-label="Shopper persona"
            value={selectedShopperId}
            onChange={(e) => handleSelectPersona(e.target.value)}
            className="input-field text-xs py-1.5"
          >
            <option value="">New Guest Visitor</option>
            {shoppers.map((s) => (
              <option key={s.id} value={s.id}>
                Persona: {s.name}
              </option>
            ))}
          </select>
          <button type="button" onClick={resetSession} className="btn-secondary text-xs flex items-center gap-1.5 py-1.5">
            <RotateCcw className="w-3.5 h-3.5" /> New Chat
          </button>
        </div>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 px-4 py-2.5 text-sm text-rose-300 flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-4 items-start">
        {/* Left: Live Storefront Chat */}
        <div className="xl:col-span-7 card flex flex-col h-[680px]">
          <div className="px-4 py-3 border-b border-[var(--border-subtle)] flex items-center justify-between gap-2">
            <div className="flex items-center gap-2.5">
              <div className="w-8 h-8 rounded-lg bg-emerald-500/15 border border-emerald-500/30 flex items-center justify-center text-emerald-400">
                <Bot className="w-4 h-4" />
              </div>
              <div>
                <div className="text-sm font-semibold">{brandName} AI Concierge</div>
                <div className="text-[11px] text-[var(--text-muted)] flex items-center gap-2">
                  <span>Strictly Grounded Catalog</span>
                  <span>·</span>
                  <span className="font-mono">{engineLabel}</span>
                </div>
              </div>
            </div>
            {conversation?.human_takeover && (
              <span className="text-xs font-medium px-2.5 py-1 rounded-full bg-amber-500/15 text-amber-300 border border-amber-500/30">
                Human Takeover Active
              </span>
            )}
          </div>

          <div className="flex-1 overflow-y-auto p-4 space-y-4">
            {messages.length === 0 ? (
              <div className="space-y-4 py-4">
                <div className="rounded-xl bg-[var(--bg-elevated)] border border-[var(--border-subtle)] p-4 max-w-lg">
                  <div className="flex items-center gap-2 text-xs font-medium text-emerald-400 mb-1.5">
                    <Sparkles className="w-3.5 h-3.5" /> Instant Demo Ready
                  </div>
                  <p className="text-sm leading-relaxed">
                    Hi{activeShopper ? ` ${activeShopper.name.split(' ')[0]}` : ''}! I search our synced{' '}
                    {brandName} catalog in real time, remember your sizing & style preferences, check orders, and generate checkout links. Try a prompt below:
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  {QUICK_PROMPTS.map((prompt) => (
                    <button
                      key={prompt}
                      type="button"
                      onClick={() => sendMessage(prompt)}
                      className="text-xs px-3 py-1.5 rounded-full border border-[var(--border-subtle)] bg-[var(--bg-elevated)] hover:border-emerald-500/60 transition-colors text-left"
                    >
                      {prompt}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              messages.map((m) => {
                const isShopper = m.sender_type === 'shopper';
                return (
                  <div key={m.id} className={`flex flex-col ${isShopper ? 'items-end' : 'items-start'}`}>
                    <div className="flex items-center gap-1.5 text-[11px] text-[var(--text-muted)] mb-1">
                      {isShopper ? <User className="w-3 h-3" /> : <Bot className="w-3 h-3 text-emerald-400" />}
                      <span>{m.sender_name}</span>
                    </div>
                    <div
                      className={`rounded-xl px-3.5 py-2.5 text-sm leading-relaxed max-w-[92%] ${
                        isShopper
                          ? 'bg-emerald-600 text-white'
                          : 'bg-[var(--bg-elevated)] border border-[var(--border-subtle)]'
                      }`}
                    >
                      <p className="whitespace-pre-wrap">{m.body}</p>
                      {m.tool_calls && m.tool_calls.length > 0 && (
                        <div className="mt-2 pt-2 border-t border-[var(--border-subtle)] flex flex-wrap gap-1.5">
                          {m.tool_calls.map((tc, i) => (
                            <span
                              key={`${m.id}_tc_${i}`}
                              className="text-[10px] font-mono px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-400 border border-emerald-500/20"
                            >
                              tool:{tc.tool}
                            </span>
                          ))}
                        </div>
                      )}
                    </div>

                    {m.product_cards && m.product_cards.length > 0 && (
                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 mt-2.5 w-full">
                        {m.product_cards.map((prod) => (
                          <ProductCard
                            key={`${m.id}_${prod.id}`}
                            product={prod}
                            compact
                            onAddToCart={handleAddToCart}
                            onCheckoutNow={handleCheckoutNow}
                            onCardClick={(pid) => {
                              api
                                .logCardEvent({
                                  event_type: 'card_click',
                                  product_id: pid,
                                  conversation_id: conversation?.id,
                                  shopper_id: activeShopper?.id,
                                  channel: 'web',
                                })
                                .catch(() => {});
                            }}
                          />
                        ))}
                      </div>
                    )}
                  </div>
                );
              })
            )}
            <div ref={endRef} />
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              sendMessage();
            }}
            className="p-3 border-t border-[var(--border-subtle)] flex gap-2"
          >
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask for waterproof gold hoops under $80, sizing help, order #SG-1042..."
              className="input-field flex-1"
              disabled={sending}
            />
            <button type="submit" disabled={sending || !input.trim()} className="btn-primary flex items-center gap-1.5">
              <Send className="w-4 h-4" />
              <span className="hidden sm:inline">{sending ? 'Thinking...' : 'Send'}</span>
            </button>
          </form>
        </div>

        {/* Right: Active Cart, Checkout Engine, Shopper Memory & Widget Embed */}
        <div className="xl:col-span-5 space-y-4">
          {/* Active Cart & Checkout Engine */}
          <div className="card p-4 space-y-3">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <ShoppingCart className="w-4 h-4 text-emerald-400" />
                <h2 className="text-sm font-semibold">Cart & Checkout-Link Engine</h2>
              </div>
              {cart && (
                <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-[var(--bg-elevated)] text-[var(--text-muted)]">
                  {cart.status}
                </span>
              )}
            </div>

            {!cart || cart.items.length === 0 ? (
              <div className="rounded-lg border border-dashed border-[var(--border-subtle)] p-4 text-center text-xs text-[var(--text-muted)]">
                Cart is empty. Click <strong>Add to Cart</strong> on any verified product card in chat to build a checkout link.
              </div>
            ) : (
              <>
                <div className="space-y-2 max-h-44 overflow-y-auto pr-1">
                  {cart.items.map((item) => (
                    <div
                      key={item.variant_id}
                      className="flex items-center justify-between gap-2 rounded-lg bg-[var(--bg-elevated)] px-3 py-2 text-xs"
                    >
                      <div className="min-w-0">
                        <div className="font-medium truncate">{item.title}</div>
                        <div className="text-[var(--text-muted)]">
                          {item.variant_title} · ${item.unit_price.toFixed(2)}
                        </div>
                      </div>
                      <div className="flex items-center gap-1.5 shrink-0">
                        <button
                          type="button"
                          aria-label="Decrease quantity"
                          onClick={() => handleCartQty(item.variant_id, item.quantity - 1)}
                          className="p-1 rounded bg-[var(--bg-surface)] border border-[var(--border-subtle)]"
                        >
                          <Minus className="w-3 h-3" />
                        </button>
                        <span className="w-5 text-center font-mono">{item.quantity}</span>
                        <button
                          type="button"
                          aria-label="Increase quantity"
                          onClick={() => handleCartQty(item.variant_id, item.quantity + 1)}
                          className="p-1 rounded bg-[var(--bg-surface)] border border-[var(--border-subtle)]"
                        >
                          <Plus className="w-3 h-3" />
                        </button>
                      </div>
                    </div>
                  ))}
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 pt-1">
                  <div>
                    <label className="block text-[11px] text-[var(--text-muted)] mb-1">Checkout Adapter</label>
                    <select
                      value={provider}
                      onChange={(e) =>
                        setProvider(
                          e.target.value as
                            | 'shopify_storefront'
                            | 'shopify_draft_order'
                            | 'stripe_payment_link'
                        )
                      }
                      className="input-field w-full text-xs py-1.5"
                    >
                      <option value="shopify_storefront">Shopify Storefront (cartCreate)</option>
                      <option value="shopify_draft_order">Shopify Admin (draftOrderCreate)</option>
                      <option value="stripe_payment_link">Stripe Payment Link</option>
                    </select>
                  </div>
                  <div className="grid grid-cols-2 gap-1.5">
                    <div>
                      <label className="block text-[11px] text-[var(--text-muted)] mb-1">Promo Code</label>
                      <input
                        type="text"
                        value={promoCode}
                        onChange={(e) => setPromoCode(e.target.value)}
                        placeholder="WELCOME10"
                        className="input-field w-full text-xs py-1.5"
                      />
                    </div>
                    <div>
                      <label className="block text-[11px] text-[var(--text-muted)] mb-1">Disc %</label>
                      <input
                        type="number"
                        min={0}
                        max={90}
                        value={discountPct}
                        onChange={(e) => setDiscountPct(e.target.value)}
                        placeholder="0"
                        className="input-field w-full text-xs py-1.5"
                      />
                    </div>
                  </div>
                </div>

                <div className="flex items-center justify-between text-sm pt-2 border-t border-[var(--border-subtle)]">
                  <span className="text-[var(--text-muted)]">
                    Total {cart.discount_amount > 0 ? `(saved $${cart.discount_amount.toFixed(2)})` : ''}
                  </span>
                  <span className="font-semibold text-emerald-400">${cart.total.toFixed(2)}</span>
                </div>

                <button
                  type="button"
                  disabled={checkingOut}
                  onClick={() => runCheckout()}
                  className="btn-primary w-full text-xs"
                >
                  {checkingOut ? 'Generating Checkout Payload...' : 'Generate Checkout Link'}
                </button>
              </>
            )}

            {checkoutBanner && (
              <div
                className={`rounded-lg p-3 text-xs space-y-2 border ${
                  checkoutBanner.requires_approval
                    ? 'bg-amber-500/10 border-amber-500/35 text-amber-200'
                    : 'bg-emerald-500/10 border-emerald-500/35 text-emerald-200'
                }`}
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="flex items-center gap-1.5 font-semibold">
                    {checkoutBanner.requires_approval ? (
                      <ShieldAlert className="w-4 h-4 shrink-0 text-amber-400" />
                    ) : (
                      <Check className="w-4 h-4 shrink-0 text-emerald-400" />
                    )}
                    <span>{checkoutBanner.message}</span>
                  </div>
                  {checkoutBanner.requires_approval && (
                    <button
                      type="button"
                      onClick={onJumpToApprovals}
                      className="underline font-medium shrink-0"
                    >
                      Open Queue
                    </button>
                  )}
                </div>

                {checkoutBanner.checkout_url && (
                  <div className="flex items-center gap-1.5 font-mono text-[11px] bg-black/30 rounded px-2 py-1.5 break-all">
                    <ExternalLink className="w-3.5 h-3.5 shrink-0" />
                    <span>{checkoutBanner.checkout_url}</span>
                  </div>
                )}

                <details className="text-[11px]">
                  <summary className="cursor-pointer font-medium opacity-90">
                    Inspect GraphQL / REST Dry-Run Payload
                  </summary>
                  <pre className="mt-2 p-2 rounded bg-black/40 overflow-x-auto max-h-44 font-mono text-[10px] text-zinc-200">
                    {JSON.stringify(checkoutBanner.payload, null, 2)}
                  </pre>
                </details>
              </div>
            )}
          </div>

          {/* Live Shopper Preference Memory */}
          <div className="card p-4 space-y-2.5">
            <div className="flex items-center gap-2">
              <Brain className="w-4 h-4 text-emerald-400" />
              <h2 className="text-sm font-semibold">Active Shopper Memory</h2>
            </div>
            {activeShopper ? (
              <div className="space-y-2 text-xs">
                <div className="flex justify-between">
                  <span className="text-[var(--text-muted)]">Shopper</span>
                  <span className="font-medium">{activeShopper.name}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-[var(--text-muted)]">Budget Range</span>
                  <span className="font-mono">
                    {activeShopper.budget_min != null || activeShopper.budget_max != null
                      ? `$${activeShopper.budget_min ?? 0} – $${activeShopper.budget_max ?? '∞'}`
                      : 'Not set yet'}
                  </span>
                </div>
                <div>
                  <span className="text-[var(--text-muted)] block mb-1">Sizes</span>
                  <div className="flex flex-wrap gap-1.5">
                    {Object.keys(activeShopper.size_preferences || {}).length > 0 ? (
                      Object.entries(activeShopper.size_preferences).map(([k, v]) => (
                        <span
                          key={k}
                          className="px-2 py-0.5 rounded bg-[var(--bg-elevated)] border border-[var(--border-subtle)] font-mono"
                        >
                          {k}: {v}
                        </span>
                      ))
                    ) : (
                      <span className="text-[var(--text-muted)]">Mention a size in chat to auto-extract</span>
                    )}
                  </div>
                </div>
                <div>
                  <span className="text-[var(--text-muted)] block mb-1">Style & Skin Concerns</span>
                  <div className="flex flex-wrap gap-1.5">
                    {(activeShopper.style_concerns || []).length > 0 ? (
                      activeShopper.style_concerns.map((c) => (
                        <span
                          key={c}
                          className="px-2 py-0.5 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/20"
                        >
                          {c}
                        </span>
                      ))
                    ) : (
                      <span className="text-[var(--text-muted)]">None recorded yet</span>
                    )}
                  </div>
                </div>
              </div>
            ) : (
              <p className="text-xs text-[var(--text-muted)]">
                Send a message to create a guest memory profile automatically.
              </p>
            )}
          </div>

          {/* Storefront Widget Embed Snippet */}
          <div className="card p-4 space-y-2">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Code2 className="w-4 h-4 text-emerald-400" />
                <h2 className="text-sm font-semibold">Embeddable Storefront Widget</h2>
              </div>
              <button type="button" onClick={copyEmbed} className="btn-secondary text-xs py-1 px-2 flex items-center gap-1">
                {copiedEmbed ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
                {copiedEmbed ? 'Copied' : 'Copy'}
              </button>
            </div>
            <pre className="p-2.5 rounded-lg bg-[var(--bg-elevated)] border border-[var(--border-subtle)] font-mono text-[11px] overflow-x-auto">
              {embedSnippet}
            </pre>
            <p className="text-[11px] text-[var(--text-muted)]">
              Drop before <code>&lt;/body&gt;</code> in Shopify <code>theme.liquid</code>. Served at <code>/widget.js</code>.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
