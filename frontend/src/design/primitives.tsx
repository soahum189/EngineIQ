import React from 'react';
import * as Tooltip from '@radix-ui/react-tooltip';

export function Card({
  children,
  className = '',
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <section
      className={`rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-4 shadow-sm ${className}`}
    >
      {children}
    </section>
  );
}

export function Button({
  children,
  variant = 'secondary',
  size = 'md',
  className = '',
  ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: 'primary' | 'secondary' | 'ghost' | 'danger';
  size?: 'sm' | 'md';
}) {
  const base =
    'inline-flex items-center justify-center gap-1.5 rounded-md font-medium transition-colors disabled:opacity-50 disabled:cursor-not-allowed';
  const sz = size === 'sm' ? 'px-2.5 py-1 text-xs' : 'px-3.5 py-1.5 text-sm';
  const v =
    variant === 'primary'
      ? 'bg-[var(--accent)] text-[var(--accent-contrast)] hover:opacity-90'
      : variant === 'danger'
        ? 'border border-[var(--crit-border)] bg-[var(--crit-bg)] text-[var(--crit-text)] hover:opacity-90'
        : variant === 'ghost'
          ? 'text-[var(--text-secondary)] hover:bg-[var(--bg-subtle)]'
          : 'border border-[var(--border-strong)] bg-[var(--bg-surface)] text-[var(--text-primary)] hover:bg-[var(--bg-subtle)]';
  return (
    <button className={`${base} ${sz} ${v} ${className}`} {...props}>
      {children}
    </button>
  );
}

export function Badge({
  children,
  tone = 'neutral',
  className = '',
}: {
  children: React.ReactNode;
  tone?: 'neutral' | 'ok' | 'warn' | 'crit' | 'info';
  className?: string;
}) {
  const map: Record<string, string> = {
    neutral: 'border-[var(--border-strong)] bg-[var(--bg-subtle)] text-[var(--text-secondary)]',
    ok: 'border-[var(--ok-border)] bg-[var(--ok-bg)] text-[var(--ok-text)]',
    warn: 'border-[var(--warn-border)] bg-[var(--warn-bg)] text-[var(--warn-text)]',
    crit: 'border-[var(--crit-border)] bg-[var(--crit-bg)] text-[var(--crit-text)]',
    info: 'border-[var(--info-border)] bg-[var(--info-bg)] text-[var(--info-text)]',
  };
  return (
    <span
      className={`inline-flex items-center gap-1 rounded border px-2 py-0.5 text-xs font-medium ${map[tone]} ${className}`}
    >
      {children}
    </span>
  );
}

export function Skeleton({ className = 'h-6 w-full' }: { className?: string }) {
  return (
    <div
      aria-hidden="true"
      className={`animate-pulse rounded bg-[var(--bg-subtle)] ${className}`}
    />
  );
}

export function InfoTooltip({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <Tooltip.Provider delayDuration={200}>
      <Tooltip.Root>
        <Tooltip.Trigger asChild>{children}</Tooltip.Trigger>
        <Tooltip.Portal>
          <Tooltip.Content
            sideOffset={5}
            className="z-50 max-w-xs rounded-md border border-[var(--border-strong)] bg-[var(--bg-surface)] px-3 py-2 text-xs text-[var(--text-primary)] shadow-lg"
          >
            {label}
            <Tooltip.Arrow className="fill-[var(--border-strong)]" />
          </Tooltip.Content>
        </Tooltip.Portal>
      </Tooltip.Root>
    </Tooltip.Provider>
  );
}
