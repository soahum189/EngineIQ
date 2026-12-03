import React, { useEffect, useState } from 'react';
import { NavLink, useNavigate, useSearchParams } from 'react-router-dom';
import * as Dialog from '@radix-ui/react-dialog';
import {
  Activity,
  BarChart3,
  BookOpen,
  CheckCircle2,
  ClipboardCheck,
  Database,
  Download,
  FileSearch,
  GitBranch,
  Layers,
  Menu,
  Moon,
  Presentation,
  Printer,
  Search,
  ShieldCheck,
  Sparkles,
  Sun,
  Terminal,
  WifiOff,
} from 'lucide-react';
import { useHealth, useMeta } from '../api/hooks';
import { useTheme } from '../design/ThemeContext';
import { Button } from '../design/primitives';
import { GlossaryDrawer } from './GlossaryDrawer';
import { NOTICE_B_TEXT, NoticeBar } from './Notices';

export interface NavItem {
  to: string;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
}

export const NAV_ITEMS: NavItem[] = [
  { to: '/', label: 'Overview', icon: Layers },
  { to: '/accuracy', label: 'Accuracy (Axis 1)', icon: BarChart3 },
  { to: '/uncertainty', label: 'Uncertainty (Axis 2)', icon: Activity },
  { to: '/attribution', label: 'Attribution', icon: GitBranch },
  { to: '/retrieval', label: 'Retrieval & KB', icon: Database },
  { to: '/explanations', label: 'Explanations', icon: Sparkles },
  { to: '/explanations/spot-check', label: 'Spot-check', icon: ClipboardCheck },
  { to: '/relevance', label: 'Relevance (Axis 3)', icon: FileSearch },
  { to: '/training', label: 'Training & Repro', icon: CheckCircle2 },
  { to: '/export', label: 'Export & Data', icon: Download },
  { to: '/summary', label: 'Printable Summary', icon: Printer },
  { to: '/verification', label: 'Verification', icon: ShieldCheck },
  { to: '/present', label: 'Presenter Mode', icon: Presentation },
];

