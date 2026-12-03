import { useMemo } from 'react';
import type * as echarts from 'echarts';
import { BaseChart, type TableFallback } from './BaseChart';
import { getModelColor, getModelLabel } from '../design/theme';
import { useTheme } from '../design/ThemeContext';
import { formatNumber } from '../lib/format';

export interface ForestPoint {
  label: string;
  model: string;
  mean: number;
  lo: number;
  hi: number;
}

export function ForestPlot({
  title,
  points,
  xAxisLabel,
  sourceFile,
  caveat,
  n,
  exportBasename,
}: {
  title: string;
  points: ForestPoint[];
  xAxisLabel: string;
  sourceFile: string;
  caveat: string;
  n?: string;
  exportBasename?: string;
}) {
  const { theme } = useTheme();

  const option = useMemo<echarts.EChartsOption>(() => {
    const categories = points.map((p) => p.label);
    const data = points.map((p, idx) => [idx, p.mean, p.lo, p.hi]);
    return {
      tooltip: {
        trigger: 'axis',
        formatter: (params: unknown) => {
          const arr = Array.isArray(params) ? params : [params];
          const first = arr[0] as { dataIndex?: number };
          const p = first?.dataIndex !== undefined ? points[first.dataIndex] : undefined;
          if (!p) return '';
          return `${p.label}<br/>Mean: ${formatNumber(p.mean, 2)}<br/>95% CI: [${formatNumber(p.lo, 2)}, ${formatNumber(p.hi, 2)}]`;
        },
      },
      grid: { left: 150, right: 32, top: 24, bottom: 48 },
      xAxis: {
        type: 'value',
        name: xAxisLabel,
        nameLocation: 'middle',
        nameGap: 30,
        min: (value: { min: number }) => Math.floor((value.min - 0.5) * 10) / 10,
        max: (value: { max: number }) => Math.ceil((value.max + 0.5) * 10) / 10,
      },
      yAxis: {
        type: 'category',
        data: categories,
        inverse: true,
      },
      series: [
        {
          type: 'custom',
          encode: { x: [1, 2, 3], y: 0 },
          renderItem: (_params, api) => {
            const idx = api.value(0) as number;
            const mean = api.value(1) as number;
            const lo = api.value(2) as number;
            const hi = api.value(3) as number;
            const ptMean = api.coord([mean, idx]);
            const ptLo = api.coord([lo, idx]);
            const ptHi = api.coord([hi, idx]);
            const mx = ptMean[0] ?? 0;
            const my = ptMean[1] ?? 0;
            const lx = ptLo[0] ?? 0;
            const ly = ptLo[1] ?? 0;
            const hx = ptHi[0] ?? 0;
            const hy = ptHi[1] ?? 0;
            const model = points[idx]?.model ?? 'lstm';
            const color = getModelColor(model, theme);
            return {
              type: 'group',
              children: [
                {
                  type: 'line',
                  shape: { x1: lx, y1: ly, x2: hx, y2: hy },
                  style: { stroke: color, lineWidth: 2.5 },
                },
                {
                  type: 'line',
                  shape: { x1: lx, y1: ly - 5, x2: lx, y2: ly + 5 },
                  style: { stroke: color, lineWidth: 2 },
                },
                {
                  type: 'line',
                  shape: { x1: hx, y1: hy - 5, x2: hx, y2: hy + 5 },
                  style: { stroke: color, lineWidth: 2 },
                },
                {
                  type: 'circle',
                  shape: { cx: mx, cy: my, r: 5.5 },
                  style: { fill: color },
                },
              ],
            };
          },
          data,
        },
      ],
    };
  }, [points, theme, xAxisLabel]);

  const tableFallback: TableFallback = {
    headers: ['Entry', 'Model', 'Mean', '95% CI Low', '95% CI High'],
    rows: points.map((p) => [
      p.label,
      getModelLabel(p.model),
      formatNumber(p.mean, 2),
      formatNumber(p.lo, 2),
      formatNumber(p.hi, 2),
    ]),
  };

  return (
    <BaseChart
      option={option}
      height={Math.max(320, points.length * 42 + 80)}
      ariaLabel={title}
      title={title}
      sourceFile={sourceFile}
      caveat={caveat}
      n={n}
      tableFallback={tableFallback}
      exportBasename={exportBasename}
    />
  );
}

