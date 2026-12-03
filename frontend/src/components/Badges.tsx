import { AlertTriangle, CheckCircle2, HelpCircle, ShieldAlert, XCircle } from 'lucide-react';
import { Badge, InfoTooltip } from '../design/primitives';
import { formatCI, formatNumber } from '../lib/format';
import { classifyHealth, type HealthState } from '../lib/health';

export function HealthBadge({ state, rul }: { state?: string; rul?: number }) {
  const resolved: HealthState =
    state === 'Healthy' || state === 'Warning' || state === 'Critical'
      ? state
      : classifyHealth(rul ?? 0);

  if (resolved === 'Healthy') {
    return (
      <Badge tone="ok" aria-label="Health status: Healthy (RUL above 100 cycles)">
        <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
        <span>Healthy</span>
      </Badge>
    );
  }
  if (resolved === 'Warning') {
    return (
      <Badge tone="warn" aria-label="Health status: Warning (30 to 100 cycles)">
        <AlertTriangle className="h-3.5 w-3.5" aria-hidden="true" />
        <span>Warning</span>
      </Badge>
    );
  }
  return (
    <Badge tone="crit" aria-label="Health status: Critical (below 30 cycles)">
      <XCircle className="h-3.5 w-3.5" aria-hidden="true" />
      <span>Critical</span>
    </Badge>
  );
}

export function StatusChip({ status }: { status: string }) {
  if (status === 'ok') {
    return (
      <Badge tone="ok">
        <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
        <span>ok</span>
      </Badge>
    );
  }
  if (status === 'insufficient_evidence') {
    return (
      <Badge tone="warn">
        <HelpCircle className="h-3.5 w-3.5" aria-hidden="true" />
        <span>insufficient_evidence</span>
      </Badge>
    );
  }
  return (
    <Badge tone="crit">
      <ShieldAlert className="h-3.5 w-3.5" aria-hidden="true" />
      <span>{status}</span>
    </Badge>
  );
}

/**
 * Hard Rule 6: Always show an interval next to any predicted RUL.
 * Renders "18.4 cycles (90% interval 12.1 to 25.0)".
 */
export function IntervalValue({
  pred,
  lo,
  hi,
  level = 0.9,
  digits = 1,
}: {
  pred: number;
  lo: number;
  hi: number;
  level?: number;
  digits?: number;
}) {
  const pct = Math.round(level * 100);
  return (
    <span className="font-mono tabular-nums">
      <strong className="font-semibold text-[var(--text-primary)]">
        {formatNumber(pred, digits)} cycles
      </strong>{' '}
      <span className="text-xs text-[var(--text-muted)]">
        ({pct}% interval {formatNumber(lo, digits)} to {formatNumber(hi, digits)})
      </span>
    </span>
  );
}

export function ValueWithCI({
  value,
  lo,
  hi,
  digits = 2,
  unit = '',
  nLabel,
}: {
  value: number;
  lo: number;
  hi: number;
  digits?: number;
  unit?: string;
  nLabel?: string;
}) {
  return (
    <span className="font-mono tabular-nums">
      <span>
        {formatNumber(value, digits)}
        {unit ? ` ${unit}` : ''}
      </span>{' '}
      <span className="text-xs text-[var(--text-muted)]">{formatCI(lo, hi, digits)}</span>
      {nLabel ? <span className="ml-1 text-xs text-[var(--text-muted)]">({nLabel})</span> : null}
    </span>
  );
}

export function DerivedBadge({ explanation }: { explanation: string }) {
  return (
    <InfoTooltip label={`Derived in UI: ${explanation}`}>
      <span className="ml-1 inline-flex cursor-help items-center rounded border border-[var(--info-border)] bg-[var(--info-bg)] px-1.5 py-0 text-[10px] font-medium text-[var(--info-text)]">
        derived in UI
      </span>
    </InfoTooltip>
  );
}
