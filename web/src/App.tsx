import { useEffect, useState } from 'react';
import {
  BarChart3,
  Brain,
  ExternalLink,
  Inbox,
  Menu,
  Moon,
  Network,
  Package,
  Settings,
  ShieldCheck,
  ShoppingBag,
  Sparkles,
  Sun,
  X,
} from 'lucide-react';
import { api } from './api';
import type { HealthResponse } from './types';
import { StorefrontSimulator } from './components/StorefrontSimulator';
import { OmnichannelInbox } from './components/OmnichannelInbox';
import { CatalogView } from './components/CatalogView';
import { ShoppersView } from './components/ShoppersView';
import { ApprovalsView } from './components/ApprovalsView';
import { ProtocolsView } from './components/ProtocolsView';
import { AnalyticsView } from './components/AnalyticsView';
import { SettingsView } from './components/SettingsView';

type TabId =
  | 'simulator'
  | 'inbox'
  | 'catalog'
  | 'shoppers'
  | 'approvals'
  | 'protocols'
  | 'analytics'
  | 'settings';

const NAV_ITEMS: { id: TabId; label: string; icon: typeof Sparkles }[] = [
  { id: 'simulator', label: 'Storefront Simulator', icon: Sparkles },
  { id: 'inbox', label: 'Omnichannel Inbox', icon: Inbox },
  { id: 'catalog', label: 'Catalog', icon: Package },
  { id: 'shoppers', label: 'Shopper Profiles', icon: Brain },
  { id: 'approvals', label: 'Approval Queue', icon: ShieldCheck },
  { id: 'protocols', label: 'UCP & ACP Protocols', icon: Network },
  { id: 'analytics', label: 'Analytics', icon: BarChart3 },
  { id: 'settings', label: 'Settings & Keys', icon: Settings },
];

