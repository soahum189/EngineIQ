import { useEffect, useMemo, useRef, useState } from 'react';
import * as echarts from 'echarts';
import { Download, Table2 } from 'lucide-react';
import { useTheme } from '../design/ThemeContext';
import { Button } from '../design/primitives';
import { downloadDataUrl } from '../lib/download';
import { SourceCaption } from '../components/SourceCaption';

export interface TableFallback {
  headers: string[];
  rows: (string | number)[][];
}

export function BaseChart({
  option,
  height = 340,
  ariaLabel,
  title,
  sourceFile,
  caveat,
  n,
  tableFallback,
  exportBasename = 'engineiq_chart',
}: {
  option: echarts.EChartsOption;
  height?: number;
  ariaLabel: string;
  title: string;
  sourceFile: string;
  caveat: string;
  n?: string;
  tableFallback: TableFallback;
  exportBasename?: string;
}) {
  const { theme } = useTheme();
  const containerRef = useRef<HTMLDivElement | null>(null);
  const instanceRef = useRef<echarts.ECharts | null>(null);
  const [showTable, setShowTable] = useState(false);

  const themedOption = useMemo<echarts.EChartsOption>(
    () => ({
      backgroundColor: 'transparent',
      textStyle: {
        fontFamily: 'Inter, system-ui, sans-serif',
        color: theme === 'dark' ? '#e2e8f0' : '#0f172a',
      },
      ...option,
    }),
    [option, theme],
  );

  useEffect(() => {
    if (showTable || !containerRef.current) return;
    const el = containerRef.current;
    const isJsdom = typeof navigator !== 'undefined' && /jsdom/i.test(navigator.userAgent);
    const inst = echarts.init(el, theme === 'dark' ? 'dark' : undefined, {
      renderer: isJsdom ? 'svg' : 'canvas',
    });
    instanceRef.current = inst;
    inst.setOption(themedOption);

    const observer = new ResizeObserver(() => {
      inst.resize();
    });
    observer.observe(el);

    return () => {
      observer.disconnect();
      inst.dispose();
      instanceRef.current = null;
    };
  }, [themedOption, theme, showTable]);

  const handleExportPng = () => {
    const inst = instanceRef.current;
    if (!inst) return;
    const url = inst.getDataURL({
      type: 'png',
      pixelRatio: 2,
      backgroundColor: theme === 'dark' ? '#0b111a' : '#ffffff',
    });
    downloadDataUrl(url, `${exportBasename}.png`);
  };

  return (
    <figure className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-3">
      <div className="mb-2 flex flex-wrap items-center justify-between gap-2 no-print">
        <span className="text-sm font-semibold text-[var(--text-primary)]">{title}</span>
        <div className="flex items-center gap-1.5">
          {!showTable ? (
            <Button size="sm" variant="ghost" onClick={handleExportPng} title="Export chart as PNG">
              <Download className="h-3.5 w-3.5" aria-hidden="true" />
              PNG
            </Button>
          ) : null}
          <Button
            size="sm"
            variant="secondary"
            onClick={() => setShowTable((prev) => !prev)}
            aria-pressed={showTable}
          >
            <Table2 className="h-3.5 w-3.5" aria-hidden="true" />
            {showTable ? 'View as chart' : 'View as table'}
          </Button>
        </div>
      </div>

      {showTable ? (
        <div
          key="chart-table"
          tabIndex={0}
          role="region"
          aria-label={`${title} data table`}
          className="max-h-96 overflow-auto rounded border border-[var(--border-subtle)]"
        >
          <table className="w-full border-collapse text-left text-xs tabular-nums">
            <thead className="sticky top-0 bg-[var(--bg-subtle)] text-[var(--text-secondary)]">
              <tr>
                {tableFallback.headers.map((h) => (
                  <th
                    key={h}
                    className="border-b border-[var(--border-subtle)] px-2.5 py-2 font-semibold"
                  >
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {tableFallback.rows.map((r, i) => (
                <tr key={i} className="border-b border-[var(--border-subtle)] last:border-b-0">
                  {r.map((cell, j) => (
                    <td key={j} className="px-2.5 py-1.5 font-mono text-[var(--text-primary)]">
                      {cell}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <div
          key="chart-canvas"
          style={{ minHeight: `${Math.max(320, height)}px`, height: `${height}px`, width: '100%' }}
        >
          <div
            ref={containerRef}
            role="img"
            aria-label={ariaLabel}
            style={{ height: '100%', width: '100%' }}
          />
        </div>
      )}

      <SourceCaption title={title} sourceFile={sourceFile} caveat={caveat} n={n} />
    </figure>
  );
}
