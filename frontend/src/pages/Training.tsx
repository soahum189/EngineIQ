import { useMemo, useState } from 'react';
import type * as echarts from 'echarts';
import { CheckCircle2 } from 'lucide-react';
import { useConfig, useRuns, useTrainingCurve, useVerify } from '../api/hooks';
import { BaseChart, type TableFallback } from '../charts/BaseChart';
import { SourceCaption } from '../components/SourceCaption';
import { ErrorState, LoadingState } from '../components/StateViews';
import { Badge, Card } from '../design/primitives';
import { getModelLabel, MODEL_ORDER } from '../design/theme';
import { formatNumber } from '../lib/format';

export function TrainingPage() {
  const runs = useRuns();
  const cfg = useConfig();
  const verify = useVerify();
  const [curveDs, setCurveDs] = useState('FD001');
  const [curveModel, setCurveModel] = useState('gru');
  const [curveSeed, setCurveSeed] = useState(42);
  const curve = useTrainingCurve(curveDs, curveModel, curveSeed);

  const curveOption = useMemo<echarts.EChartsOption>(() => {
    const pts = curve.data?.epochs ?? [];
    return {
      tooltip: { trigger: 'axis' },
      legend: { data: ['Train loss (MSE)', 'Val loss (MSE)', 'Val RMSE (cycles)'], bottom: 0 },
      grid: { left: 56, right: 56, top: 24, bottom: 54 },
      xAxis: { type: 'category', data: pts.map((p) => p.epoch), name: 'Epoch' },
      yAxis: [
        { type: 'value', name: 'Loss (norm MSE)' },
        { type: 'value', name: 'Val RMSE (cycles)' },
      ],
      series: [
        {
          name: 'Train loss (MSE)',
          type: 'line',
          symbol: 'none',
          itemStyle: { color: '#0072B2' },
          data: pts.map((p) => Number(p.train_loss.toFixed(4))),
        },
        {
          name: 'Val loss (MSE)',
          type: 'line',
          symbol: 'none',
          itemStyle: { color: '#D55E00' },
          data: pts.map((p) => Number(p.val_loss.toFixed(4))),
        },
        {
          name: 'Val RMSE (cycles)',
          type: 'line',
          yAxisIndex: 1,
          symbol: 'none',
          lineStyle: { type: 'dashed' },
          itemStyle: { color: '#009E73' },
          data: pts.map((p) => Number(p.val_rmse_cycles.toFixed(2))),
        },
      ],
    };
  }, [curve.data]);

  if (runs.isLoading) return <LoadingState label="Loading training runs..." />;
  if (runs.isError) {
    return (
      <ErrorState error={runs.error} endpoint="/v1/results/runs" onRetry={() => runs.refetch()} />
    );
  }

  const r = runs.data!;
  const curveTable: TableFallback = {
    headers: ['Epoch', 'Train Loss', 'Val Loss', 'Val RMSE', 'Val Pred SD'],
    rows: (curve.data?.epochs ?? []).map((ep) => [
      ep.epoch,
      formatNumber(ep.train_loss, 4),
      formatNumber(ep.val_loss, 4),
      formatNumber(ep.val_rmse_cycles, 2),
      formatNumber(ep.val_pred_std_cycles, 2),
    ]),
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Training & Reproducibility</h1>
          <p className="text-sm text-[var(--text-muted)]">
            40 full runs (4 models × 2 datasets × 5 seeds), collapse checks, learning curves, and
            effective configuration.
          </p>
        </div>
        <Badge tone="ok">
          <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
          {r.n_collapsed} collapsed (min pred SD: {formatNumber(r.min_val_pred_std_cycles, 1)}{' '}
          cycles)
        </Badge>
      </div>

      <div className="rounded border border-[var(--info-border)] bg-[var(--info-bg)] px-3 py-2 text-xs text-[var(--info-text)]">
        <strong>Timing honesty note:</strong> {r.train_seconds_note}
      </div>

      {/* Learning curve */}
      <Card>
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2 text-xs">
          <h2 className="text-base font-semibold">Epoch Learning Curve</h2>
          <div className="flex flex-wrap items-center gap-2">
            <select
              aria-label="Curve dataset"
              value={curveDs}
              onChange={(e) => setCurveDs(e.target.value)}
              className="rounded border border-[var(--border-strong)] bg-[var(--bg-surface)] px-2 py-1"
            >
              <option value="FD001">FD001</option>
              <option value="FD003">FD003</option>
            </select>
            <select
              aria-label="Curve model"
              value={curveModel}
              onChange={(e) => setCurveModel(e.target.value)}
              className="rounded border border-[var(--border-strong)] bg-[var(--bg-surface)] px-2 py-1"
            >
              {MODEL_ORDER.map((m) => (
                <option key={m} value={m}>
                  {getModelLabel(m)}
                </option>
              ))}
            </select>
            <select
              aria-label="Curve seed"
              value={curveSeed}
              onChange={(e) => setCurveSeed(Number(e.target.value))}
              className="rounded border border-[var(--border-strong)] bg-[var(--bg-surface)] px-2 py-1 font-mono"
            >
              {[42, 43, 44, 45, 46].map((s) => (
                <option key={s} value={s}>
                  Seed {s}
                </option>
              ))}
            </select>
          </div>
        </div>

        {curve.data?.has_epochs ? (
          <BaseChart
            option={curveOption}
            height={340}
            ariaLabel={`${curveDs} ${curveModel} seed ${curveSeed} learning curve`}
            title={`${curveDs} ${getModelLabel(curveModel)} (seed ${curveSeed}) Training Trajectory`}
            sourceFile={curve.data.source_file}
            n={`${curve.data.epochs.length} epochs`}
            caveat="Normalized target MSE during training vs cycle RMSE on held-out validation."
            tableFallback={curveTable}
          />
        ) : (
          <p className="rounded bg-[var(--bg-subtle)] p-3 text-xs text-[var(--text-secondary)]">
            {curve.data?.note ?? 'No epoch curve available for LightGBM.'}
          </p>
        )}
      </Card>

      {/* 40-run table */}
      <Card>
        <h2 className="mb-2 text-base font-semibold">
          40-Run Training Manifest (`train_seconds` omitted)
        </h2>
        <div
          tabIndex={0}
          role="region"
          aria-label="40-run training manifest table"
          className="max-h-96 overflow-auto rounded border border-[var(--border-subtle)]"
        >
          <table className="w-full border-collapse text-left text-xs tabular-nums">
            <thead className="sticky top-0 bg-[var(--bg-subtle)]">
              <tr>
                <th className="border-b border-[var(--border-subtle)] px-2.5 py-2">Run ID</th>
                <th className="border-b border-[var(--border-subtle)] px-2.5 py-2">Features</th>
                <th className="border-b border-[var(--border-subtle)] px-2.5 py-2">
                  Params / Trees
                </th>
                <th className="border-b border-[var(--border-subtle)] px-2.5 py-2">
                  Best Ep / Iter
                </th>
                <th className="border-b border-[var(--border-subtle)] px-2.5 py-2">Val RMSE</th>
                <th className="border-b border-[var(--border-subtle)] px-2.5 py-2">Val Pred SD</th>
                <th className="border-b border-[var(--border-subtle)] px-2.5 py-2">Collapsed</th>
              </tr>
            </thead>
            <tbody>
              {r.runs.map((run) => (
                <tr
                  key={run.run_id}
                  className="border-b border-[var(--border-subtle)] last:border-b-0"
                >
                  <td className="px-2.5 py-1.5 font-mono font-medium">{run.run_id}</td>
                  <td className="px-2.5 py-1.5 font-mono">
                    {run.n_features}
                    {run.n_engineered_features ? ` (${run.n_engineered_features} eng)` : ''}
                  </td>
                  <td className="px-2.5 py-1.5 font-mono">
                    {run.param_count ? run.param_count.toLocaleString() : 'GBDT'}
                  </td>
                  <td className="px-2.5 py-1.5 font-mono">
                    {run.best_epoch ?? run.best_iteration_point ?? '—'}
                  </td>
                  <td className="px-2.5 py-1.5 font-mono">
                    {formatNumber(run.best_val_rmse_cycles, 2)}
                  </td>
                  <td className="px-2.5 py-1.5 font-mono">
                    {formatNumber(run.val_pred_std_cycles, 1)}
                  </td>
                  <td className="px-2.5 py-1.5 font-mono">{String(run.collapsed)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <SourceCaption
          title="All 40 Saved Run Metadata Records"
          sourceFile={r.source_file}
          n="40 runs (4 models × 2 datasets × 5 seeds)"
          caveat="Minimum validation prediction SD across all 40 runs is 38.0 cycles (threshold for collapse = 1.0)."
        />
      </Card>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <h2 className="mb-2 text-base font-semibold">Reproduction Commands & Static Test Note</h2>
          <pre className="overflow-auto rounded bg-[var(--bg-subtle)] p-3 font-mono text-xs text-[var(--text-primary)]">
            {`python tasks.py --list
python tasks.py ui-check
python tasks.py test
python tasks.py serve
python tasks.py ui2`}
          </pre>
          {verify.data ? (
            <p className="mt-2 text-xs text-[var(--text-muted)]">{verify.data.test_suite_note}</p>
          ) : null}
        </Card>

        {cfg.data ? (
          <Card>
            <h2 className="mb-2 text-base font-semibold">
              Effective Configuration (`configs/base.yaml`)
            </h2>
            <pre className="max-h-64 overflow-auto rounded bg-[var(--bg-subtle)] p-3 font-mono text-[11px] text-[var(--text-secondary)]">
              {JSON.stringify(cfg.data.config, null, 2)}
            </pre>
            <SourceCaption
              title="Effective Read-Only Config"
              sourceFile={cfg.data.source_file}
              caveat="Secrets/keys stripped automatically by FastAPI."
            />
          </Card>
        ) : null}
      </div>
    </div>
  );
}
