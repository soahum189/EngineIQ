import { useMemo } from 'react';
import type * as echarts from 'echarts';
import { BaseChart, type TableFallback } from './BaseChart';
import { getModelColor, getModelLabel } from '../design/theme';
import { useTheme } from '../design/ThemeContext';
import { formatNumber } from '../lib/format';

export function ScatterPlot({
  title,
  points,
  xAxisLabel,
  yAxisLabel,
  model,
  showDiagonal = false,
  showZeroLine = false,
  sourceFile,
  caveat,
  n,
}: {
  title: string;
  points: { x: number; y: number; label?: string }[];
  xAxisLabel: string;
  yAxisLabel: string;
  model: string;
  showDiagonal?: boolean;
  showZeroLine?: boolean;
  sourceFile: string;
  caveat: string;
  n?: string;
}) {
  const { theme } = useTheme();

  const option = useMemo<echarts.EChartsOption>(() => {
    const color = getModelColor(model, theme);
    const xs = points.map((p) => p.x);
    const maxX = Math.max(...xs, 150);
    const minX = Math.min(...xs, 0);
    const extraSeries: echarts.SeriesOption[] = [];
    if (showDiagonal) {
      extraSeries.push({
        name: 'y = x',
        type: 'line',
        symbol: 'none',
        lineStyle: { type: 'dashed', color: '#94a3b8', width: 1.5 },
        data: [
          [minX, minX],
          [maxX, maxX],
        ],
      });
    }
    if (showZeroLine) {
      extraSeries.push({
        name: 'error = 0',
        type: 'line',
        symbol: 'none',
        lineStyle: { type: 'dashed', color: '#94a3b8', width: 1.5 },
        data: [
          [minX, 0],
          [maxX, 0],
        ],
      });
    }
    return {
      tooltip: {
        trigger: 'item',
        formatter: (param: unknown) => {
          const p = param as { dataIndex?: number };
          const item = p.dataIndex !== undefined ? points[p.dataIndex] : undefined;
          if (!item) return '';
          return `${item.label ?? ''} (${formatNumber(item.x, 1)}, ${formatNumber(item.y, 1)})`;
        },
      },
      grid: { left: 58, right: 24, top: 34, bottom: 52 },
      xAxis: { type: 'value', name: xAxisLabel, nameLocation: 'middle', nameGap: 28 },
      yAxis: { type: 'value', name: yAxisLabel },
      series: [
        {
          name: getModelLabel(model),
          type: 'scatter',
          symbolSize: 6,
          itemStyle: { color, opacity: 0.72 },
          data: points.map((p) => [p.x, p.y]),
        },
        ...extraSeries,
      ],
    };
  }, [points, model, theme, xAxisLabel, yAxisLabel, showDiagonal, showZeroLine]);

  const tableFallback: TableFallback = {
    headers: [xAxisLabel, yAxisLabel, 'Label'],
    rows: points
      .slice(0, 120)
      .map((p) => [formatNumber(p.x, 2), formatNumber(p.y, 2), p.label ?? '']),
  };

  return (
    <BaseChart
      option={option}
      height={340}
      ariaLabel={title}
      title={title}
      sourceFile={sourceFile}
      caveat={caveat}
      n={n}
      tableFallback={tableFallback}
      exportBasename="scatter_plot"
    />
  );
}

