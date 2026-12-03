import { useMemo } from 'react';
import { useSearchParams } from 'react-router-dom';
import { AlertTriangle } from 'lucide-react';
import {
  useAttributionComponents,
  useAttributionGlobal,
  useAttributionLocal,
  useAttributionStability,
  useSensors,
} from '../api/hooks';
import { HeatmapChart } from '../charts/AxisCharts';
import { DivergingBarsChart, GroupedBarsChart } from '../charts/SeriesCharts';
import { SourceCaption } from '../components/SourceCaption';
import { ErrorState, LoadingState } from '../components/StateViews';
import { Badge, Card } from '../design/primitives';
import { getModelLabel, MODEL_ORDER } from '../design/theme';
import { formatNumber, signToWords } from '../lib/format';

export function AttributionPage() {
  const [sp, setSp] = useSearchParams();
  const dataset = sp.get('dataset') === 'FD003' ? 'FD003' : 'FD001';
  const model = ['lstm', 'gru', 'cnn_lstm', 'lightgbm'].includes(sp.get('model') ?? '')
    ? sp.get('model')!
    : 'gru';
  const seed = sp.get('seed') === 'agg' ? 'agg' : Number(sp.get('seed')) || 'agg';
  const selectedExample = sp.get('example') ?? '';

  const setParam = (k: string, v: string) => {
    const next = new URLSearchParams(sp);
    next.set(k, v);
    setSp(next);
  };

  const globalAttr = useAttributionGlobal(dataset);
  const stability = useAttributionStability(dataset);
  const components = useAttributionComponents(dataset);
  const local = useAttributionLocal(dataset);
  const sensors = useSensors();

  const barData = useMemo(() => {
    if (!globalAttr.data) return { features: [] as string[], values: [] as number[] };
    const rows =
      seed === 'agg'
        ? globalAttr.data.seed_aggregated.filter((r) => r.model === model)
        : globalAttr.data.per_seed
            .filter((r) => r.model === model && r.seed === seed)
            .map((r) => ({ ...r, seed_std: r.importance_std }));
    const sorted = [...rows].sort((a, b) => b.importance_mean - a.importance_mean).slice(0, 12);
    return {
      features: sorted.map((r) => r.feature),
      values: sorted.map((r) => r.importance_mean),
    };
  }, [globalAttr.data, model, seed]);

  const heatmapData = useMemo(() => {
    const agg = globalAttr.data?.seed_aggregated ?? [];
    const byFeat = new Map<string, number>();
    for (const r of agg) {
      byFeat.set(r.feature, Math.max(byFeat.get(r.feature) ?? 0, r.importance_mean));
    }
    const yLabels = Array.from(byFeat.entries())
      .sort((a, b) => b[1] - a[1])
      .slice(0, 15)
      .map((x) => x[0]);
    const xLabels = MODEL_ORDER.map((m) => getModelLabel(m));
    const cells = MODEL_ORDER.flatMap((m) =>
      yLabels.map((f) => ({
        xLabel: getModelLabel(m),
        yLabel: f,
        value: agg.find((r) => r.model === m && r.feature === f)?.importance_mean ?? 0,
      })),
    );
    return { xLabels, yLabels, cells };
  }, [globalAttr.data]);

  const componentBars = useMemo(() => {
    const rows = components.data?.rows ?? [];
    const cats = Array.from(new Set(rows.map((r) => r.component)));
    return {
      cats,
      series: MODEL_ORDER.map((m) => ({
        name: getModelLabel(m),
        model: m,
        values: cats.map(
          (c) => rows.find((r) => r.model === m && r.component === c)?.importance_mean ?? 0,
        ),
      })),
    };
  }, [components.data]);

  const localChoices = useMemo(() => {
    const rows = local.data?.rows.filter((r) => r.model === model) ?? [];
    const ex = Array.from(new Set(rows.map((r) => `${r.example} (unit ${r.test_unit})`)));
    return { rows, labels: ex };
  }, [local.data, model]);

  const activeExampleRows = useMemo(() => {
    const target = selectedExample || localChoices.labels[0] || '';
    return localChoices.rows
      .filter((r) => `${r.example} (unit ${r.test_unit})` === target)
      .sort((a, b) => a.rank - b.rank);
  }, [localChoices, selectedExample]);

  if (globalAttr.isLoading || stability.isLoading || components.isLoading) {
    return <LoadingState label="Loading attribution analysis..." />;
  }
  if (globalAttr.isError) {
    return (
      <ErrorState
        error={globalAttr.error}
        endpoint="/v1/results/attribution/global"
        onRetry={() => globalAttr.refetch()}
      />
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">
            Feature & Component Attribution — {dataset}
          </h1>
          <p className="text-sm text-[var(--text-muted)]">
            Global permutation RMSE increase, cross-model / cross-seed rank stability, and local
            occlusion sign conventions.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 text-xs">
          <label className="flex items-center gap-1.5">
            <span>Model:</span>
            <select
              value={model}
              onChange={(e) => setParam('model', e.target.value)}
              className="rounded border border-[var(--border-strong)] bg-[var(--bg-surface)] px-2 py-1"
            >
              {MODEL_ORDER.map((m) => (
                <option key={m} value={m}>
                  {getModelLabel(m)}
                </option>
              ))}
            </select>
          </label>
          <label className="flex items-center gap-1.5">
            <span>Seed:</span>
            <select
              value={String(seed)}
              onChange={(e) => setParam('seed', e.target.value)}
              className="rounded border border-[var(--border-strong)] bg-[var(--bg-surface)] px-2 py-1"
            >
              <option value="agg">5-seed mean</option>
              {[42, 43, 44, 45, 46].map((s) => (
                <option key={s} value={s}>
                  Seed {s}
                </option>
              ))}
            </select>
          </label>
        </div>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <GroupedBarsChart
          title={`${dataset} ${getModelLabel(model)} Permutation Importance (Top 12)`}
          categories={barData.features}
          series={[{ name: 'RMSE increase (cycles)', model, values: barData.values }]}
          yAxisLabel="RMSE increase (cycles)"
          horizontal
          sourceFile={globalAttr.data!.source_file}
          n={seed === 'agg' ? 'Averaged over seeds 42–46' : `Seed ${seed}`}
          caveat="Shuffling correlated C-MAPSS sensors understates shared collinear signal importance."
        />

        <HeatmapChart
          title={`${dataset} Sensor × Model Permutation Importance (Seed Mean)`}
          xLabels={heatmapData.xLabels}
          yLabels={heatmapData.yLabels}
          cells={heatmapData.cells}
          sourceFile={globalAttr.data!.source_file}
          n="Top 15 features × 4 models"
          caveat="Models agree broadly on top pressure/temperature sensors (e.g. s11, s9, s4) while mid-tier ranks vary."
        />
      </div>

      {stability.data ? (
        <Card>
          <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-base font-semibold">
              Attribution Rank Stability (Kendall Tau & Top-5 Overlap)
            </h2>
            <Badge tone="info">{stability.data.note}</Badge>
          </div>
          <div
            tabIndex={0}
            role="region"
            aria-label="Attribution stability table"
            className="max-h-72 overflow-auto rounded border border-[var(--border-subtle)]"
          >
            <table className="w-full border-collapse text-left text-xs tabular-nums">
              <thead className="sticky top-0 bg-[var(--bg-subtle)] text-[var(--text-secondary)]">
                <tr>
                  <th className="border-b border-[var(--border-subtle)] px-3 py-2">Scope</th>
                  <th className="border-b border-[var(--border-subtle)] px-3 py-2">
                    Pair / Model A
                  </th>
                  <th className="border-b border-[var(--border-subtle)] px-3 py-2">
                    Pair / Seed B
                  </th>
                  <th className="border-b border-[var(--border-subtle)] px-3 py-2">Kendall tau</th>
                  <th className="border-b border-[var(--border-subtle)] px-3 py-2">
                    Top-5 Overlap
                  </th>
                </tr>
              </thead>
              <tbody>
                {stability.data.rows.map((r, i) => (
                  <tr key={i} className="border-b border-[var(--border-subtle)] last:border-b-0">
                    <td className="px-3 py-1.5 font-mono">{r.scope}</td>
                    <td className="px-3 py-1.5 font-mono">{r.a}</td>
                    <td className="px-3 py-1.5 font-mono">{r.b}</td>
                    <td className="px-3 py-1.5 font-mono">{formatNumber(r.kendall_tau, 3)}</td>
                    <td className="px-3 py-1.5 font-mono">{formatNumber(r.top5_overlap, 3)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <SourceCaption
            title="Cross-Seed and Cross-Model Attribution Stability"
            sourceFile={stability.data.source_file}
            caveat="LightGBM cross-seed tau is 1.0 by determinism, not Monte Carlo stability."
          />
        </Card>
      ) : null}

      {components.data ? (
        <Card>
          <div
            role="note"
            className="mb-3 flex items-start gap-2 rounded-md border border-[var(--warn-border)] bg-[var(--warn-bg)] px-3 py-2 text-xs text-[var(--warn-text)]"
          >
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
            <p>
              <strong>Unreviewed sensor-to-component map:</strong> {components.data.warning}
            </p>
          </div>
          <GroupedBarsChart
            title={`${dataset} Component-Level Permutation Roll-up (Unreviewed Map)`}
            categories={componentBars.cats}
            series={componentBars.series}
            yAxisLabel="Summed RMSE importance"
            sourceFile={components.data.source_file}
            caveat={components.data.warning}
          />
        </Card>
      ) : null}

      {local.data ? (
        <Card>
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2 text-xs">
            <div>
              <h2 className="text-base font-semibold">
                Local Occlusion Examples ({dataset}, {getModelLabel(model)})
              </h2>
              <p className="text-[var(--text-muted)]">{local.data.sign_convention}</p>
            </div>
            <select
              aria-label="Select local occlusion example"
              value={selectedExample || localChoices.labels[0] || ''}
              onChange={(e) => setParam('example', e.target.value)}
              className="rounded border border-[var(--border-strong)] bg-[var(--bg-surface)] px-2 py-1"
            >
              {localChoices.labels.map((lbl) => (
                <option key={lbl} value={lbl}>
                  {lbl}
                </option>
              ))}
            </select>
          </div>
          <DivergingBarsChart
            title={`Occlusion Sensitivity — ${activeExampleRows[0] ? `Unit ${activeExampleRows[0].test_unit} (${activeExampleRows[0].example}, pred ${formatNumber(activeExampleRows[0].pred_rul, 1)} vs true ${formatNumber(activeExampleRows[0].true_rul, 1)} cycles)` : dataset}`}
            items={activeExampleRows.slice(0, 10).map((r) => ({
              label: r.feature,
              value: r.delta_cycles,
              note: signToWords(r.delta_cycles).text,
            }))}
            xAxisLabel="Occlusion delta (cycles)"
            sourceFile={local.data.source_file}
            n={`Top ${Math.min(10, activeExampleRows.length)} features (seed 42)`}
            caveat="Negative delta means replacing that sensor with its training mean lowers predicted RUL (so the sensor was pushing RUL up)."
          />
        </Card>
      ) : null}

      {sensors.data ? (
        <Card>
          <h2 className="mb-2 text-base font-semibold">
            C-MAPSS Sensor Reference & Degradation Trends
          </h2>
          <div
            tabIndex={0}
            role="region"
            aria-label="Sensor reference table"
            className="max-h-96 overflow-auto rounded border border-[var(--border-subtle)]"
          >
            <table className="w-full border-collapse text-left text-xs tabular-nums">
              <thead className="sticky top-0 bg-[var(--bg-subtle)] text-[var(--text-secondary)]">
                <tr>
                  <th className="border-b border-[var(--border-subtle)] px-2.5 py-2">
                    ID / Symbol
                  </th>
                  <th className="border-b border-[var(--border-subtle)] px-2.5 py-2">
                    Description
                  </th>
                  <th className="border-b border-[var(--border-subtle)] px-2.5 py-2">Unit</th>
                  <th className="border-b border-[var(--border-subtle)] px-2.5 py-2">Component</th>
                  <th className="border-b border-[var(--border-subtle)] px-2.5 py-2">Confidence</th>
                  <th className="border-b border-[var(--border-subtle)] px-2.5 py-2">
                    {dataset} Trend
                  </th>
                </tr>
              </thead>
              <tbody>
                {sensors.data.sensors.map((s) => {
                  const tr = s.trends.find((t) => t.dataset === dataset);
                  return (
                    <tr
                      key={s.sensor_id}
                      className="border-b border-[var(--border-subtle)] last:border-b-0"
                    >
                      <td className="px-2.5 py-1.5 font-mono font-semibold">
                        {s.sensor_id} ({s.symbol})
                      </td>
                      <td className="px-2.5 py-1.5">{s.description}</td>
                      <td className="px-2.5 py-1.5 font-mono">{s.unit}</td>
                      <td className="px-2.5 py-1.5 font-mono">
                        {s.component ?? 'constant/dropped'}
                      </td>
                      <td className="px-2.5 py-1.5">
                        {s.mapping_confidence === 'low' ? (
                          <Badge tone="warn">low (unreviewed)</Badge>
                        ) : (
                          <span>{s.mapping_confidence ?? '—'}</span>
                        )}
                      </td>
                      <td className="px-2.5 py-1.5 font-mono">
                        {tr
                          ? `${tr.direction_hint} (${formatNumber(tr.frac_engines_rising * 100, 0)}% rising, ρ=${formatNumber(tr.spearman_vs_rul, 2)})`
                          : 'constant'}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          <SourceCaption
            title="Sensor Reference & Fleet Trends"
            sourceFile={`${sensors.data.source_file}, results/phase8/sensor_trends.csv`}
            caveat="FD003 contains both rising and falling P30/BPR trajectories across failure modes without per-engine fault labels."
          />
        </Card>
      ) : null}
    </div>
  );
}
