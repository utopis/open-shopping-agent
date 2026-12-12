import { useEffect, useState } from 'react';
import { AlertTriangle, CheckCircle2, KeyRound, RotateCcw, Save } from 'lucide-react';
import { api } from '../api';
import type { AgentConfig, IntegrationStatus, SettingItem } from '../types';

interface SettingsViewProps {
  onDataChanged: () => void;
}

const GROUP_TITLES: Record<string, string> = {
  general: 'Brand & Storefront',
  approvals: 'Purchase Approval Thresholds',
  shopify: 'Shopify Storefront & Admin API',
  ai: 'AI Engine (OpenAI-Compatible & Anthropic)',
  payments: 'Stripe Payment Links',
  channels: 'Omnichannel Webhooks (Instagram DM & WhatsApp)',
};

export function SettingsView({ onDataChanged }: SettingsViewProps) {
  const [settings, setSettings] = useState<SettingItem[]>([]);
  const [integrations, setIntegrations] = useState<IntegrationStatus[]>([]);
  const [draftValues, setDraftValues] = useState<Record<string, string>>({});
  const [agentConfig, setAgentConfig] = useState<AgentConfig | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [savingVoice, setSavingVoice] = useState(false);
  const [resetting, setResetting] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadAll = async () => {
    setLoading(true);
    setError(null);
    try {
      const [sRes, cRes] = await Promise.all([api.getSettings(), api.getAgentConfig()]);
      setSettings(sRes.settings);
      setIntegrations(sRes.integrations);
      const initial: Record<string, string> = {};
      sRes.settings.forEach((item) => {
        initial[item.key] = item.secret ? item.masked_value : item.masked_value;
      });
      setDraftValues(initial);
      setAgentConfig(cRes.config);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load settings.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleSaveEnv = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    setNotice(null);
    try {
      const res = await api.updateSettings(draftValues);
      setSettings(res.settings);
      setIntegrations(res.integrations);
      const refreshed: Record<string, string> = {};
      res.settings.forEach((item) => {
        refreshed[item.key] = item.masked_value;
      });
      setDraftValues(refreshed);
      setNotice(`Saved ${res.count} setting(s) safely to local .env (secrets stay masked and are never echoed back).`);
      onDataChanged();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to save settings.');
    } finally {
      setSaving(false);
    }
  };

  const handleSaveVoice = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!agentConfig) return;
    setSavingVoice(true);
    setError(null);
    setNotice(null);
    try {
      const res = await api.updateAgentConfig({
        brand_voice: agentConfig.brand_voice,
        greeting_message: agentConfig.greeting_message,
        max_recommendations: agentConfig.max_recommendations,
        enforce_catalog_grounding: agentConfig.enforce_catalog_grounding,
        auto_extract_memory: agentConfig.auto_extract_memory,
        default_checkout_provider: agentConfig.default_checkout_provider,
      });
      setAgentConfig(res.config);
      setNotice('Updated Shopping Agent behavior & guardrails.');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to update agent config.');
    } finally {
      setSavingVoice(false);
    }
  };

  const handleResetDemo = async () => {
    setResetting(true);
    setError(null);
    setNotice(null);
    try {
      const res = await api.resetDemo();
      setNotice(
        `Reset DEMO DATA workspace (${res.summary.products} products, ${res.summary.shoppers} shoppers, ${res.summary.conversations} conversations).`
      );
      onDataChanged();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to reset demo data.');
    } finally {
      setResetting(false);
    }
  };

  if (loading) {
    return <div className="card p-8 text-center text-sm text-[var(--text-muted)]">Loading settings...</div>;
  }

  const groups = Array.from(new Set(settings.map((s) => s.group)));

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold tracking-tight">Settings, API Keys & Agent Guardrails</h1>
          <p className="text-sm text-[var(--text-muted)]">
            Keys are validated against newline/.env injection, stored only in local <code>.env</code>, and always masked on read.
          </p>
        </div>
        <button
          type="button"
          onClick={handleResetDemo}
          disabled={resetting}
          className="btn-secondary text-xs flex items-center gap-1.5"
        >
          <RotateCcw className={`w-3.5 h-3.5 ${resetting ? 'animate-spin' : ''}`} />
          {resetting ? 'Resetting...' : 'Reset Demo Data'}
        </button>
      </div>

      {notice && (
        <div className="rounded-lg border border-emerald-500/35 bg-emerald-500/10 px-4 py-2.5 text-xs text-emerald-300 flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          <span>{notice}</span>
        </div>
      )}

      {error && (
        <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 px-4 py-2.5 text-sm text-rose-300 flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Integration Status Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-5 gap-3">
        {integrations.map((intg) => (
          <div key={intg.id} className="card p-3.5 space-y-1.5">
            <div className="flex items-center justify-between gap-2">
              <span className="text-xs font-semibold truncate">{intg.name}</span>
              <span
                className={`text-[10px] font-medium px-2 py-0.5 rounded-full shrink-0 ${
                  intg.mode === 'live'
                    ? 'bg-emerald-500/20 text-emerald-300'
                    : 'bg-amber-500/15 text-amber-300'
                }`}
              >
                {intg.mode.toUpperCase()}
              </span>
            </div>
            <p className="text-[11px] text-[var(--text-muted)]">{intg.detail}</p>
          </div>
        ))}
      </div>

      {/* Agent Behavior & Guardrails */}
      {agentConfig && (
        <form onSubmit={handleSaveVoice} className="card p-4 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold">Shopping Agent Persona & Grounding Guardrails</h2>
            <button type="submit" disabled={savingVoice} className="btn-primary text-xs flex items-center gap-1.5 py-1.5">
              <Save className="w-3.5 h-3.5" /> {savingVoice ? 'Saving...' : 'Save Agent Config'}
            </button>
          </div>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs text-[var(--text-muted)] mb-1">Brand Voice & System Guardrails</label>
              <textarea
                rows={3}
                value={agentConfig.brand_voice}
                onChange={(e) => setAgentConfig({ ...agentConfig, brand_voice: e.target.value })}
                className="input-field w-full text-xs"
              />
            </div>
            <div>
              <label className="block text-xs text-[var(--text-muted)] mb-1">Default Storefront Greeting</label>
              <textarea
                rows={3}
                value={agentConfig.greeting_message}
                onChange={(e) => setAgentConfig({ ...agentConfig, greeting_message: e.target.value })}
                className="input-field w-full text-xs"
              />
            </div>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs pt-1">
            <div>
              <label className="block text-[var(--text-muted)] mb-1">Default Checkout Adapter</label>
              <select
                value={agentConfig.default_checkout_provider}
                onChange={(e) =>
                  setAgentConfig({
                    ...agentConfig,
                    default_checkout_provider: e.target.value as AgentConfig['default_checkout_provider'],
                  })
                }
                className="input-field w-full text-xs"
              >
                <option value="shopify_storefront">Shopify Storefront (cartCreate)</option>
                <option value="shopify_draft_order">Shopify Admin (draftOrderCreate)</option>
                <option value="stripe_payment_link">Stripe Payment Link</option>
              </select>
            </div>
            <label className="flex items-center gap-2 pt-5 cursor-pointer">
              <input
                type="checkbox"
                checked={agentConfig.enforce_catalog_grounding}
                onChange={(e) => setAgentConfig({ ...agentConfig, enforce_catalog_grounding: e.target.checked })}
                className="accent-emerald-500"
              />
              <span>Enforce strict catalog SKU grounding</span>
            </label>
            <label className="flex items-center gap-2 pt-5 cursor-pointer">
              <input
                type="checkbox"
                checked={agentConfig.auto_extract_memory}
                onChange={(e) => setAgentConfig({ ...agentConfig, auto_extract_memory: e.target.checked })}
                className="accent-emerald-500"
              />
              <span>Auto-extract shopper preference memory</span>
            </label>
          </div>
        </form>
      )}

      {/* .env Credentials Form */}
      <form onSubmit={handleSaveEnv} className="space-y-4">
        {groups.map((grp) => (
          <div key={grp} className="card p-4 space-y-3">
            <div className="flex items-center gap-2">
              <KeyRound className="w-4 h-4 text-emerald-400" />
              <h2 className="text-sm font-semibold">{GROUP_TITLES[grp] || grp}</h2>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {settings
                .filter((s) => s.group === grp)
                .map((item) => (
                  <div key={item.key} className="space-y-1">
                    <div className="flex items-center justify-between">
                      <label className="text-xs font-medium">{item.label}</label>
                      <span
                        className={`text-[10px] font-mono ${
                          item.configured ? 'text-emerald-400' : 'text-[var(--text-muted)]'
                        }`}
                      >
                        {item.configured ? 'Configured' : 'Not set'}
                      </span>
                    </div>
                    <input
                      type={item.secret ? 'password' : 'text'}
                      value={draftValues[item.key] ?? ''}
                      onChange={(e) => setDraftValues({ ...draftValues, [item.key]: e.target.value })}
                      placeholder={item.placeholder}
                      autoComplete="off"
                      className="input-field w-full text-xs font-mono"
                    />
                    <p className="text-[11px] text-[var(--text-muted)]">{item.help}</p>
                  </div>
                ))}
            </div>
          </div>
        ))}

        <div className="flex justify-end">
          <button type="submit" disabled={saving} className="btn-primary flex items-center gap-2">
            <Save className="w-4 h-4" />
            {saving ? 'Validating & Saving to .env...' : 'Save Settings to .env'}
          </button>
        </div>
      </form>
    </div>
  );
}