export function HistogramChart({
  title,
  values,
  binCount = 20,
  xAxisLabel,
  model,
  sourceFile,
  caveat,
  n,
}: {
  title: string;
  values: number[];
  binCount?: number;
  xAxisLabel: string;
  model: string;
  sourceFile: string;
  caveat: string;
  n?: string;
}) {
  const { theme } = useTheme();
  const { labels, counts } = useMemo(() => {
    if (!values.length) return { labels: [], counts: [] };
    const min = Math.min(...values);
    const max = Math.max(...values);
    const span = max - min || 1;
    const step = span / binCount;
    const cts = new Array<number>(binCount).fill(0);
    for (const v of values) {
      const b = Math.min(binCount - 1, Math.max(0, Math.floor((v - min) / step)));
      cts[b] = (cts[b] ?? 0) + 1;
    }
    const lbls = cts.map((_, i) => formatNumber(min + (i + 0.5) * step, 1));
    return { labels: lbls, counts: cts };
  }, [values, binCount]);

  const option = useMemo<echarts.EChartsOption>(
    () => ({
      tooltip: { trigger: 'axis' },
      grid: { left: 52, right: 20, top: 24, bottom: 52 },
      xAxis: {
        type: 'category',
        data: labels,
        name: xAxisLabel,
        nameLocation: 'middle',
        nameGap: 32,
      },
      yAxis: { type: 'value', name: 'Count' },
      series: [
        {
          type: 'bar',
          data: counts,
          itemStyle: { color: getModelColor(model, theme) },
        },
      ],
    }),
    [labels, counts, xAxisLabel, model, theme],
  );

  const tableFallback: TableFallback = {
    headers: ['Bin center', 'Count'],
    rows: labels.map((l, i) => [l, counts[i] ?? 0]),
  };

  return (
    <BaseChart
      option={option}
      height={320}
      ariaLabel={title}
      title={title}
      sourceFile={sourceFile}
      caveat={caveat}
      n={n}
      tableFallback={tableFallback}
      exportBasename="histogram_chart"
    />
  );
}

export function GroupedBarsChart({
  title,
  categories,
  series,
  yAxisLabel,
  sourceFile,
  caveat,
  n,
  horizontal = false,
}: {
  title: string;
  categories: string[];
  series: { name: string; model?: string; color?: string; values: number[] }[];
  yAxisLabel: string;
  sourceFile: string;
  caveat: string;
  n?: string;
  horizontal?: boolean;
}) {
  const { theme } = useTheme();
  const option = useMemo<echarts.EChartsOption>(() => {
    const catAxis = {
      type: 'category' as const,
      data: categories,
      axisLabel: { rotate: horizontal ? 0 : 20 },
    };
    const valAxis = { type: 'value' as const, name: yAxisLabel };
    return {
      tooltip: { trigger: 'axis' },
      legend: { bottom: 0, type: 'scroll' },
      grid: { left: horizontal ? 130 : 56, right: 20, top: 24, bottom: 60 },
      xAxis: horizontal ? valAxis : catAxis,
      yAxis: horizontal ? { ...catAxis, inverse: true } : valAxis,
      series: series.map((s) => ({
        name: s.name,
        type: 'bar',
        itemStyle: {
          color: s.color ?? (s.model ? getModelColor(s.model, theme) : undefined),
        },
        data: s.values,
      })),
    };
  }, [categories, series, yAxisLabel, theme, horizontal]);

  const tableFallback: TableFallback = {
    headers: ['Category', ...series.map((s) => s.name)],
    rows: categories.map((cat, idx) => [cat, ...series.map((s) => formatNumber(s.values[idx], 3))]),
  };

  return (
    <BaseChart
      option={option}
      height={340}
      ariaLabel={title}
      title={title}
      sourceFile={sourceFile}
      caveat={caveat}
      n={n}
      tableFallback={tableFallback}
      exportBasename="grouped_bars"
    />
  );
}

export function DivergingBarsChart({
  title,
  items,
  xAxisLabel,
  sourceFile,
  caveat,
  n,
}: {
  title: string;
  items: { label: string; value: number; note?: string }[];
  xAxisLabel: string;
  sourceFile: string;
  caveat: string;
  n?: string;
}) {
  const option = useMemo<echarts.EChartsOption>(
    () => ({
      tooltip: {
        trigger: 'axis',
        formatter: (params: unknown) => {
          const arr = Array.isArray(params) ? params : [params];
          const first = arr[0] as { dataIndex?: number };
          const item = first?.dataIndex !== undefined ? items[first.dataIndex] : undefined;
          if (!item) return '';
          return `${item.label}: ${formatNumber(item.value, 2)}<br/>${item.note ?? ''}`;
        },
      },
      grid: { left: 100, right: 28, top: 20, bottom: 48 },
      xAxis: { type: 'value', name: xAxisLabel, nameLocation: 'middle', nameGap: 28 },
      yAxis: { type: 'category', data: items.map((i) => i.label), inverse: true },
      series: [
        {
          type: 'bar',
          data: items.map((i) => ({
            value: Number(i.value.toFixed(2)),
            itemStyle: { color: i.value < 0 ? '#0072B2' : '#D55E00' },
          })),
        },
      ],
    }),
    [items, xAxisLabel],
  );

  const tableFallback: TableFallback = {
    headers: ['Feature', 'Delta (cycles)', 'Meaning'],
    rows: items.map((i) => [i.label, formatNumber(i.value, 2), i.note ?? '']),
  };

  return (
    <BaseChart
      option={option}
      height={Math.max(320, items.length * 28 + 80)}
      ariaLabel={title}
      title={title}
      sourceFile={sourceFile}
      caveat={caveat}
      n={n}
      tableFallback={tableFallback}
      exportBasename="diverging_bars"
    />
  );
}

