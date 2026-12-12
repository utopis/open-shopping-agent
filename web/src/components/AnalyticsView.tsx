import { useEffect, useState } from 'react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { AlertTriangle, Download } from 'lucide-react';
import { api } from '../api';
import type { AnalyticsOverview } from '../types';

export function AnalyticsView() {
  const [data, setData] = useState<AnalyticsOverview | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setLoading(true);
    api
      .analyticsOverview()
      .then(setData)
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return <div className="card p-8 text-center text-sm text-[var(--text-muted)]">Loading conversion analytics...</div>;
  }

  if (error || !data) {
    return (
      <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-sm text-rose-300 flex items-center gap-2">
        <AlertTriangle className="w-4 h-4 shrink-0" />
        <span>{error || 'Could not load analytics.'}</span>
      </div>
    );
  }

  const k = data.kpis;
  const kpiCards = [
    { label: 'Conversations', value: k.conversations.toLocaleString(), sub: `${k.handoff_rate_pct}% handoff rate` },
    { label: 'Card Impressions / CTR', value: `${k.card_ctr_pct}%`, sub: `${k.card_clicks} clicks / ${k.card_impressions} impr.` },
    { label: 'Add-to-Cart Rate', value: `${k.add_to_cart_rate_pct}%`, sub: `${k.add_to_cart_count} items added from cards` },
    { label: 'Checkout Links Created', value: k.checkouts_created.toLocaleString(), sub: `${k.checkout_conversion_pct}% of chats` },
    {
      label: data.is_demo_data ? 'Attributed Revenue (Demo)' : 'Attributed Revenue',
      value: `$${k.attributed_revenue.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`,
      sub: `${k.pending_approvals} pending approvals`,
    },
  ];

  return (
    <div className="space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold tracking-tight">Analytics & Conversion Attribution</h1>
          <p className="text-sm text-[var(--text-muted)]">
            Track product card impressions, CTR, add-to-cart rate, checkout link volume, handoff rate, and attributed revenue across channels.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <a href="/api/exports/conversations.csv" className="btn-secondary text-xs flex items-center gap-1.5">
            <Download className="w-3.5 h-3.5" /> Conversations CSV
          </a>
          <a href="/api/exports/shoppers.csv" className="btn-secondary text-xs flex items-center gap-1.5">
            <Download className="w-3.5 h-3.5" /> Shoppers CSV
          </a>
          <a href="/api/exports/analytics.csv" className="btn-primary text-xs flex items-center gap-1.5">
            <Download className="w-3.5 h-3.5" /> Analytics CSV
          </a>
        </div>
      </div>

      {/* KPI Row */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
        {kpiCards.map((card) => (
          <div key={card.label} className="card p-4">
            <div className="text-xs text-[var(--text-muted)]">{card.label}</div>
            <div className="text-2xl font-semibold tracking-tight mt-1 text-emerald-400">{card.value}</div>
            <div className="text-[11px] text-[var(--text-muted)] mt-1">{card.sub}</div>
          </div>
        ))}
      </div>

      {/* Charts Grid */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-4">
        <div className="xl:col-span-7 card p-4">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-sm font-semibold">
              Daily Attributed Revenue & Checkouts {data.is_demo_data ? '(Demo Data)' : ''}
            </h2>
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={data.daily_series}>
                <CartesianGrid stroke="var(--chart-grid)" strokeDasharray="3 3" />
                <XAxis dataKey="date" tick={{ fill: 'var(--chart-axis)', fontSize: 11 }} />
                <YAxis tick={{ fill: 'var(--chart-axis)', fontSize: 11 }} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: 'var(--tooltip-bg)',
                    borderColor: 'var(--tooltip-border)',
                    borderRadius: 8,
                    fontSize: 12,
                  }}
                />
                <Area type="monotone" dataKey="revenue" name="Revenue ($)" stroke="#10b981" fill="#10b981" fillOpacity={0.18} strokeWidth={2} />
                <Area type="monotone" dataKey="conversations" name="Conversations" stroke="#6ee7b7" fill="#6ee7b7" fillOpacity={0.08} strokeWidth={1.5} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="xl:col-span-5 card p-4">
          <h2 className="text-sm font-semibold mb-3">Shopping Agent Conversion Funnel</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.funnel} layout="vertical" margin={{ left: 20 }}>
                <CartesianGrid stroke="var(--chart-grid)" strokeDasharray="3 3" />
                <XAxis type="number" tick={{ fill: 'var(--chart-axis)', fontSize: 11 }} />
                <YAxis type="category" dataKey="stage" width={110} tick={{ fill: 'var(--chart-axis)', fontSize: 11 }} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: 'var(--tooltip-bg)',
                    borderColor: 'var(--tooltip-border)',
                    borderRadius: 8,
                    fontSize: 12,
                  }}
                />
                <Bar dataKey="value" name="Count" fill="#10b981" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Channel & Top Products */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-4">
        <div className="xl:col-span-5 card p-4 space-y-3">
          <h2 className="text-sm font-semibold">Revenue & Chats by Channel</h2>
          <div className="space-y-2">
            {data.channel_breakdown.map((ch) => (
              <div
                key={ch.channel}
                className="flex items-center justify-between rounded-lg bg-[var(--bg-elevated)] px-3 py-2.5 text-xs"
              >
                <div>
                  <div className="font-medium capitalize">{ch.channel.replace('_', ' ')}</div>
                  <div className="text-[var(--text-muted)]">
                    {ch.conversations} chats · {ch.checkouts} checkouts
                  </div>
                </div>
                <div className="font-mono font-semibold text-emerald-400">${ch.revenue.toFixed(2)}</div>
              </div>
            ))}
          </div>
        </div>

        <div className="xl:col-span-7 card p-4 space-y-3">
          <h2 className="text-sm font-semibold">Top Performing Product Cards</h2>
          {data.top_products.length === 0 ? (
            <p className="text-xs text-[var(--text-muted)]">No product card metrics recorded yet.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-xs text-left">
                <thead>
                  <tr className="border-b border-[var(--border-subtle)] text-[var(--text-muted)]">
                    <th className="py-2 pr-3 font-medium">Product</th>
                    <th className="py-2 pr-3 font-medium">Price</th>
                    <th className="py-2 pr-3 font-medium">Impr.</th>
                    <th className="py-2 pr-3 font-medium">Clicks</th>
                    <th className="py-2 pr-3 font-medium">CTR</th>
                    <th className="py-2 font-medium">ATC</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--border-subtle)]">
                  {data.top_products.map((p) => (
                    <tr key={p.product_id}>
                      <td className="py-2 pr-3 font-medium">{p.title}</td>
                      <td className="py-2 pr-3 font-mono">${p.price.toFixed(2)}</td>
                      <td className="py-2 pr-3 font-mono">{p.impressions}</td>
                      <td className="py-2 pr-3 font-mono">{p.clicks}</td>
                      <td className="py-2 pr-3 font-mono text-emerald-400">{p.ctr}%</td>
                      <td className="py-2 font-mono">{p.add_to_cart}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
