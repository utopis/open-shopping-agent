export interface ProductVariant {
  id: string;
  sku: string;
  title: string;
  option_name: string;
  option_value: string;
  price: number;
  inventory_qty: number;
  in_stock: boolean;
}

export interface Product {
  id: string;
  handle: string;
  title: string;
  category: 'jewelry' | 'skincare' | 'apparel' | 'accessories' | 'general';
  description: string;
  price: number;
  compare_at_price: number | null;
  currency: string;
  image_svg_uri: string;
  tags: string[];
  attributes: Record<string, string>;
  variants: ProductVariant[];
  in_stock: boolean;
  total_inventory: number;
  source: string;
  is_demo: boolean;
  created_at: string;
  updated_at: string;
}

export interface PastOrder {
  order_number: string;
  date: string;
  status: string;
  carrier: string;
  tracking_number: string;
  eta: string;
  total: number;
  items: { title: string; qty: number; price: number }[];
}

export interface Shopper {
  id: string;
  name: string;
  email: string | null;
  phone: string | null;
  handle: string | null;
  channel_ids: Record<string, string>;
  size_preferences: Record<string, string>;
  style_concerns: string[];
  budget_min: number | null;
  budget_max: number | null;
  past_orders: PastOrder[];
  notes: string;
  is_demo: boolean;
  created_at: string;
  updated_at: string;
}

export interface CartItem {
  product_id: string;
  variant_id: string;
  sku: string;
  title: string;
  variant_title: string;
  unit_price: number;
  quantity: number;
  image_svg_uri: string;
}

export interface Cart {
  id: string;
  conversation_id: string | null;
  shopper_id: string;
  items: CartItem[];
  discount_code: string | null;
  discount_pct: number;
  subtotal: number;
  discount_amount: number;
  total: number;
  currency: string;
  status: 'open' | 'pending_approval' | 'checkout_created' | 'converted';
  checkout_provider: 'shopify_storefront' | 'shopify_draft_order' | 'stripe_payment_link';
  checkout_url: string | null;
  checkout_payload: Record<string, unknown> | null;
  is_demo: boolean;
  created_at: string;
  updated_at: string;
}

export interface Message {
  id: string;
  conversation_id: string;
  sender_type: 'shopper' | 'agent' | 'human' | 'system';
  sender_name: string;
  body: string;
  product_cards: Product[];
  tool_calls: { tool: string; args: Record<string, unknown> }[];
  checkout_payload: Record<string, unknown> | null;
  approval_id: string | null;
  outbound_preview: Record<string, unknown> | null;
  created_at: string;
}

export interface Conversation {
  id: string;
  shopper_id: string;
  shopper_name: string;
  channel: 'web' | 'instagram_dm' | 'whatsapp';
  external_thread_id: string | null;
  status: 'active' | 'human_takeover' | 'resolved';
  human_takeover: boolean;
  intent: string;
  cart_id: string | null;
  attributed_revenue: number;
  is_demo: boolean;
  message_count: number;
  last_message: string;
  messages?: Message[];
  created_at: string;
  updated_at: string;
}

export interface Approval {
  id: string;
  conversation_id: string | null;
  cart_id: string | null;
  shopper_id: string;
  shopper_name: string;
  request_type: string;
  status: 'pending' | 'approved' | 'rejected';
  amount: number;
  discount_pct: number;
  promo_code: string | null;
  reason: string;
  triggered_rule: string;
  proposed_payload: Record<string, unknown>;
  checkout_provider: string;
  decided_by: string | null;
  decision_note: string | null;
  decided_at: string | null;
  created_at: string;
}

export interface ApprovalRule {
  id: string;
  name: string;
  rule_type: string;
  threshold_value: number;
  enabled: boolean;
  description: string;
  updated_at: string;
}

export interface ApprovalAuditLog {
  id: string;
  approval_id: string;
  action: string;
  actor: string;
  note: string;
  payload: Record<string, unknown>;
  created_at: string;
}

export interface IntegrationStatus {
  id: string;
  name: string;
  mode: 'live' | 'demo';
  configured: boolean;
  detail: string;
}

export interface HealthResponse {
  status: string;
  app: string;
  version: string;
  port: number;
  brand_name: string;
  store_url: string;
  currency: string;
  ai_provider: string;
  is_demo_data: boolean;
  has_live_keys: boolean;
  counts: {
    products: number;
    shoppers: number;
    conversations: number;
    pending_approvals: number;
  };
  integrations: IntegrationStatus[];
}

export interface SettingItem {
  key: string;
  group: string;
  label: string;
  secret: boolean;
  placeholder: string;
  help: string;
  configured: boolean;
  masked_value: string;
}

export interface AnalyticsOverview {
  is_demo_data: boolean;
  kpis: {
    conversations: number;
    card_impressions: number;
    card_clicks: number;
    card_ctr_pct: number;
    add_to_cart_count: number;
    add_to_cart_rate_pct: number;
    checkouts_created: number;
    checkout_conversion_pct: number;
    attributed_revenue: number;
    handoff_count: number;
    handoff_rate_pct: number;
    pending_approvals: number;
  };
  funnel: { stage: string; value: number }[];
  daily_series: {
    date: string;
    conversations: number;
    impressions: number;
    clicks: number;
    add_to_cart: number;
    checkouts: number;
    revenue: number;
  }[];
  channel_breakdown: {
    channel: string;
    conversations: number;
    checkouts: number;
    revenue: number;
  }[];
  top_products: {
    product_id: string;
    title: string;
    category: string;
    price: number;
    impressions: number;
    clicks: number;
    add_to_cart: number;
    ctr: number;
  }[];
}

export interface AgentConfig {
  id: string;
  brand_voice: string;
  greeting_message: string;
  max_recommendations: number;
  enforce_catalog_grounding: boolean;
  auto_extract_memory: boolean;
  default_checkout_provider: 'shopify_storefront' | 'shopify_draft_order' | 'stripe_payment_link';
  updated_at: string;
}
