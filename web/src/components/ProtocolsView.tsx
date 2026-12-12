import { useEffect, useState } from 'react';
import { AlertTriangle, Check, Copy, ExternalLink, Network, Search } from 'lucide-react';
import { api } from '../api';

export function ProtocolsView() {
  const [ucp, setUcp] = useState<Record<string, unknown> | null>(null);
  const [acp, setAcp] = useState<Record<string, unknown> | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [copiedKey, setCopiedKey] = useState<string | null>(null);

  const [query, setQuery] = useState('waterproof');
  const [cat, setCat] = useState('');
  const [searchResult, setSearchResult] = useState<Record<string, unknown> | null>(null);
  const [searching, setSearching] = useState(false);

  useEffect(() => {
    setLoading(true);
    Promise.all([api.getUcpManifest(), api.getAcpPreview()])
      .then(([u, a]) => {
        setUcp(u);
        setAcp(a);
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  const runUcpSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    setSearching(true);
    setError(null);
    try {
      const res = await api.searchUcp(query.trim(), cat || undefined);
      setSearchResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'UCP search failed.');
    } finally {
      setSearching(false);
    }
  };

  const copyJson = (key: string, data: unknown) => {
    navigator.clipboard?.writeText(JSON.stringify(data, null, 2)).catch(() => {});
    setCopiedKey(key);
    setTimeout(() => setCopiedKey(null), 1600);
  };

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-semibold tracking-tight">Agentic Commerce Protocols (UCP & ACP)</h1>
        <p className="text-sm text-[var(--text-muted)]">
          Expose machine-readable catalog search and checkout manifests so outside AI shopping agents can discover and transact with your store safely.
        </p>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 px-4 py-2.5 text-sm text-rose-300 flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Endpoint Summary Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
        {[
          { label: 'UCP Discovery Endpoint', path: '/.well-known/ucp', desc: 'Standard merchant capability discovery manifest' },
          { label: 'UCP Search Endpoint', path: '/api/protocols/ucp/search', desc: 'Grounded catalog query for external AI agents' },
          { label: 'ACP Checkout Preview', path: '/api/protocols/acp', desc: 'Agentic checkout session schema & handlers' },
        ].map((ep) => (
          <div key={ep.path} className="card p-4 space-y-1.5">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold">{ep.label}</span>
              <a
                href={ep.path}
                target="_blank"
                rel="noreferrer"
                className="text-emerald-400 hover:underline text-xs flex items-center gap-1"
              >
                Open <ExternalLink className="w-3 h-3" />
              </a>
            </div>
            <div className="font-mono text-xs text-emerald-400">{ep.path}</div>
            <p className="text-xs text-[var(--text-muted)]">{ep.desc}</p>
          </div>
        ))}
      </div>

      {/* Live UCP Search Tester */}
      <div className="card p-4 space-y-3">
        <div className="flex items-center gap-2">
          <Search className="w-4 h-4 text-emerald-400" />
          <h2 className="text-sm font-semibold">Live UCP Catalog Search Tester</h2>
        </div>
        <form onSubmit={runUcpSearch} className="flex flex-col sm:flex-row gap-2">
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Query (e.g. waterproof, serum, hoodie)"
            className="input-field flex-1 text-xs"
          />
          <select value={cat} onChange={(e) => setCat(e.target.value)} className="input-field text-xs sm:w-44">
            <option value="">All Categories</option>
            <option value="jewelry">Jewelry</option>
            <option value="skincare">Skincare</option>
            <option value="apparel">Apparel</option>
          </select>
          <button type="submit" disabled={searching} className="btn-primary text-xs">
            {searching ? 'Querying...' : 'Run UCP Search'}
          </button>
        </form>
        {searchResult && (
          <pre className="p-3 rounded-lg bg-[var(--bg-elevated)] border border-[var(--border-subtle)] font-mono text-[11px] overflow-x-auto max-h-64">
            {JSON.stringify(searchResult, null, 2)}
          </pre>
        )}
      </div>

      {loading ? (
        <div className="card p-8 text-center text-sm text-[var(--text-muted)]">Loading protocol manifests...</div>
      ) : (
        <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
          {/* UCP Manifest */}
          <div className="card p-4 space-y-3">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Network className="w-4 h-4 text-emerald-400" />
                <h2 className="text-sm font-semibold">UCP Manifest (/.well-known/ucp)</h2>
              </div>
              <button
                type="button"
                onClick={() => copyJson('ucp', ucp)}
                className="btn-secondary text-xs py-1 px-2 flex items-center gap-1"
              >
                {copiedKey === 'ucp' ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
                {copiedKey === 'ucp' ? 'Copied' : 'Copy JSON'}
              </button>
            </div>
            <pre className="p-3 rounded-lg bg-[var(--bg-elevated)] border border-[var(--border-subtle)] font-mono text-[11px] overflow-x-auto max-h-[440px]">
              {JSON.stringify(ucp, null, 2)}
            </pre>
          </div>

          {/* ACP Preview */}
          <div className="card p-4 space-y-3">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Network className="w-4 h-4 text-emerald-400" />
                <h2 className="text-sm font-semibold">ACP Checkout Capability (/api/protocols/acp)</h2>
              </div>
              <button
                type="button"
                onClick={() => copyJson('acp', acp)}
                className="btn-secondary text-xs py-1 px-2 flex items-center gap-1"
              >
                {copiedKey === 'acp' ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
                {copiedKey === 'acp' ? 'Copied' : 'Copy JSON'}
              </button>
            </div>
            <pre className="p-3 rounded-lg bg-[var(--bg-elevated)] border border-[var(--border-subtle)] font-mono text-[11px] overflow-x-auto max-h-[440px]">
              {JSON.stringify(acp, null, 2)}
            </pre>
          </div>
        </div>
      )}
    </div>
  );
}
