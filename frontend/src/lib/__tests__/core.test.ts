import { describe, expect, it } from 'vitest';
import { toShareableCsv } from '../../lib/csv';
import {
  computeCalibrationGap,
  computeWidthInflationFactor,
  summarizeCounts,
} from '../../lib/derived';
import { formatCI, formatCycles, formatNumber, formatPercent, signToWords } from '../../lib/format';
import { classifyHealth } from '../../lib/health';

describe('format helpers', () => {
  it('uses true minus sign for negatives and formats cycles + CIs', () => {
    expect(formatNumber(-6.84, 1)).toBe('\u22126.8');
    expect(formatCycles(18.42, 1)).toBe('18.4 cycles');
    expect(formatCI(12.54, 17.12, 2)).toBe('[12.54, 17.12]');
    expect(formatPercent(0.891, 1)).toBe('89.1%');
  });

  it('translates occlusion delta sign to plain words', () => {
    expect(signToWords(-6.85).text).toBe('pushing RUL up by 6.9 cycles');
    expect(signToWords(4.16).text).toBe('pushing RUL down by 4.2 cycles');
    expect(signToWords(0.01).direction).toBe('neutral');
  });
});

describe('health boundaries (Section 3.1)', () => {
  it('assigns 30 and 100 to Warning cleanly', () => {
    expect(classifyHealth(29.9)).toBe('Critical');
    expect(classifyHealth(30)).toBe('Warning');
    expect(classifyHealth(65)).toBe('Warning');
    expect(classifyHealth(100)).toBe('Warning');
    expect(classifyHealth(100.1)).toBe('Healthy');
  });
});

describe('shareable CSV export (Hard Rule 9)', () => {
  it('excludes local_only rows and embeds source file header', () => {
    const rows = [
      { chunk_id: 'c1', text: 'Shared chunk, with comma', local_only: false },
      { chunk_id: 'c2', text: 'Local PHM08 copyrighted text', local_only: true },
      { chunk_id: 'c3', text: 'Another shared chunk', local_only: false },
    ];
    const res = toShareableCsv(
      rows,
      [
        { key: 'chunk_id', header: 'chunk_id' },
        { key: 'text', header: 'text' },
      ],
      'data/knowledge_base/processed/chunks.jsonl',
    );
    expect(res.includedCount).toBe(2);
    expect(res.excludedLocalCount).toBe(1);
    expect(res.csv).toContain('# source_file: data/knowledge_base/processed/chunks.jsonl');
    expect(res.csv).toContain('"Shared chunk, with comma"');
    expect(res.csv).not.toContain('Local PHM08');
  });
});

describe('UI-derived helpers', () => {
  it('computes calibration gap, width factor, and status counts', () => {
    expect(computeCalibrationGap(0.85, 0.9)).toBeCloseTo(-0.05, 5);
    expect(computeWidthInflationFactor(42, 21)).toBeCloseTo(2, 5);
    expect(computeWidthInflationFactor(42, 0)).toBeNull();
    expect(summarizeCounts(['ok', 'ok', 'insufficient_evidence'])).toEqual({
      ok: 2,
      insufficient_evidence: 1,
    });
  });
});
