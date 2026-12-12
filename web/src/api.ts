import type {
  AgentConfig,
  AnalyticsOverview,
  Approval,
  ApprovalAuditLog,
  ApprovalRule,
  Cart,
  Conversation,
  HealthResponse,
  IntegrationStatus,
  Message,
  Product,
  SettingItem,
  Shopper,
} from './types';

async function request<T>(url: string, options?: RequestInit): Promise<T> {
  const res = await fetch(url, {
    headers: { 'Content-Type': 'application/json', ...(options?.headers || {}) },
    ...options,
  });
  const text = await res.text();
  let data: unknown = null;
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = { detail: text };
    }
  }
  if (!res.ok) {
    const detail =
      data && typeof data === 'object' && 'detail' in data
        ? typeof (data as { detail: unknown }).detail === 'string'
          ? (data as { detail: string }).detail
          : JSON.stringify((data as { detail: unknown }).detail)
        : `Request failed (${res.status})`;
    throw new Error(detail);
  }
  return data as T;
}

export const api = {
  health: () => request<HealthResponse>('/api/health'),

  // Chat & Simulator
  sendChat: (payload: {
    message: string;
    conversation_id?: string | null;
    shopper_id?: string | null;
    shopper_name?: string;
    channel?: 'web' | 'instagram_dm' | 'whatsapp';
  }) =>
    request<{
      conversation: Conversation;
      shopper: Shopper;
      shopper_message: Message;
      agent_message: Message | null;
      cart: Cart | null;
      human_takeover: boolean;
      memory_updated: boolean;
      checkout_result?: Record<string, unknown> | null;
      engine: string;
    }>('/api/chat', { method: 'POST', body: JSON.stringify(payload) }),

  logCardEvent: (payload: {
    event_type: 'card_impression' | 'card_click';
    product_id: string;
    conversation_id?: string | null;
    shopper_id?: string | null;
    channel?: 'web' | 'instagram_dm' | 'whatsapp';
  }) => request<{ event: Record<string, unknown> }>('/api/chat/events', { method: 'POST', body: JSON.stringify(payload) }),

  // Catalog
  listCatalog: (params?: { q?: string; category?: string; in_stock_only?: boolean }) => {
    const sp = new URLSearchParams();
    if (params?.q) sp.set('q', params.q);
    if (params?.category) sp.set('category', params.category);
    if (params?.in_stock_only) sp.set('in_stock_only', 'true');
    const qs = sp.toString();
    return request<{ products: Product[]; total: number; is_demo_data: boolean }>(
      `/api/catalog${qs ? `?${qs}` : ''}`
    );
  },

  createProduct: (payload: {
    title: string;
    category: string;
    description: string;
    price: number;
    compare_at_price?: number | null;
    tags: string[];
    variants?: { sku: string; title: string; option_name: string; option_value: string; price: number; inventory_qty: number }[];
  }) => request<{ product: Product }>('/api/catalog', { method: 'POST', body: JSON.stringify(payload) }),

  updateProduct: (productId: string, payload: Record<string, unknown>) =>
    request<{ product: Product }>(`/api/catalog/${encodeURIComponent(productId)}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),

  deleteProduct: (productId: string) =>
    request<{ status: string }>(`/api/catalog/${encodeURIComponent(productId)}`, { method: 'DELETE' }),

  syncCatalog: () =>
    request<{ mode: string; provider: string; synced_count: number; message: string }>('/api/catalog/sync', {
      method: 'POST',
    }),

  // Cart & Checkout
  addToCart: (payload: {
    shopper_id?: string | null;
    conversation_id?: string | null;
    cart_id?: string | null;
    product_id: string;
    variant_id?: string;
    quantity?: number;
    channel?: 'web' | 'instagram_dm' | 'whatsapp';
  }) => request<{ cart: Cart }>('/api/carts/add', { method: 'POST', body: JSON.stringify(payload) }),

  updateCartItem: (cartId: string, variantId: string, quantity: number) =>
    request<{ cart: Cart }>(`/api/carts/${encodeURIComponent(cartId)}/item`, {
      method: 'PATCH',
      body: JSON.stringify({ variant_id: variantId, quantity }),
    }),

  createCheckout: (
    cartId: string,
    payload: {
      provider: 'shopify_storefront' | 'shopify_draft_order' | 'stripe_payment_link';
      discount_code?: string | null;
      discount_pct?: number | null;
      channel?: 'web' | 'instagram_dm' | 'whatsapp';
    }
  ) =>
    request<{
      status: string;
      requires_approval: boolean;
      approval: Approval | null;
      cart: Cart;
      mode?: string;
      checkout_url: string | null;
      checkout_payload: Record<string, unknown>;
      message: string;
    }>(`/api/carts/${encodeURIComponent(cartId)}/checkout`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  // Shoppers
  listShoppers: (q?: string) =>
    request<{ shoppers: Shopper[]; total: number }>(
      `/api/shoppers${q ? `?q=${encodeURIComponent(q)}` : ''}`
    ),

  createShopper: (payload: Record<string, unknown>) =>
    request<{ shopper: Shopper }>('/api/shoppers', { method: 'POST', body: JSON.stringify(payload) }),

  updateShopper: (id: string, payload: Record<string, unknown>) =>
    request<{ shopper: Shopper }>(`/api/shoppers/${encodeURIComponent(id)}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),

  deleteShopper: (id: string) =>
    request<{ status: string }>(`/api/shoppers/${encodeURIComponent(id)}`, { method: 'DELETE' }),

  // Conversations & Omnichannel
  listConversations: (params?: { channel?: string; status?: string; q?: string }) => {
    const sp = new URLSearchParams();
    if (params?.channel) sp.set('channel', params.channel);
    if (params?.status) sp.set('status', params.status);
    if (params?.q) sp.set('q', params.q);
    const qs = sp.toString();
    return request<{
      conversations: Conversation[];
      total: number;
      facets: { channels: Record<string, number>; human_takeover_count: number };
    }>(`/api/conversations${qs ? `?${qs}` : ''}`);
  },

  getConversation: (id: string) =>
    request<{ conversation: Conversation; shopper: Shopper | null; cart: Cart | null }>(
      `/api/conversations/${encodeURIComponent(id)}`
    ),

  updateConversation: (id: string, payload: { human_takeover?: boolean; status?: string }) =>
    request<{ conversation: Conversation }>(`/api/conversations/${encodeURIComponent(id)}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),

  postConversationMessage: (id: string, payload: { sender_type?: string; sender_name?: string; body: string }) =>
    request<{ message: Message; conversation: Conversation; outbound_preview: Record<string, unknown> | null }>(
      `/api/conversations/${encodeURIComponent(id)}/messages`,
      { method: 'POST', body: JSON.stringify(payload) }
    ),

  deleteConversation: (id: string) =>
    request<{ status: string }>(`/api/conversations/${encodeURIComponent(id)}`, { method: 'DELETE' }),

  simulateInstagramWebhook: (payload: { sender_id: string; sender_name: string; sender_handle: string; message: string }) =>
    request<{ status: string; conversation: Conversation; outbound_preview: Record<string, unknown> | null }>(
      '/api/webhooks/instagram',
      { method: 'POST', body: JSON.stringify(payload) }
    ),

  simulateWhatsAppWebhook: (payload: { from_phone: string; profile_name: string; message: string }) =>
    request<{ status: string; conversation: Conversation; outbound_preview: Record<string, unknown> | null }>(
      '/api/webhooks/whatsapp',
      { method: 'POST', body: JSON.stringify(payload) }
    ),

  // Approvals
  listApprovals: (status?: string) =>
    request<{ approvals: Approval[]; total: number; pending_count: number }>(
      `/api/approvals${status ? `?status=${encodeURIComponent(status)}` : ''}`
    ),

  decideApproval: (id: string, payload: { decision: 'approved' | 'rejected'; actor: string; note: string }) =>
    request<{ approval: Approval; checkout_result: Record<string, unknown> | null }>(
      `/api/approvals/${encodeURIComponent(id)}/decide`,
      { method: 'POST', body: JSON.stringify(payload) }
    ),

  listApprovalRules: () => request<{ rules: ApprovalRule[] }>('/api/approvals/rules'),

  updateApprovalRule: (id: string, payload: { threshold_value?: number; enabled?: boolean }) =>
    request<{ rule: ApprovalRule }>(`/api/approvals/rules/${encodeURIComponent(id)}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),

  listApprovalAuditLogs: () => request<{ logs: ApprovalAuditLog[] }>('/api/approvals/audit-logs'),

  // Protocols
  getUcpManifest: () => request<Record<string, unknown>>('/api/protocols/ucp'),
  getAcpPreview: () => request<Record<string, unknown>>('/api/protocols/acp'),
  searchUcp: (q: string, category?: string) => {
    const sp = new URLSearchParams();
    if (q) sp.set('q', q);
    if (category) sp.set('category', category);
    return request<Record<string, unknown>>(`/api/protocols/ucp/search?${sp.toString()}`);
  },

  // Analytics
  analyticsOverview: () => request<AnalyticsOverview>('/api/analytics/overview'),

  // Agent Config & Settings
  getAgentConfig: () => request<{ config: AgentConfig }>('/api/agent/config'),
  updateAgentConfig: (payload: Partial<AgentConfig>) =>
    request<{ config: AgentConfig }>('/api/agent/config', { method: 'PATCH', body: JSON.stringify(payload) }),

  getSettings: () =>
    request<{ settings: SettingItem[]; integrations: IntegrationStatus[]; is_demo_data: boolean }>('/api/settings'),

  updateSettings: (values: Record<string, string>) =>
    request<{
      updated_keys: string[];
      count: number;
      settings: SettingItem[];
      integrations: IntegrationStatus[];
      is_demo_data: boolean;
    }>('/api/settings', { method: 'PUT', body: JSON.stringify({ values }) }),

  resetDemo: () => request<{ status: string; summary: Record<string, number> }>('/api/demo/reset', { method: 'POST' }),
};
