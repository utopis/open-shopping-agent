import { useEffect, useState } from 'react';
import { AlertTriangle, CheckCircle2, ClipboardList, ShieldAlert, X, XCircle } from 'lucide-react';
import { api } from '../api';
import type { Approval, ApprovalAuditLog, ApprovalRule } from '../types';

interface ApprovalsViewProps {
  onDataChanged: () => void;
}

export function ApprovalsView({ onDataChanged }: ApprovalsViewProps) {
  const [approvals, setApprovals] = useState<Approval[]>([]);
  const [rules, setRules] = useState<ApprovalRule[]>([]);
  const [logs, setLogs] = useState<ApprovalAuditLog[]>([]);
  const [statusFilter, setStatusFilter] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [deciding, setDeciding] = useState<{ approval: Approval; decision: 'approved' | 'rejected' } | null>(null);
  const [actor, setActor] = useState('Brand Ops Manager');
  const [note, setNote] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const loadAll = async () => {
    setLoading(true);
    setError(null);
    try {
      const [aRes, rRes, lRes] = await Promise.all([
        api.listApprovals(statusFilter || undefined),
        api.listApprovalRules(),
        api.listApprovalAuditLogs(),
      ]);
      setApprovals(aRes.approvals);
      setRules(rRes.rules);
      setLogs(lRes.logs);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load approval queue.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, [statusFilter]);

  const handleRuleUpdate = async (rule: ApprovalRule, nextThreshold: number, nextEnabled: boolean) => {
    setError(null);
    try {
      await api.updateApprovalRule(rule.id, { threshold_value: nextThreshold, enabled: nextEnabled });
      setNotice(`Updated rule "${rule.name}".`);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Rule update failed.');
    }
  };

  const submitDecision = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!deciding || !note.trim()) return;
    setSubmitting(true);
    setError(null);
    try {
      const res = await api.decideApproval(deciding.approval.id, {
        decision: deciding.decision,
        actor: actor.trim() || 'Brand Ops Manager',
        note: note.trim(),
      });
      const checkoutUrl =
        res.checkout_result && typeof res.checkout_result.checkout_url === 'string'
          ? ` — Checkout link released: ${res.checkout_result.checkout_url}`
          : '';
      setNotice(`Approval ${deciding.decision}${checkoutUrl}`);
      setDeciding(null);
      setNote('');
      await loadAll();
      onDataChanged();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Decision failed.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-semibold tracking-tight">Human-in-the-Loop Purchase Approval Gate</h1>
        <p className="text-sm text-[var(--text-muted)]">
          Orders above your spend threshold, discounts above your percentage ceiling, or custom promo codes pause here before any checkout link executes.
        </p>
      </div>

      {notice && (
        <div className="rounded-lg border border-emerald-500/35 bg-emerald-500/10 px-4 py-2.5 text-xs text-emerald-300 flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          <span className="break-all">{notice}</span>
        </div>
      )}

      {error && (
        <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 px-4 py-2.5 text-sm text-rose-300 flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Configurable Approval Rules */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
        {rules.map((r) => (
          <div key={r.id} className="card p-4 space-y-2.5">
            <div className="flex items-center justify-between gap-2">
              <h3 className="text-sm font-semibold">{r.name}</h3>
              <label className="inline-flex items-center gap-1.5 text-xs cursor-pointer">
                <input
                  type="checkbox"
                  checked={r.enabled}
                  onChange={(e) => handleRuleUpdate(r, r.threshold_value, e.target.checked)}
                  className="accent-emerald-500"
                />
                <span>{r.enabled ? 'Active' : 'Off'}</span>
              </label>
            </div>
            <p className="text-xs text-[var(--text-muted)]">{r.description}</p>
            {r.rule_type !== 'custom_promo' && (
              <div className="flex items-center gap-2 pt-1">
                <span className="text-xs text-[var(--text-muted)]">
                  {r.rule_type === 'spend_threshold' ? 'Limit ($)' : 'Max (%)'}
                </span>
                <input
                  type="number"
                  min={0}
                  max={r.rule_type === 'discount_pct' ? 90 : 100000}
                  defaultValue={r.threshold_value}
                  onBlur={(e) => {
                    const val = Number(e.target.value);
                    if (!Number.isNaN(val) && val !== r.threshold_value) {
                      handleRuleUpdate(r, val, r.enabled);
                    }
                  }}
                  className="input-field w-24 text-xs py-1 font-mono"
                />
              </div>
            )}
          </div>
        ))}
      </div>

      {/* Queue Filter */}
      <div className="flex gap-1.5">
        {[
          ['', 'All Requests'],
          ['pending', 'Pending'],
          ['approved', 'Approved'],
          ['rejected', 'Rejected'],
        ].map(([val, label]) => (
          <button
            key={val || 'all'}
            type="button"
            onClick={() => setStatusFilter(val)}
            className={`text-xs px-3 py-1.5 rounded-md font-medium ${
              statusFilter === val
                ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/40'
                : 'bg-[var(--bg-surface)] border border-[var(--border-subtle)] text-[var(--text-muted)]'
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {/* Queue Items */}
      {loading ? (
        <div className="card p-8 text-center text-sm text-[var(--text-muted)]">Loading approval queue...</div>
      ) : approvals.length === 0 ? (
        <div className="card p-8 text-center text-sm text-[var(--text-muted)]">
          No approval requests in this state. Trigger one in the Storefront Simulator by testing a $250+ cart or custom promo code like VIP25.
        </div>
      ) : (
        <div className="space-y-3">
          {approvals.map((a) => (
            <div key={a.id} className="card p-4 space-y-3">
              <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-3">
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <ShieldAlert className="w-4 h-4 text-amber-400" />
                    <span className="text-sm font-semibold">{a.shopper_name}</span>
                    <span
                      className={`text-[11px] font-medium px-2 py-0.5 rounded-full ${
                        a.status === 'pending'
                          ? 'bg-amber-500/20 text-amber-300'
                          : a.status === 'approved'
                            ? 'bg-emerald-500/20 text-emerald-300'
                            : 'bg-rose-500/20 text-rose-300'
                      }`}
                    >
                      {a.status}
                    </span>
                    <span className="text-[11px] font-mono text-[var(--text-muted)]">{a.checkout_provider}</span>
                  </div>
                  <div className="text-xs font-medium text-amber-300">{a.triggered_rule}</div>
                  <p className="text-xs text-[var(--text-muted)]">{a.reason}</p>
                </div>

                <div className="flex items-center gap-3 shrink-0">
                  <div className="text-right">
                    <div className="text-sm font-semibold font-mono text-emerald-400">${a.amount.toFixed(2)}</div>
                    {a.discount_pct > 0 && (
                      <div className="text-[11px] text-[var(--text-muted)]">
                        {a.promo_code || 'Discount'} ({a.discount_pct}% off)
                      </div>
                    )}
                  </div>
                  {a.status === 'pending' && (
                    <div className="flex gap-2">
                      <button
                        type="button"
                        onClick={() => {
                          setDeciding({ approval: a, decision: 'approved' });
                          setNote('Verified margin and approved checkout link.');
                        }}
                        className="btn-primary text-xs py-1.5 flex items-center gap-1"
                      >
                        <CheckCircle2 className="w-3.5 h-3.5" /> Approve
                      </button>
                      <button
                        type="button"
                        onClick={() => {
                          setDeciding({ approval: a, decision: 'rejected' });
                          setNote('Discount exceeds campaign policy; offer BUNDLE15 instead.');
                        }}
                        className="btn-danger text-xs py-1.5 flex items-center gap-1"
                      >
                        <XCircle className="w-3.5 h-3.5" /> Reject
                      </button>
                    </div>
                  )}
                </div>
              </div>

              {a.decision_note && (
                <div className="text-xs rounded-lg bg-[var(--bg-elevated)] px-3 py-2 text-[var(--text-muted)]">
                  <strong>{a.decided_by}</strong>: {a.decision_note}
                </div>
              )}

              <details className="text-xs">
                <summary className="cursor-pointer text-[var(--text-muted)]">Proposed Checkout Payload</summary>
                <pre className="mt-2 p-2.5 rounded-lg bg-black/40 font-mono text-[10px] overflow-x-auto text-zinc-200">
                  {JSON.stringify(a.proposed_payload, null, 2)}
                </pre>
              </details>
            </div>
          ))}
        </div>
      )}

      {/* Audit Log */}
      <div className="card p-4 space-y-3">
        <div className="flex items-center gap-2">
          <ClipboardList className="w-4 h-4 text-emerald-400" />
          <h2 className="text-sm font-semibold">Approval Audit Log</h2>
        </div>
        {logs.length === 0 ? (
          <p className="text-xs text-[var(--text-muted)]">No audit events recorded yet.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead>
                <tr className="border-b border-[var(--border-subtle)] text-[var(--text-muted)]">
                  <th className="py-2 pr-3 font-medium">Timestamp</th>
                  <th className="py-2 pr-3 font-medium">Approval ID</th>
                  <th className="py-2 pr-3 font-medium">Action</th>
                  <th className="py-2 pr-3 font-medium">Actor</th>
                  <th className="py-2 font-medium">Note</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border-subtle)]">
                {logs.map((l) => (
                  <tr key={l.id}>
                    <td className="py-2 pr-3 font-mono text-[11px] text-[var(--text-muted)] whitespace-nowrap">
                      {l.created_at.replace('T', ' ').slice(0, 19)}
                    </td>
                    <td className="py-2 pr-3 font-mono text-[11px]">{l.approval_id}</td>
                    <td className="py-2 pr-3">
                      <span className="px-2 py-0.5 rounded bg-[var(--bg-elevated)] font-medium">{l.action}</span>
                    </td>
                    <td className="py-2 pr-3">{l.actor}</td>
                    <td className="py-2 text-[var(--text-muted)]">{l.note}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Decision Modal */}
      {deciding && (
        <div className="fixed inset-0 z-50 bg-black/70 flex items-center justify-center p-4">
          <form onSubmit={submitDecision} className="card w-full max-w-md p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-semibold">
                {deciding.decision === 'approved' ? 'Approve & Release Checkout Link' : 'Reject Purchase Request'}
              </h3>
              <button type="button" onClick={() => setDeciding(null)} className="text-[var(--text-muted)]">
                <X className="w-4 h-4" />
              </button>
            </div>
            <p className="text-xs text-[var(--text-muted)]">
              Shopper: <strong>{deciding.approval.shopper_name}</strong> · Amount:{' '}
              <strong>${deciding.approval.amount.toFixed(2)}</strong>
            </p>
            <div>
              <label className="block text-xs text-[var(--text-muted)] mb-1">Reviewer Name</label>
              <input value={actor} onChange={(e) => setActor(e.target.value)} required className="input-field w-full" />
            </div>
            <div>
              <label className="block text-xs text-[var(--text-muted)] mb-1">Audit Reason / Note</label>
              <textarea rows={3} value={note} onChange={(e) => setNote(e.target.value)} required className="input-field w-full" />
            </div>
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setDeciding(null)} className="btn-secondary text-xs">
                Cancel
              </button>
              <button
                type="submit"
                disabled={submitting}
                className={deciding.decision === 'approved' ? 'btn-primary text-xs' : 'btn-danger text-xs'}
              >
                {submitting ? 'Submitting...' : deciding.decision === 'approved' ? 'Confirm Approval' : 'Confirm Rejection'}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
