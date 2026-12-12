import { useEffect, useState } from 'react';
import { AlertTriangle, Brain, Download, Edit3, Package, Plus, Trash2, X } from 'lucide-react';
import { api } from '../api';
import type { Shopper } from '../types';

interface ShoppersViewProps {
  onDataChanged: () => void;
}

export function ShoppersView({ onDataChanged }: ShoppersViewProps) {
  const [shoppers, setShoppers] = useState<Shopper[]>([]);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [editing, setEditing] = useState<Shopper | null>(null);
  const [creating, setCreating] = useState(false);

  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [phone, setPhone] = useState('');
  const [handle, setHandle] = useState('');
  const [sizesText, setSizesText] = useState('');
  const [concernsText, setConcernsText] = useState('');
  const [budgetMin, setBudgetMin] = useState('');
  const [budgetMax, setBudgetMax] = useState('');
  const [notes, setNotes] = useState('');
  const [saving, setSaving] = useState(false);

  const loadShoppers = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.listShoppers(search.trim() || undefined);
      setShoppers(res.shoppers);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load shopper profiles.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadShoppers();
  }, []);

  const openCreate = () => {
    setEditing(null);
    setCreating(true);
    setName('');
    setEmail('');
    setPhone('');
    setHandle('');
    setSizesText('apparel=M, ring=7');
    setConcernsText('waterproof, sensitive skin');
    setBudgetMin('50');
    setBudgetMax('150');
    setNotes('');
  };

  const openEdit = (s: Shopper) => {
    setCreating(false);
    setEditing(s);
    setName(s.name);
    setEmail(s.email || '');
    setPhone(s.phone || '');
    setHandle(s.handle || '');
    setSizesText(
      Object.entries(s.size_preferences || {})
        .map(([k, v]) => `${k}=${v}`)
        .join(', ')
    );
    setConcernsText((s.style_concerns || []).join(', '));
    setBudgetMin(s.budget_min != null ? String(s.budget_min) : '');
    setBudgetMax(s.budget_max != null ? String(s.budget_max) : '');
    setNotes(s.notes || '');
  };

  const closeModal = () => {
    setCreating(false);
    setEditing(null);
  };

  const parseSizes = (raw: string): Record<string, string> => {
    const out: Record<string, string> = {};
    raw.split(',').forEach((pair) => {
      const [k, v] = pair.split('=').map((x) => x.trim());
      if (k && v) out[k] = v;
    });
    return out;
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      const payload = {
        name: name.trim(),
        email: email.trim() || null,
        phone: phone.trim() || null,
        handle: handle.trim() || null,
        size_preferences: parseSizes(sizesText),
        style_concerns: concernsText
          .split(',')
          .map((c) => c.trim())
          .filter(Boolean),
        budget_min: budgetMin.trim() ? Number(budgetMin) : null,
        budget_max: budgetMax.trim() ? Number(budgetMax) : null,
        notes: notes.trim(),
      };
      if (editing) {
        await api.updateShopper(editing.id, payload);
      } else {
        await api.createShopper(payload);
      }
      closeModal();
      await loadShoppers();
      onDataChanged();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Save failed.');
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (id: string) => {
    try {
      await api.deleteShopper(id);
      await loadShoppers();
      onDataChanged();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Delete failed.');
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold tracking-tight">Shopper Profiles & Preference Memory</h1>
          <p className="text-sm text-[var(--text-muted)]">
            Per-shopper sizes, style/skin concerns, budget bounds, and past order history automatically extracted from chats and editable here.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <a href="/api/exports/shoppers.csv" className="btn-secondary text-xs flex items-center gap-1.5">
            <Download className="w-3.5 h-3.5" /> Export CSV
          </a>
          <button type="button" onClick={openCreate} className="btn-primary text-xs flex items-center gap-1.5">
            <Plus className="w-3.5 h-3.5" /> New Shopper Profile
          </button>
        </div>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 px-4 py-2.5 text-sm text-rose-300 flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      <form
        onSubmit={(e) => {
          e.preventDefault();
          loadShoppers();
        }}
        className="card p-3 flex gap-2"
      >
        <input
          type="text"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search shopper name, handle, skin concern, or notes..."
          className="input-field flex-1 text-xs"
        />
        <button type="submit" className="btn-secondary text-xs">
          Search
        </button>
      </form>

      {loading ? (
        <div className="card p-8 text-center text-sm text-[var(--text-muted)]">Loading shopper profiles...</div>
      ) : shoppers.length === 0 ? (
        <div className="card p-8 text-center text-sm text-[var(--text-muted)]">
          No shopper profiles found. Start a chat in the Storefront Simulator or create one manually.
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          {shoppers.map((s) => (
            <div key={s.id} className="card p-4 space-y-3">
              <div className="flex items-start justify-between gap-2">
                <div className="flex items-center gap-2.5">
                  <div className="w-9 h-9 rounded-full bg-emerald-500/15 border border-emerald-500/30 flex items-center justify-center text-emerald-400">
                    <Brain className="w-4 h-4" />
                  </div>
                  <div>
                    <h3 className="text-sm font-semibold">{s.name}</h3>
                    <div className="text-xs text-[var(--text-muted)]">
                      {[s.email, s.handle, s.phone].filter(Boolean).join(' · ') || 'Anonymous Web Visitor'}
                    </div>
                  </div>
                </div>
                <div className="flex items-center gap-1.5">
                  <button type="button" onClick={() => openEdit(s)} className="btn-secondary text-xs py-1 px-2 flex items-center gap-1">
                    <Edit3 className="w-3 h-3" /> Edit
                  </button>
                  <button
                    type="button"
                    aria-label={`Delete ${s.name}`}
                    onClick={() => handleDelete(s.id)}
                    className="btn-danger p-1.5"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-2 text-xs">
                <div className="rounded-lg bg-[var(--bg-elevated)] p-2.5">
                  <div className="text-[11px] text-[var(--text-muted)] mb-1">Size Memory</div>
                  {Object.keys(s.size_preferences || {}).length > 0 ? (
                    <div className="flex flex-wrap gap-1">
                      {Object.entries(s.size_preferences).map(([k, v]) => (
                        <span key={k} className="font-mono px-1.5 py-0.5 rounded bg-[var(--bg-surface)] border border-[var(--border-subtle)]">
                          {k}: {v}
                        </span>
                      ))}
                    </div>
                  ) : (
                    <span className="text-[var(--text-muted)]">None recorded</span>
                  )}
                </div>
                <div className="rounded-lg bg-[var(--bg-elevated)] p-2.5">
                  <div className="text-[11px] text-[var(--text-muted)] mb-1">Budget Range</div>
                  <div className="font-mono font-medium">
                    {s.budget_min != null || s.budget_max != null
                      ? `$${s.budget_min ?? 0} – $${s.budget_max ?? '∞'}`
                      : 'Flexible'}
                  </div>
                </div>
              </div>

              <div>
                <div className="text-[11px] text-[var(--text-muted)] mb-1">Style & Skin Concerns</div>
                <div className="flex flex-wrap gap-1.5">
                  {(s.style_concerns || []).length > 0 ? (
                    s.style_concerns.map((c) => (
                      <span
                        key={c}
                        className="text-xs px-2 py-0.5 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/20"
                      >
                        {c}
                      </span>
                    ))
                  ) : (
                    <span className="text-xs text-[var(--text-muted)]">No preferences stored yet</span>
                  )}
                </div>
              </div>

              {s.notes && <p className="text-xs text-[var(--text-muted)]">{s.notes}</p>}

              {s.past_orders && s.past_orders.length > 0 && (
                <div className="pt-2 border-t border-[var(--border-subtle)] space-y-1.5">
                  <div className="text-[11px] font-medium text-[var(--text-muted)] flex items-center gap-1">
                    <Package className="w-3.5 h-3.5" /> Past Orders ({s.past_orders.length})
                  </div>
                  {s.past_orders.map((o) => (
                    <div
                      key={o.order_number}
                      className="flex items-center justify-between text-xs rounded bg-[var(--bg-elevated)] px-2.5 py-1.5"
                    >
                      <span className="font-mono font-medium">{o.order_number}</span>
                      <span className="text-[var(--text-muted)]">{o.status} · {o.carrier}</span>
                      <span className="font-mono text-emerald-400">${Number(o.total).toFixed(2)}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {(creating || editing) && (
        <div className="fixed inset-0 z-50 bg-black/70 flex items-center justify-center p-4">
          <form onSubmit={handleSave} className="card w-full max-w-md p-5 space-y-3 max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-semibold">{editing ? `Edit ${editing.name}` : 'Create Shopper Profile'}</h3>
              <button type="button" onClick={closeModal} className="text-[var(--text-muted)]">
                <X className="w-4 h-4" />
              </button>
            </div>
            <div>
              <label className="block text-xs text-[var(--text-muted)] mb-1">Full Name</label>
              <input value={name} onChange={(e) => setName(e.target.value)} required className="input-field w-full" />
            </div>
            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="block text-xs text-[var(--text-muted)] mb-1">Email</label>
                <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} className="input-field w-full" />
              </div>
              <div>
                <label className="block text-xs text-[var(--text-muted)] mb-1">Phone</label>
                <input value={phone} onChange={(e) => setPhone(e.target.value)} className="input-field w-full" />
              </div>
            </div>
            <div>
              <label className="block text-xs text-[var(--text-muted)] mb-1">Social Handle</label>
              <input value={handle} onChange={(e) => setHandle(e.target.value)} placeholder="@handle" className="input-field w-full" />
            </div>
            <div>
              <label className="block text-xs text-[var(--text-muted)] mb-1">Size Preferences (key=value, comma separated)</label>
              <input
                value={sizesText}
                onChange={(e) => setSizesText(e.target.value)}
                placeholder="apparel=M, ring=7"
                className="input-field w-full"
              />
            </div>
            <div>
              <label className="block text-xs text-[var(--text-muted)] mb-1">Style & Skin Concerns (comma separated)</label>
              <input
                value={concernsText}
                onChange={(e) => setConcernsText(e.target.value)}
                placeholder="waterproof, sensitive skin, minimalist"
                className="input-field w-full"
              />
            </div>
            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="block text-xs text-[var(--text-muted)] mb-1">Budget Min ($)</label>
                <input type="number" min="0" value={budgetMin} onChange={(e) => setBudgetMin(e.target.value)} className="input-field w-full" />
              </div>
              <div>
                <label className="block text-xs text-[var(--text-muted)] mb-1">Budget Max ($)</label>
                <input type="number" min="0" value={budgetMax} onChange={(e) => setBudgetMax(e.target.value)} className="input-field w-full" />
              </div>
            </div>
            <div>
              <label className="block text-xs text-[var(--text-muted)] mb-1">Concierge Notes</label>
              <textarea rows={2} value={notes} onChange={(e) => setNotes(e.target.value)} className="input-field w-full" />
            </div>
            <div className="flex justify-end gap-2 pt-1">
              <button type="button" onClick={closeModal} className="btn-secondary text-xs">
                Cancel
              </button>
              <button type="submit" disabled={saving} className="btn-primary text-xs">
                {saving ? 'Saving...' : 'Save Profile'}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
