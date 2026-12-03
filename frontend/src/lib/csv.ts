export interface CsvColumn<T> {
  key: keyof T | string;
  header: string;
  accessor?: (row: T) => string | number | boolean | null | undefined;
}

function escapeCell(raw: string | number | boolean | null | undefined): string {
  if (raw === null || raw === undefined) return '';
  const str = String(raw);
  if (/[",\r\n]/.test(str)) {
    return `"${str.replace(/"/g, '""')}"`;
  }
  return str;
}

/**
 * Serialize rows to CSV, ALWAYS filtering out any row marked local_only === true
 * and embedding the exact repository source path as a leading comment line.
 */
export function toShareableCsv<T extends { local_only?: boolean | null }>(
  rows: readonly T[],
  columns: readonly CsvColumn<T>[],
  sourceFile: string,
): { csv: string; excludedLocalCount: number; includedCount: number } {
  let excludedLocalCount = 0;
  const shareable = rows.filter((row) => {
    if (row.local_only === true) {
      excludedLocalCount += 1;
      return false;
    }
    return true;
  });

  const lines: string[] = [
    `# source_file: ${sourceFile} (local-only chunks excluded: ${excludedLocalCount})`,
    columns.map((c) => escapeCell(c.header)).join(','),
  ];

  for (const row of shareable) {
    const vals = columns.map((c) => {
      if (c.accessor) return escapeCell(c.accessor(row));
      const rec = row as Record<string, unknown>;
      const v = rec[String(c.key)];
      return escapeCell(
        typeof v === 'string' || typeof v === 'number' || typeof v === 'boolean' ? v : '',
      );
    });
    lines.push(vals.join(','));
  }

  return {
    csv: `${lines.join('\r\n')}\r\n`,
    excludedLocalCount,
    includedCount: shareable.length,
  };
}