export default function App() {
  const [activeTab, setActiveTab] = useState<TabId>('simulator');
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [theme, setTheme] = useState<'dark' | 'light'>(() => {
    try {
      return localStorage.getItem('shopping_agent_theme') === 'light' ? 'light' : 'dark';
    } catch {
      return 'dark';
    }
  });

  const refreshHealth = () => {
    api
      .health()
      .then(setHealth)
      .catch(() => {});
  };

  useEffect(() => {
    refreshHealth();
  }, []);

  useEffect(() => {
    const root = document.documentElement;
    if (theme === 'light') {
      root.classList.remove('dark');
      root.classList.add('light');
    } else {
      root.classList.remove('light');
      root.classList.add('dark');
    }
    try {
      localStorage.setItem('shopping_agent_theme', theme);
    } catch {
      // ignore storage errors
    }
  }, [theme]);

  const toggleTheme = () => setTheme((prev) => (prev === 'dark' ? 'light' : 'dark'));

  const brandName = health?.brand_name || 'Solstice Goods';
  const pendingApprovals = health?.counts?.pending_approvals ?? 0;

  const renderSidebarContent = () => (
    <div className="flex flex-col h-full">
      <div className="px-4 py-4 border-b border-[var(--border-subtle)] space-y-2.5">
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-2.5 min-w-0">
            <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-violet-500 to-indigo-600 shadow-lg shadow-violet-500/25 ring-1 ring-white/15 flex items-center justify-center text-white shrink-0">
              <ShoppingBag className="w-4 h-4" />
            </div>
            <div className="min-w-0">
              <div className="text-[10px] font-bold uppercase tracking-[0.16em] text-violet-600 dark:text-violet-400">
                AI COMMERCE
              </div>
              <div className="text-sm font-semibold tracking-tight leading-tight truncate">
                Open Shopping Agent
              </div>
            </div>
          </div>
          <button
            type="button"
            onClick={() => setMobileMenuOpen(false)}
            className="lg:hidden text-[var(--text-muted)] p-1"
            aria-label="Close navigation"
          >
            <X className="w-5 h-5" />
          </button>
        </div>
        <div className="flex items-center justify-between gap-2">
          <span className="text-xs text-[var(--text-muted)] truncate">{brandName}</span>
          <span className="inline-flex items-center px-2 py-0.5 rounded-full text-[9px] font-semibold uppercase tracking-wider bg-violet-500/15 text-violet-700 dark:text-violet-300 ring-1 ring-violet-500/25 shrink-0">
            $0/MO OPEN SOURCE
          </span>
        </div>
      </div>

      {health?.is_demo_data && (
        <div className="mx-3 mt-3 px-3 py-2 rounded-lg bg-amber-500/10 border border-amber-500/30 text-amber-300 text-[11px] font-medium flex items-center justify-between">
          <span>DEMO DATA</span>
          <button
            type="button"
            onClick={() => {
              setActiveTab('settings');
              setMobileMenuOpen(false);
            }}
            className="underline text-[10px]"
          >
            Add Keys
          </button>
        </div>
      )}

      <nav className="flex-1 px-2.5 py-3 space-y-1 overflow-y-auto">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const active = activeTab === item.id;
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => {
                setActiveTab(item.id);
                setMobileMenuOpen(false);
              }}
              className={`w-full flex items-center justify-between gap-2.5 px-3 py-2 rounded-lg text-sm font-medium transition-all duration-150 ${
                active
                  ? 'bg-gradient-to-r from-violet-500/20 to-indigo-500/10 text-violet-700 dark:text-violet-300 ring-1 ring-violet-500/30'
                  : 'text-[var(--text-muted)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-elevated)]'
              }`}
            >
              <span className="flex items-center gap-2.5 truncate">
                <Icon className="w-4 h-4 shrink-0" />
                <span className="truncate">{item.label}</span>
              </span>
              {item.id === 'approvals' && pendingApprovals > 0 && (
                <span className="text-[10px] font-mono px-1.5 py-0.5 rounded-full bg-amber-500/20 text-amber-300">
                  {pendingApprovals}
                </span>
              )}
            </button>
          );
        })}
      </nav>

      <div className="p-3 border-t border-[var(--border-subtle)] space-y-2.5">
        <button
          type="button"
          onClick={toggleTheme}
          className="btn-secondary w-full text-xs flex items-center justify-center gap-2 py-2"
        >
          {theme === 'dark' ? <Sun className="w-3.5 h-3.5 text-amber-300" /> : <Moon className="w-3.5 h-3.5" />}
          {theme === 'dark' ? 'Switch to Light Mode' : 'Switch to Obsidian Dark'}
        </button>

        <a
          href="https://ai-commerce-community.up.railway.app"
          target="_blank"
          rel="noreferrer"
          className="block rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-elevated)] px-3 py-2 text-[11px] hover:border-violet-500/45 transition-colors"
        >
          <div className="font-semibold text-[var(--text-primary)] flex items-center justify-between">
            <span>Built for the AI Commerce Community</span>
            <ExternalLink className="w-3 h-3 text-violet-600 dark:text-violet-400 shrink-0 ml-1" />
          </div>
          <div className="text-[var(--text-muted)] mt-0.5">Free self-hosted DTC AI tools</div>
        </a>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex flex-col lg:flex-row">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:block w-64 shrink-0 border-r border-[var(--border-subtle)] bg-[var(--bg-surface)]/95 backdrop-blur-xl sticky top-0 h-screen">
        {renderSidebarContent()}
      </aside>

      {/* Mobile Top Bar */}
      <header className="lg:hidden sticky top-0 z-40 bg-[var(--bg-surface)]/95 backdrop-blur-xl border-b border-[var(--border-subtle)] px-4 py-3 flex items-center justify-between gap-2">
        <div className="flex items-center gap-2.5 min-w-0">
          <button
            type="button"
            onClick={() => setMobileMenuOpen(true)}
            className="p-1.5 rounded-lg bg-[var(--bg-elevated)] border border-[var(--border-subtle)]"
            aria-label="Open navigation"
          >
            <Menu className="w-4 h-4" />
          </button>
          <span className="text-sm font-semibold truncate">Open Shopping Agent</span>
        </div>
        <div className="flex items-center gap-2 shrink-0">
          {health?.is_demo_data && (
            <span className="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-amber-500/15 text-amber-300 border border-amber-500/30">
              DEMO DATA
            </span>
          )}
          <button
            type="button"
            onClick={toggleTheme}
            className="p-1.5 rounded-lg bg-[var(--bg-elevated)] border border-[var(--border-subtle)]"
            aria-label="Toggle color theme"
          >
            {theme === 'dark' ? <Sun className="w-4 h-4 text-amber-300" /> : <Moon className="w-4 h-4" />}
          </button>
        </div>
      </header>

      {/* Mobile Drawer */}
      {mobileMenuOpen && (
        <div className="lg:hidden fixed inset-0 z-50 flex">
          <div className="fixed inset-0 bg-black/70" onClick={() => setMobileMenuOpen(false)} />
          <div className="relative w-72 max-w-[85vw] bg-[var(--bg-surface)] border-r border-[var(--border-subtle)] h-full z-10">
            {renderSidebarContent()}
          </div>
        </div>
      )}

      {/* Main Content */}
      <main className="flex-1 min-w-0 flex flex-col">
        <div className="flex-1 p-4 sm:p-6 max-w-[1440px] w-full mx-auto">
          {activeTab === 'simulator' && (
            <StorefrontSimulator
              brandName={brandName}
              onDataChanged={refreshHealth}
              onJumpToApprovals={() => setActiveTab('approvals')}
            />
          )}
          {activeTab === 'inbox' && <OmnichannelInbox onDataChanged={refreshHealth} />}
          {activeTab === 'catalog' && <CatalogView onDataChanged={refreshHealth} />}
          {activeTab === 'shoppers' && <ShoppersView onDataChanged={refreshHealth} />}
          {activeTab === 'approvals' && <ApprovalsView onDataChanged={refreshHealth} />}
          {activeTab === 'protocols' && <ProtocolsView />}
          {activeTab === 'analytics' && <AnalyticsView />}
          {activeTab === 'settings' && <SettingsView onDataChanged={refreshHealth} />}
        </div>

        <footer className="border-t border-[var(--border-subtle)] px-6 py-3 text-xs text-[var(--text-muted)] flex flex-col sm:flex-row items-center justify-between gap-2">
          <span>Open Shopping Agent · Free Self-Hosted AI Shopping Agent (MIT)</span>
          <a
            href="https://ai-commerce-community.up.railway.app"
            target="_blank"
            rel="noreferrer"
            className="text-emerald-400 hover:underline font-medium flex items-center gap-1"
          >
            Built for the AI Commerce Community <ExternalLink className="w-3 h-3" />
          </a>
        </footer>
      </main>
    </div>
  );
}