export function Shell({
  children,
  showNoticeB = false,
  showNoticeC = false,
}: {
  children: React.ReactNode;
  showNoticeB?: boolean;
  showNoticeC?: boolean;
}) {
  const { theme, toggleTheme } = useTheme();
  const health = useHealth();
  const meta = useMeta();
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [glossaryOpen, setGlossaryOpen] = useState(false);
  const [paletteOpen, setPaletteOpen] = useState(false);
  const [paletteQ, setPaletteQ] = useState('');

  const dataset = searchParams.get('dataset') === 'FD003' ? 'FD003' : 'FD001';

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        setPaletteOpen((v) => !v);
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);

  const setDataset = (ds: 'FD001' | 'FD003') => {
    const next = new URLSearchParams(searchParams);
    next.set('dataset', ds);
    setSearchParams(next);
  };

  const apiUp = health.data?.status === 'ok' && !health.isError;
  const fingerprint = meta.data?.data_fingerprint
    ? JSON.stringify(meta.data.data_fingerprint).slice(0, 72)
    : 'loading';

  const filteredNav = NAV_ITEMS.filter((it) =>
    it.label.toLowerCase().includes(paletteQ.trim().toLowerCase()),
  );

  return (
    <div className="flex min-h-screen flex-col bg-[var(--bg-canvas)] text-[var(--text-primary)]">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:left-2 focus:top-2 focus:z-50 focus:rounded focus:bg-[var(--accent)] focus:px-3 focus:py-2 focus:text-sm focus:text-[var(--accent-contrast)]"
      >
        Skip to main content
      </a>

      {/* Offline / API Down Banner */}
      {health.isError ? (
        <div
          role="alert"
          className="no-print flex flex-wrap items-center justify-between gap-2 border-b border-[var(--crit-border)] bg-[var(--crit-bg)] px-4 py-2 text-xs text-[var(--crit-text)]"
        >
          <span className="flex items-center gap-2 font-medium">
            <WifiOff className="h-4 w-4" aria-hidden="true" />
            API service unreachable — showing any cached data. Start the backend cleanly:
          </span>
          <code className="inline-flex items-center gap-1 rounded bg-black/10 px-2 py-0.5 font-mono">
            <Terminal className="h-3 w-3" aria-hidden="true" />
            python tasks.py serve
          </code>
        </div>
      ) : null}

      <header className="no-print sticky top-0 z-30 border-b border-[var(--border-subtle)] bg-[var(--bg-surface)] px-4 py-2.5">
        <div className="mx-auto flex max-w-[1440px] flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <Button
              size="sm"
              variant="ghost"
              aria-label="Toggle navigation sidebar"
              onClick={() => setSidebarOpen((v) => !v)}
            >
              <Menu className="h-4 w-4" aria-hidden="true" />
            </Button>
            <div>
              <span className="text-base font-bold tracking-tight text-[var(--text-primary)]">
                EngineIQ
              </span>
              <span className="ml-2 hidden text-xs text-[var(--text-muted)] sm:inline">
                Simulated C-MAPSS RUL Study (FD001 / FD003)
              </span>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {/* Dataset quick switch */}
            <div
              role="group"
              aria-label="Global dataset quick switch"
              className="inline-flex rounded-md border border-[var(--border-strong)] p-0.5 text-xs"
            >
              {(['FD001', 'FD003'] as const).map((ds) => (
                <button
                  key={ds}
                  type="button"
                  onClick={() => setDataset(ds)}
                  className={`rounded px-2.5 py-1 font-mono font-medium transition-colors ${
                    dataset === ds
                      ? 'bg-[var(--accent)] text-[var(--accent-contrast)]'
                      : 'text-[var(--text-secondary)] hover:bg-[var(--bg-subtle)]'
                  }`}
                >
                  {ds}
                </button>
              ))}
            </div>

            <Button
              size="sm"
              variant="secondary"
              onClick={() => setPaletteOpen(true)}
              title="Ctrl+K"
            >
              <Search className="h-3.5 w-3.5" aria-hidden="true" />
              <span className="hidden md:inline">Jump (Ctrl+K)</span>
            </Button>

            <Button size="sm" variant="secondary" onClick={() => setGlossaryOpen(true)}>
              <BookOpen className="h-3.5 w-3.5" aria-hidden="true" />
              <span className="hidden sm:inline">Glossary</span>
            </Button>

            <Button
              size="sm"
              variant="secondary"
              onClick={() => navigate('/summary')}
              title="Printable A4 summary"
            >
              <Printer className="h-3.5 w-3.5" aria-hidden="true" />
              <span className="hidden sm:inline">Print</span>
            </Button>

            <Button
              size="sm"
              variant="ghost"
              aria-label={`Switch to ${theme === 'light' ? 'dark' : 'light'} theme`}
              onClick={toggleTheme}
            >
              {theme === 'light' ? (
                <Moon className="h-4 w-4" aria-hidden="true" />
              ) : (
                <Sun className="h-4 w-4" aria-hidden="true" />
              )}
            </Button>

            <span
              className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 font-mono text-xs ${
                apiUp
                  ? 'border-[var(--ok-border)] bg-[var(--ok-bg)] text-[var(--ok-text)]'
                  : 'border-[var(--crit-border)] bg-[var(--crit-bg)] text-[var(--crit-text)]'
              }`}
              title="Polls /v1/health every 15s"
            >
              <span
                className={`h-2 w-2 rounded-full ${apiUp ? 'bg-emerald-500' : 'bg-red-500'}`}
                aria-hidden="true"
              />
              {apiUp ? 'API v0.4.0' : 'API offline'}
            </span>
          </div>
        </div>
      </header>

      <div className="mx-auto flex w-full max-w-[1440px] flex-1 gap-6 px-4 py-5">
        {sidebarOpen ? (
          <nav
            aria-label="Primary sections"
            className="no-print w-56 shrink-0 space-y-1 border-r border-[var(--border-subtle)] pr-4"
          >
            {NAV_ITEMS.map((item) => {
              const Icon = item.icon;
              return (
                <NavLink
                  key={item.to}
                  to={item.to === '/' ? '/' : `${item.to}?dataset=${dataset}`}
                  end={item.to === '/' || item.to === '/explanations'}
                  className={({ isActive }) =>
                    `flex items-center gap-2 rounded-md px-2.5 py-1.5 text-sm transition-colors ${
                      isActive
                        ? 'bg-[var(--accent-soft)] font-semibold text-[var(--accent)]'
                        : 'text-[var(--text-secondary)] hover:bg-[var(--bg-subtle)]'
                    }`
                  }
                >
                  <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                  <span className="truncate">{item.label}</span>
                </NavLink>
              );
            })}
          </nav>
        ) : null}

        <main id="main-content" className="min-w-0 flex-1 max-w-[1280px] space-y-5">
          <NoticeBar showNoticeB={showNoticeB} showNoticeC={showNoticeC} />
          {children}
        </main>
      </div>

      <footer className="border-t border-[var(--border-subtle)] bg-[var(--bg-surface)] px-4 py-3 text-xs text-[var(--text-muted)]">
        <div className="mx-auto flex max-w-[1280px] flex-wrap items-center justify-between gap-2">
          <span>
            EngineIQ · API v{meta.data?.api_version ?? '0.4.0'} · Simulated C-MAPSS prototype
          </span>
          <span data-footer-notice="B">{NOTICE_B_TEXT}</span>
          <code className="font-mono text-[11px]">
            git:{meta.data?.git_sha ?? 'local'} · fp:{fingerprint}…
          </code>
        </div>
      </footer>

      <GlossaryDrawer open={glossaryOpen} onOpenChange={setGlossaryOpen} />

      <Dialog.Root open={paletteOpen} onOpenChange={setPaletteOpen}>
        <Dialog.Portal>
          <Dialog.Overlay className="fixed inset-0 z-40 bg-black/40" />
          <Dialog.Content
            aria-describedby={undefined}
            className="fixed left-1/2 top-24 z-50 w-full max-w-md -translate-x-1/2 rounded-lg border border-[var(--border-strong)] bg-[var(--bg-surface)] p-4 shadow-2xl"
          >
            <Dialog.Title className="text-sm font-semibold">Quick Jump (Pages)</Dialog.Title>
            <input
              autoFocus
              value={paletteQ}
              onChange={(e) => setPaletteQ(e.target.value)}
              placeholder="Filter routes (accuracy, spot-check, relevance...)"
              className="mt-2 w-full rounded border border-[var(--border-strong)] bg-[var(--bg-canvas)] px-3 py-1.5 text-sm"
            />
            <ul className="mt-2 max-h-64 space-y-1 overflow-y-auto">
              {filteredNav.map((it) => (
                <li key={it.to}>
                  <button
                    type="button"
                    onClick={() => {
                      setPaletteOpen(false);
                      setPaletteQ('');
                      navigate(it.to);
                    }}
                    className="flex w-full items-center justify-between rounded px-2.5 py-1.5 text-left text-sm hover:bg-[var(--bg-subtle)]"
                  >
                    <span>{it.label}</span>
                    <span className="font-mono text-xs text-[var(--text-muted)]">{it.to}</span>
                  </button>
                </li>
              ))}
            </ul>
          </Dialog.Content>
        </Dialog.Portal>
      </Dialog.Root>
    </div>
  );
}
