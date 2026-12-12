import { useEffect, useState } from 'react';
import { AlertTriangle, CheckCircle2, Plus, RefreshCw, ShieldCheck, Trash2, X } from 'lucide-react';
import { api } from '../api';
import type { Product } from '../types';

interface CatalogViewProps {
  onDataChanged: () => void;
}

export function CatalogView({ onDataChanged }: CatalogViewProps) {
  const [products, setProducts] = useState<Product[]>([]);
  const [category, setCategory] = useState('');
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);
  const [syncMsg, setSyncMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const [showAdd, setShowAdd] = useState(false);
  const [title, setTitle] = useState('');
  const [cat, setCat] = useState('jewelry');
  const [price, setPrice] = useState('68');
  const [sku, setSku] = useState('');
  const [stock, setStock] = useState('25');
  const [tags, setTags] = useState('waterproof, gold');
  const [description, setDescription] = useState('');
  const [saving, setSaving] = useState(false);

  const loadCatalog = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.listCatalog({
        q: search.trim() || undefined,
        category: category || undefined,
      });
      setProducts(res.products);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load catalog.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadCatalog();
  }, [category]);

  const handleSync = async () => {
    setSyncing(true);
    setSyncMsg(null);
    setError(null);
    try {
      const res = await api.syncCatalog();
      setSyncMsg(res.message);
      await loadCatalog();
      onDataChanged();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Catalog sync failed.');
    } finally {
      setSyncing(false);
    }
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      const priceNum = Number(price);
      const stockNum = Number(stock);
      await api.createProduct({
        title: title.trim(),
        category: cat,
        description: description.trim(),
        price: priceNum,
        tags: tags
          .split(',')
          .map((t) => t.trim())
          .filter(Boolean),
        variants: [
          {
            sku: sku.trim() || `SG-CUSTOM-${Date.now().toString().slice(-4)}`,
            title: 'Standard',
            option_name: 'Option',
            option_value: 'Standard',
            price: priceNum,
            inventory_qty: Number.isNaN(stockNum) ? 10 : stockNum,
          },
        ],
      });
      setShowAdd(false);
      setTitle('');
      setDescription('');
      setSku('');
      await loadCatalog();
      onDataChanged();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not add product.');
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (id: string) => {
    try {
      await api.deleteProduct(id);
      await loadCatalog();
      onDataChanged();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Delete failed.');
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold tracking-tight">Strictly-Grounded Product Catalog</h1>
          <p className="text-sm text-[var(--text-muted)]">
            Every recommendation, variant picker, price, and SKU shown in chat is verified against this synced catalog table.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button type="button" onClick={handleSync} disabled={syncing} className="btn-secondary text-xs flex items-center gap-1.5">
            <RefreshCw className={`w-3.5 h-3.5 ${syncing ? 'animate-spin' : ''}`} />
            {syncing ? 'Syncing...' : 'Sync Shopify Catalog'}
          </button>
          <button type="button" onClick={() => setShowAdd(true)} className="btn-primary text-xs flex items-center gap-1.5">
            <Plus className="w-3.5 h-3.5" /> Add Product
          </button>
        </div>
      </div>

      {syncMsg && (
        <div className="rounded-lg border border-emerald-500/35 bg-emerald-500/10 px-4 py-2.5 text-xs text-emerald-300 flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          <span>{syncMsg}</span>
        </div>
      )}

      {error && (
        <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 px-4 py-2.5 text-sm text-rose-300 flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      <div className="card p-3 flex flex-col sm:flex-row gap-2 sm:items-center justify-between">
        <div className="flex flex-wrap gap-1.5">
          {[
            ['', 'All'],
            ['jewelry', 'Jewelry'],
            ['skincare', 'Skincare'],
            ['apparel', 'Apparel'],
          ].map(([val, label]) => (
            <button
              key={val || 'all'}
              type="button"
              onClick={() => setCategory(val)}
              className={`text-xs px-3 py-1.5 rounded-md font-medium ${
                category === val
                  ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/40'
                  : 'bg-[var(--bg-elevated)] text-[var(--text-muted)]'
              }`}
            >
              {label}
            </button>
          ))}
        </div>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            loadCatalog();
          }}
          className="flex gap-2"
        >
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search SKU, title, tag..."
            className="input-field text-xs py-1.5 w-full sm:w-56"
          />
          <button type="submit" className="btn-secondary text-xs py-1.5">
            Search
          </button>
        </form>
      </div>

      {loading ? (
        <div className="card p-8 text-center text-sm text-[var(--text-muted)]">Loading synced catalog...</div>
      ) : products.length === 0 ? (
        <div className="card p-8 text-center text-sm text-[var(--text-muted)]">
          No catalog items match your search. Add a product or sync from Shopify.
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {products.map((p) => (
            <div key={p.id} className="card overflow-hidden flex flex-col">
              <div className="relative bg-[var(--bg-elevated)]">
                <img src={p.image_svg_uri} alt={p.title} className="w-full h-40 object-cover" />
                <span className="absolute top-2.5 left-2.5 text-[10px] font-medium px-2 py-0.5 rounded-full bg-black/60 text-emerald-300 border border-emerald-500/30 flex items-center gap-1">
                  <ShieldCheck className="w-3 h-3" /> Grounded
                </span>
                <span
                  className={`absolute top-2.5 right-2.5 text-[10px] font-medium px-2 py-0.5 rounded-full ${
                    p.in_stock ? 'bg-emerald-500/20 text-emerald-300' : 'bg-rose-500/20 text-rose-300'
                  }`}
                >
                  {p.in_stock ? `${p.total_inventory} in stock` : 'Out of stock'}
                </span>
              </div>
              <div className="p-4 flex flex-col gap-2.5 flex-1">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <h3 className="text-sm font-semibold">{p.title}</h3>
                    <span className="text-[11px] uppercase tracking-wider text-[var(--text-muted)]">{p.category}</span>
                  </div>
                  <div className="text-right shrink-0">
                    <div className="text-sm font-semibold text-emerald-400">${p.price.toFixed(2)}</div>
                    {p.compare_at_price && (
                      <div className="text-[11px] text-[var(--text-muted)] line-through">
                        ${p.compare_at_price.toFixed(2)}
                      </div>
                    )}
                  </div>
                </div>

                <p className="text-xs text-[var(--text-muted)] line-clamp-2">{p.description}</p>

                <div className="space-y-1 pt-1">
                  {p.variants.map((v) => (
                    <div
                      key={v.id}
                      className="flex items-center justify-between text-[11px] rounded bg-[var(--bg-elevated)] px-2.5 py-1"
                    >
                      <span className="truncate">{v.title}</span>
                      <span className="font-mono text-[var(--text-muted)] shrink-0 ml-2">
                        {v.sku} · {v.in_stock ? `${v.inventory_qty}` : '0 (Out)'}
                      </span>
                    </div>
                  ))}
                </div>

                <div className="flex items-center justify-between pt-2 mt-auto border-t border-[var(--border-subtle)]">
                  <div className="flex flex-wrap gap-1">
                    {p.tags.slice(0, 3).map((t) => (
                      <span key={t} className="text-[10px] px-1.5 py-0.5 rounded bg-[var(--bg-elevated)] text-[var(--text-muted)]">
                        #{t}
                      </span>
                    ))}
                  </div>
                  <button
                    type="button"
                    aria-label={`Delete ${p.title}`}
                    onClick={() => handleDelete(p.id)}
                    className="text-xs text-rose-400 hover:text-rose-300 p-1"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {showAdd && (
        <div className="fixed inset-0 z-50 bg-black/70 flex items-center justify-center p-4">
          <form onSubmit={handleCreate} className="card w-full max-w-md p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-semibold">Add Grounded Catalog Product</h3>
              <button type="button" onClick={() => setShowAdd(false)} className="text-[var(--text-muted)]">
                <X className="w-4 h-4" />
              </button>
            </div>
            <div>
              <label className="block text-xs text-[var(--text-muted)] mb-1">Product Title</label>
              <input value={title} onChange={(e) => setTitle(e.target.value)} required className="input-field w-full" />
            </div>
            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="block text-xs text-[var(--text-muted)] mb-1">Category</label>
                <select value={cat} onChange={(e) => setCat(e.target.value)} className="input-field w-full">
                  <option value="jewelry">Jewelry</option>
                  <option value="skincare">Skincare</option>
                  <option value="apparel">Apparel</option>
                  <option value="accessories">Accessories</option>
                </select>
              </div>
              <div>
                <label className="block text-xs text-[var(--text-muted)] mb-1">Price (USD)</label>
                <input
                  type="number"
                  step="0.01"
                  min="1"
                  value={price}
                  onChange={(e) => setPrice(e.target.value)}
                  required
                  className="input-field w-full"
                />
              </div>
            </div>
            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="block text-xs text-[var(--text-muted)] mb-1">SKU</label>
                <input
                  value={sku}
                  onChange={(e) => setSku(e.target.value)}
                  placeholder="SG-NEW-001"
                  className="input-field w-full"
                />
              </div>
              <div>
                <label className="block text-xs text-[var(--text-muted)] mb-1">Inventory Qty</label>
                <input
                  type="number"
                  min="0"
                  value={stock}
                  onChange={(e) => setStock(e.target.value)}
                  required
                  className="input-field w-full"
                />
              </div>
            </div>
            <div>
              <label className="block text-xs text-[var(--text-muted)] mb-1">Tags (comma separated)</label>
              <input value={tags} onChange={(e) => setTags(e.target.value)} className="input-field w-full" />
            </div>
            <div>
              <label className="block text-xs text-[var(--text-muted)] mb-1">Description</label>
              <textarea
                rows={3}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                required
                className="input-field w-full"
              />
            </div>
            <div className="flex justify-end gap-2 pt-1">
              <button type="button" onClick={() => setShowAdd(false)} className="btn-secondary text-xs">
                Cancel
              </button>
              <button type="submit" disabled={saving} className="btn-primary text-xs">
                {saving ? 'Saving...' : 'Save Product'}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
