const TRUE_MINUS = '\u2212';

function withTrueMinus(formatted: string): string {
  return formatted.replace(/^-/, TRUE_MINUS);
}

export function formatNumber(value: number | null | undefined, digits = 2): string {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return '—';
  }
  const fixed = new Intl.NumberFormat('en-US', {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
    useGrouping: digits === 0,
  }).format(value);
  return withTrueMinus(fixed);
}

export function formatCycles(value: number | null | undefined, digits = 1): string {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return '—';
  }
  return `${formatNumber(value, digits)} cycles`;
}

export function formatCI(lo: number, hi: number, digits = 2): string {
  return `[${formatNumber(lo, digits)}, ${formatNumber(hi, digits)}]`;
}

export function formatPercent(proportion: number | null | undefined, digits = 1): string {
  if (proportion === null || proportion === undefined || Number.isNaN(proportion)) {
    return '—';
  }
  return `${formatNumber(proportion * 100, digits)}%`;
}

/**
 * Attribution sign convention (Section 3.1):
 * delta = prediction_with_feature_replaced_by_mean - original_prediction.
 * A negative delta means removing that feature lowers RUL, i.e., the feature was pushing RUL UP.
 */
export function signToWords(deltaCycles: number): {
  direction: 'up' | 'down' | 'neutral';
  text: string;
} {
  if (Math.abs(deltaCycles) < 0.05) {
    return { direction: 'neutral', text: 'near-neutral effect (0.0 cycles)' };
  }
  const mag = formatNumber(Math.abs(deltaCycles), 1);
  if (deltaCycles < 0) {
    return { direction: 'up', text: `pushing RUL up by ${mag} cycles` };
  }
  return { direction: 'down', text: `pushing RUL down by ${mag} cycles` };
}
