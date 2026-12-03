/**
 * Pure UI-derived calculations. Any value shown in the UI using these helpers
 * MUST carry a "derived in UI" tooltip and is unit-tested in derived.test.ts.
 */

export function computeCalibrationGap(empirical: number, nominal: number): number {
  return empirical - nominal;
}

export function computeWidthInflationFactor(afterMpiw: number, beforeMpiw: number): number | null {
  if (!Number.isFinite(beforeMpiw) || beforeMpiw <= 0) return null;
  return afterMpiw / beforeMpiw;
}

export function summarizeCounts<T extends string>(items: readonly T[]): Record<string, number> {
  const counts: Record<string, number> = {};
  for (const item of items) {
    counts[item] = (counts[item] ?? 0) + 1;
  }
  return counts;
}