export interface CalibrationSeriesItem {
  name: string;
  model: string;
  dashed?: boolean;
  points: { nominal: number; empirical: number }[];
}

export function CalibrationPlot({
  title,
  series,
  sourceFile,
  caveat,
  n,
}: {
  title: string;
  series: CalibrationSeriesItem[];
  sourceFile: string;
  caveat: string;
  n?: string;
}) {
  const { theme } = useTheme();

  const option = useMemo<echarts.EChartsOption>(
    () => ({
      tooltip: { trigger: 'axis' },
      legend: { bottom: 0, type: 'scroll' },
      grid: { left: 56, right: 24, top: 28, bottom: 64 },
      xAxis: { type: 'value', name: 'Nominal', min: 0, max: 1 },
      yAxis: { type: 'value', name: 'Empirical', min: 0, max: 1 },
      series: [
        {
          name: 'Ideal (y = x)',
          type: 'line',
          symbol: 'none',
          lineStyle: { type: 'dashed', width: 1.5, color: '#94a3b8' },
          data: [
            [0, 0],
            [1, 1],
          ],
        },
        ...series.map((s) => ({
          name: s.name,
          type: 'line' as const,
          smooth: false,
          symbolSize: 6,
          itemStyle: { color: getModelColor(s.model, theme) },
          lineStyle: {
            color: getModelColor(s.model, theme),
            type: s.dashed ? ('dashed' as const) : ('solid' as const),
            width: 2,
          },
          data: s.points.map((pt) => [pt.nominal, pt.empirical]),
        })),
      ],
    }),
    [series, theme],
  );

  const tableFallback: TableFallback = {
    headers: ['Series', 'Nominal', 'Empirical'],
    rows: series.flatMap((s) =>
      s.points.map((pt) => [s.name, formatNumber(pt.nominal, 2), formatNumber(pt.empirical, 3)]),
    ),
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
      exportBasename="calibration_plot"
    />
  );
}

export interface HeatmapCell {
  xLabel: string;
  yLabel: string;
  value: number;
}

export function HeatmapChart({
  title,
  xLabels,
  yLabels,
  cells,
  minVal,
  maxVal,
  sourceFile,
  caveat,
  n,
  valueDigits = 2,
}: {
  title: string;
  xLabels: string[];
  yLabels: string[];
  cells: HeatmapCell[];
  minVal?: number;
  maxVal?: number;
  sourceFile: string;
  caveat: string;
  n?: string;
  valueDigits?: number;
}) {
  const option = useMemo<echarts.EChartsOption>(() => {
    const xIdx = new Map(xLabels.map((l, i) => [l, i]));
    const yIdx = new Map(yLabels.map((l, i) => [l, i]));
    const vals = cells.map((c) => c.value);
    const min = minVal ?? Math.min(...vals, 0);
    const max = maxVal ?? Math.max(...vals, 1);
    const data = cells
      .map((c) => [
        xIdx.get(c.xLabel) ?? 0,
        yIdx.get(c.yLabel) ?? 0,
        Number(c.value.toFixed(valueDigits)),
      ])
      .filter(Boolean);
    return {
      tooltip: { position: 'top' },
      grid: { left: 110, right: 64, top: 20, bottom: 70 },
      xAxis: {
        type: 'category',
        data: xLabels,
        splitArea: { show: true },
        axisLabel: { rotate: 30 },
      },
      yAxis: { type: 'category', data: yLabels, splitArea: { show: true } },
      visualMap: {
        min,
        max,
        calculable: true,
        orient: 'vertical',
        right: 4,
        top: 'middle',
        inRange: { color: ['#eff6ff', '#60a5fa', '#1e3a8a'] },
      },
      series: [
        {
          type: 'heatmap',
          data,
          label: { show: cells.length <= 80, fontSize: 10 },
        },
      ],
    };
  }, [xLabels, yLabels, cells, minVal, maxVal, valueDigits]);

  const tableFallback: TableFallback = {
    headers: ['X', 'Y', 'Value'],
    rows: cells.map((c) => [c.xLabel, c.yLabel, formatNumber(c.value, valueDigits)]),
  };

  return (
    <BaseChart
      option={option}
      height={Math.max(340, yLabels.length * 26 + 110)}
      ariaLabel={title}
      title={title}
      sourceFile={sourceFile}
      caveat={caveat}
      n={n}
      tableFallback={tableFallback}
      exportBasename="heatmap_chart"
    />
  );
}