export function IntervalFanChart({
  title,
  points,
  model,
  sourceFile,
  caveat,
  n,
}: {
  title: string;
  points: {
    xLabel: number;
    yTrue: number;
    center: number;
    lo80: number;
    hi80: number;
    lo90: number;
    hi90: number;
    lo95: number;
    hi95: number;
  }[];
  model: string;
  sourceFile: string;
  caveat: string;
  n?: string;
}) {
  const { theme } = useTheme();
  const option = useMemo<echarts.EChartsOption>(() => {
    const color = getModelColor(model, theme);
    const xs = points.map((p) => p.xLabel);
    const bandSeries = (
      name: string,
      loKey: 'lo95' | 'lo90' | 'lo80',
      hiKey: 'hi95' | 'hi90' | 'hi80',
      opacity: number,
    ): echarts.SeriesOption[] => [
      {
        name: `${name} lo`,
        type: 'line',
        stack: name,
        symbol: 'none',
        lineStyle: { opacity: 0 },
        tooltip: { show: false },
        data: points.map((p) => Number(p[loKey].toFixed(2))),
      },
      {
        name,
        type: 'line',
        stack: name,
        symbol: 'none',
        lineStyle: { opacity: 0 },
        areaStyle: { color, opacity },
        data: points.map((p) => Number(Math.max(0, p[hiKey] - p[loKey]).toFixed(2))),
      },
    ];
    return {
      tooltip: { trigger: 'axis' },
      legend: {
        data: ['95% band', '90% band', '80% band', 'Center prediction', 'True RUL'],
        bottom: 0,
      },
      grid: { left: 56, right: 20, top: 34, bottom: 72 },
      xAxis: { type: 'category', data: xs, name: 'End cycle', nameLocation: 'middle', nameGap: 28 },
      yAxis: { type: 'value', name: 'RUL (cycles)' },
      series: [
        ...bandSeries('95% band', 'lo95', 'hi95', 0.12),
        ...bandSeries('90% band', 'lo90', 'hi90', 0.18),
        ...bandSeries('80% band', 'lo80', 'hi80', 0.25),
        {
          name: 'Center prediction',
          type: 'line',
          symbol: 'none',
          lineStyle: { color, width: 2.2 },
          itemStyle: { color },
          data: points.map((p) => Number(p.center.toFixed(2))),
        },
        {
          name: 'True RUL',
          type: 'line',
          symbol: 'none',
          lineStyle: { color: theme === 'dark' ? '#f8fafc' : '#0f172a', width: 2, type: 'dashed' },
          data: points.map((p) => Number(p.yTrue.toFixed(2))),
        },
      ],
    };
  }, [points, model, theme]);

  const tableFallback: TableFallback = {
    headers: ['Cycle', 'True RUL', 'Pred Center', '90% Lo', '90% Hi', '95% Lo', '95% Hi'],
    rows: points
      .slice(0, 120)
      .map((p) => [
        p.xLabel,
        formatNumber(p.yTrue, 1),
        formatNumber(p.center, 1),
        formatNumber(p.lo90, 1),
        formatNumber(p.hi90, 1),
        formatNumber(p.lo95, 1),
        formatNumber(p.hi95, 1),
      ]),
  };

  return (
    <BaseChart
      option={option}
      height={360}
      ariaLabel={title}
      title={title}
      sourceFile={sourceFile}
      caveat={caveat}
      n={n}
      tableFallback={tableFallback}
      exportBasename="interval_fan"
    />
  );
}
