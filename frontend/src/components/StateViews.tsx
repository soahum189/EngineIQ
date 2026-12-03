import { AlertCircle, RefreshCw, Terminal } from 'lucide-react';
import { Button, Card, Skeleton } from '../design/primitives';
import { ApiError } from '../api/client';

export function LoadingState({ label = 'Loading results...' }: { label?: string }) {
  return (
    <div aria-busy="true" aria-label={label} className="space-y-4">
      <Skeleton className="h-16 w-full" />
      <div className="grid gap-4 md:grid-cols-2">
        <Skeleton className="h-64 w-full" />
        <Skeleton className="h-64 w-full" />
      </div>
    </div>
  );
}

export function ErrorState({
  error,
  endpoint,
  onRetry,
}: {
  error: unknown;
  endpoint?: string;
  onRetry?: () => void;
}) {
  const apiErr = error instanceof ApiError ? error : null;
  const msg = apiErr?.detail ?? (error instanceof Error ? error.message : 'Unexpected API error');
  const ep = apiErr?.endpoint ?? endpoint ?? '/v1/...';
  return (
    <Card className="border-[var(--crit-border)] bg-[var(--crit-bg)] text-[var(--crit-text)]">
      <div className="flex items-start justify-between gap-4">
        <div className="flex items-start gap-2.5">
          <AlertCircle className="mt-0.5 h-5 w-5 shrink-0" aria-hidden="true" />
          <div>
            <h3 className="text-sm font-semibold">Failed to load data from {ep}</h3>
            <p className="mt-1 text-xs">{msg}</p>
          </div>
        </div>
        {onRetry ? (
          <Button size="sm" onClick={onRetry}>
            <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
            Retry
          </Button>
        ) : null}
      </div>
    </Card>
  );
}

export function EmptyState({
  title,
  command,
  detail,
}: {
  title: string;
  command: string;
  detail?: string;
}) {
  return (
    <Card className="border-dashed text-center">
      <p className="text-sm font-medium text-[var(--text-primary)]">{title}</p>
      {detail ? <p className="mt-1 text-xs text-[var(--text-muted)]">{detail}</p> : null}
      <div className="mt-3 inline-flex items-center gap-2 rounded bg-[var(--bg-subtle)] px-3 py-1.5 font-mono text-xs text-[var(--text-secondary)]">
        <Terminal className="h-3.5 w-3.5" aria-hidden="true" />
        <span>{command}</span>
      </div>
    </Card>
  );
}
