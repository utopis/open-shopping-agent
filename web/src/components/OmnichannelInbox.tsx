import { useEffect, useState } from 'react';
import {
  AlertTriangle,
  Bot,
  Globe,
  Instagram,
  MessageCircle,
  Plus,
  Send,
  Trash2,
  UserCheck,
  X,
} from 'lucide-react';
import { api } from '../api';
import type { Conversation, Shopper } from '../types';

interface OmnichannelInboxProps {
  onDataChanged: () => void;
}

const CHANNEL_LABELS: Record<string, string> = {
  web: 'Web Widget',
  instagram_dm: 'Instagram DM',
  whatsapp: 'WhatsApp',
};

export function OmnichannelInbox({ onDataChanged }: OmnichannelInboxProps) {
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [activeConv, setActiveConv] = useState<Conversation | null>(null);
  const [activeShopper, setActiveShopper] = useState<Shopper | null>(null);
  const [channelFilter, setChannelFilter] = useState<string>('');
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [replyText, setReplyText] = useState('');
  const [sendingReply, setSendingReply] = useState(false);

  const [simModal, setSimModal] = useState<'instagram_dm' | 'whatsapp' | null>(null);
  const [simName, setSimName] = useState('');
  const [simHandleOrPhone, setSimHandleOrPhone] = useState('');
  const [simMessage, setSimMessage] = useState('');
  const [simBusy, setSimBusy] = useState(false);

  const loadList = async (keepSelected = true) => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.listConversations({
        channel: channelFilter || undefined,
        q: search.trim() || undefined,
      });
      setConversations(res.conversations);
      if (res.conversations.length > 0) {
        const nextId =
          keepSelected && selectedId && res.conversations.some((c) => c.id === selectedId)
            ? selectedId
            : res.conversations[0].id;
        setSelectedId(nextId);
      } else {
        setSelectedId(null);
        setActiveConv(null);
        setActiveShopper(null);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load conversations.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadList();
  }, [channelFilter]);

  useEffect(() => {
    if (!selectedId) return;
    api
      .getConversation(selectedId)
      .then((res) => {
        setActiveConv(res.conversation);
        setActiveShopper(res.shopper);
      })
      .catch((err) => setError(err.message));
  }, [selectedId]);

  const toggleTakeover = async () => {
    if (!activeConv) return;
    try {
      const res = await api.updateConversation(activeConv.id, {
        human_takeover: !activeConv.human_takeover,
      });
      setActiveConv(res.conversation);
      loadList(true);
      onDataChanged();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to update takeover toggle.');
    }
  };

  const sendHumanReply = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeConv || !replyText.trim()) return;
    setSendingReply(true);
    setError(null);
    try {
      const res = await api.postConversationMessage(activeConv.id, {
        sender_type: 'human',
        sender_name: 'Store Specialist',
        body: replyText.trim(),
      });
      setActiveConv(res.conversation);
      setReplyText('');
      loadList(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to send reply.');
    } finally {
      setSendingReply(false);
    }
  };

  const handleDelete = async (id: string) => {
    try {
      await api.deleteConversation(id);
      loadList(false);
      onDataChanged();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Delete failed.');
    }
  };

  const submitWebhookSim = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!simModal || !simMessage.trim() || !simHandleOrPhone.trim()) return;
    setSimBusy(true);
    setError(null);
    try {
      let convId: string;
      if (simModal === 'instagram_dm') {
        const res = await api.simulateInstagramWebhook({
          sender_id: `ig_${Date.now()}`,
          sender_name: simName.trim() || 'Instagram Shopper',
          sender_handle: simHandleOrPhone.trim(),
          message: simMessage.trim(),
        });
        convId = res.conversation.id;
      } else {
        const res = await api.simulateWhatsAppWebhook({
          from_phone: simHandleOrPhone.trim(),
          profile_name: simName.trim() || 'WhatsApp Shopper',
          message: simMessage.trim(),
        });
        convId = res.conversation.id;
      }
      setSimModal(null);
      setSimName('');
      setSimHandleOrPhone('');
      setSimMessage('');
      setSelectedId(convId);
      await loadList(true);
      onDataChanged();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Webhook simulation failed.');
    } finally {
      setSimBusy(false);
    }
  };

  const channelIcon = (ch: string) => {
    if (ch === 'instagram_dm') return <Instagram className="w-3.5 h-3.5 text-pink-400" />;
    if (ch === 'whatsapp') return <MessageCircle className="w-3.5 h-3.5 text-emerald-400" />;
    return <Globe className="w-3.5 h-3.5 text-sky-400" />;
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold tracking-tight">Omnichannel Inbox</h1>
          <p className="text-sm text-[var(--text-muted)]">
            Unified Web widget, Instagram DM, and WhatsApp threads with per-conversation human takeover and dry-run outbound payloads.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => {
              setSimModal('instagram_dm');
              setSimName('Chloe Mercer');
              setSimHandleOrPhone('@chloemercer');
              setSimMessage('Saw your reel — do you have waterproof gold hoops under $70?');
            }}
            className="btn-secondary text-xs flex items-center gap-1.5"
          >
            <Plus className="w-3.5 h-3.5 text-pink-400" /> Test IG DM Webhook
          </button>
          <button
            type="button"
            onClick={() => {
              setSimModal('whatsapp');
              setSimName('Liam Ortiz');
              setSimHandleOrPhone('+14155550199');
              setSimMessage('Hi, I wear size L — is the organic cotton hoodie in stock?');
            }}
            className="btn-secondary text-xs flex items-center gap-1.5"
          >
            <Plus className="w-3.5 h-3.5 text-emerald-400" /> Test WhatsApp Webhook
          </button>
        </div>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 px-4 py-2.5 text-sm text-rose-300 flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        {/* Conversation list */}
        <div className="lg:col-span-4 card flex flex-col h-[640px]">
          <div className="p-3 border-b border-[var(--border-subtle)] space-y-2">
            <div className="flex gap-1.5 flex-wrap">
              {[
                ['', 'All'],
                ['web', 'Web'],
                ['instagram_dm', 'IG DM'],
                ['whatsapp', 'WhatsApp'],
              ].map(([val, label]) => (
                <button
                  key={val || 'all'}
                  type="button"
                  onClick={() => setChannelFilter(val)}
                  className={`text-xs px-2.5 py-1 rounded-md font-medium transition-colors ${
                    channelFilter === val
                      ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/40'
                      : 'bg-[var(--bg-elevated)] text-[var(--text-muted)] border border-transparent'
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                loadList();
              }}
              className="flex gap-1.5"
            >
              <input
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search shopper or message..."
                className="input-field flex-1 text-xs py-1.5"
              />
              <button type="submit" className="btn-secondary text-xs py-1.5 px-2.5">
                Filter
              </button>
            </form>
          </div>

          <div className="flex-1 overflow-y-auto divide-y divide-[var(--border-subtle)]">
            {loading ? (
              <div className="p-6 text-center text-xs text-[var(--text-muted)]">Loading conversations...</div>
            ) : conversations.length === 0 ? (
              <div className="p-6 text-center text-xs text-[var(--text-muted)]">
                No conversations match this filter. Simulate an IG DM or WhatsApp webhook above.
              </div>
            ) : (
              conversations.map((c) => (
                <button
                  key={c.id}
                  type="button"
                  onClick={() => setSelectedId(c.id)}
                  className={`w-full text-left p-3.5 transition-colors hover:bg-[var(--bg-elevated)] ${
                    selectedId === c.id ? 'bg-[var(--bg-elevated)] border-l-2 border-emerald-500' : ''
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-1.5 font-medium text-sm truncate">
                      {channelIcon(c.channel)}
                      <span className="truncate">{c.shopper_name}</span>
                    </div>
                    {c.human_takeover && (
                      <span className="text-[10px] px-1.5 py-0.5 rounded bg-amber-500/20 text-amber-300 shrink-0">
                        Human
                      </span>
                    )}
                  </div>
                  <p className="text-xs text-[var(--text-muted)] truncate mt-1">{c.last_message || 'No messages'}</p>
                  <div className="flex items-center justify-between mt-1.5 text-[10px] text-[var(--text-muted)]">
                    <span>{CHANNEL_LABELS[c.channel] || c.channel}</span>
                    <span className="font-mono">{c.intent}</span>
                  </div>
                </button>
              ))
            )}
          </div>
        </div>

        {/* Thread view */}
        <div className="lg:col-span-8 card flex flex-col h-[640px]">
          {!activeConv ? (
            <div className="flex-1 flex items-center justify-center text-sm text-[var(--text-muted)]">
              Select a conversation to inspect messages and manage human takeover.
            </div>
          ) : (
            <>
              <div className="px-4 py-3 border-b border-[var(--border-subtle)] flex flex-wrap items-center justify-between gap-2">
                <div>
                  <div className="flex items-center gap-2">
                    {channelIcon(activeConv.channel)}
                    <h2 className="text-sm font-semibold">{activeConv.shopper_name}</h2>
                    <span className="text-[11px] font-mono text-[var(--text-muted)]">
                      {CHANNEL_LABELS[activeConv.channel]}
                    </span>
                  </div>
                  {activeShopper && (
                    <div className="text-[11px] text-[var(--text-muted)] mt-0.5">
                      {activeShopper.handle || activeShopper.phone || activeShopper.email || activeShopper.id}
                      {activeShopper.style_concerns.length > 0 && (
                        <span> · Prefs: {activeShopper.style_concerns.slice(0, 3).join(', ')}</span>
                      )}
                    </div>
                  )}
                </div>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={toggleTakeover}
                    className={`text-xs px-3 py-1.5 rounded-lg font-medium flex items-center gap-1.5 border transition-colors ${
                      activeConv.human_takeover
                        ? 'bg-amber-500/20 border-amber-500/40 text-amber-300'
                        : 'bg-[var(--bg-elevated)] border-[var(--border-subtle)] text-[var(--text-primary)]'
                    }`}
                  >
                    {activeConv.human_takeover ? (
                      <>
                        <UserCheck className="w-3.5 h-3.5" /> Human Takeover ON (Resume AI)
                      </>
                    ) : (
                      <>
                        <Bot className="w-3.5 h-3.5 text-emerald-400" /> AI Active (Take Over)
                      </>
                    )}
                  </button>
                  <button
                    type="button"
                    aria-label="Delete conversation"
                    onClick={() => handleDelete(activeConv.id)}
                    className="btn-danger p-1.5"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>

              <div className="flex-1 overflow-y-auto p-4 space-y-3">
                {(activeConv.messages || []).map((m) => (
                  <div
                    key={m.id}
                    className={`rounded-xl p-3 text-sm border ${
                      m.sender_type === 'shopper'
                        ? 'bg-[var(--bg-elevated)] border-[var(--border-subtle)] mr-10'
                        : m.sender_type === 'human'
                          ? 'bg-amber-500/10 border-amber-500/30 ml-10'
                          : 'bg-emerald-500/10 border-emerald-500/25 ml-10'
                    }`}
                  >
                    <div className="flex items-center justify-between text-[11px] text-[var(--text-muted)] mb-1">
                      <span className="font-medium">{m.sender_name}</span>
                      <span className="font-mono">{m.sender_type}</span>
                    </div>
                    <p className="whitespace-pre-wrap leading-relaxed">{m.body}</p>
                    {m.product_cards && m.product_cards.length > 0 && (
                      <div className="mt-2 flex flex-wrap gap-2">
                        {m.product_cards.map((p) => (
                          <div
                            key={p.id}
                            className="flex items-center gap-2 rounded-lg bg-[var(--bg-surface)] border border-[var(--border-subtle)] px-2.5 py-1.5 text-xs"
                          >
                            <img src={p.image_svg_uri} alt={p.title} className="w-8 h-6 rounded object-cover" />
                            <span className="font-medium">{p.title}</span>
                            <span className="text-emerald-400 font-mono">${p.price.toFixed(2)}</span>
                          </div>
                        ))}
                      </div>
                    )}
                    {m.outbound_preview && (
                      <details className="mt-2 text-[11px]">
                        <summary className="cursor-pointer text-[var(--text-muted)]">
                          Dry-run outbound webhook payload ({activeConv.channel})
                        </summary>
                        <pre className="mt-1.5 p-2 rounded bg-black/40 font-mono text-[10px] overflow-x-auto text-zinc-200">
                          {JSON.stringify(m.outbound_preview, null, 2)}
                        </pre>
                      </details>
                    )}
                  </div>
                ))}
              </div>

              <form onSubmit={sendHumanReply} className="p-3 border-t border-[var(--border-subtle)] flex gap-2">
                <input
                  type="text"
                  value={replyText}
                  onChange={(e) => setReplyText(e.target.value)}
                  placeholder={`Reply as human specialist to ${activeConv.shopper_name}...`}
                  className="input-field flex-1"
                  disabled={sendingReply}
                />
                <button type="submit" disabled={sendingReply || !replyText.trim()} className="btn-primary flex items-center gap-1.5">
                  <Send className="w-4 h-4" /> Send
                </button>
              </form>
            </>
          )}
        </div>
      </div>

      {/* Inbound Webhook Simulator Modal */}
      {simModal && (
        <div className="fixed inset-0 z-50 bg-black/70 flex items-center justify-center p-4">
          <form onSubmit={submitWebhookSim} className="card w-full max-w-md p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-semibold">
                Simulate Inbound {simModal === 'instagram_dm' ? 'Instagram DM' : 'WhatsApp'} Webhook
              </h3>
              <button type="button" onClick={() => setSimModal(null)} className="text-[var(--text-muted)]">
                <X className="w-4 h-4" />
              </button>
            </div>
            <div>
              <label className="block text-xs text-[var(--text-muted)] mb-1">Shopper Name</label>
              <input
                type="text"
                value={simName}
                onChange={(e) => setSimName(e.target.value)}
                required
                className="input-field w-full"
              />
            </div>
            <div>
              <label className="block text-xs text-[var(--text-muted)] mb-1">
                {simModal === 'instagram_dm' ? 'Instagram Handle' : 'WhatsApp Phone'}
              </label>
              <input
                type="text"
                value={simHandleOrPhone}
                onChange={(e) => setSimHandleOrPhone(e.target.value)}
                required
                className="input-field w-full"
              />
            </div>
            <div>
              <label className="block text-xs text-[var(--text-muted)] mb-1">Inbound Message</label>
              <textarea
                rows={3}
                value={simMessage}
                onChange={(e) => setSimMessage(e.target.value)}
                required
                className="input-field w-full"
              />
            </div>
            <div className="flex justify-end gap-2 pt-1">
              <button type="button" onClick={() => setSimModal(null)} className="btn-secondary text-xs">
                Cancel
              </button>
              <button type="submit" disabled={simBusy} className="btn-primary text-xs">
                {simBusy ? 'Processing...' : 'POST to Webhook'}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
