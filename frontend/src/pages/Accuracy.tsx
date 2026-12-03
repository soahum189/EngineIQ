import { useMemo } from 'react';
import { useSearchParams } from 'react-router-dom';
import {
  useAccuracy,
  useOverview,
  usePairwise,
  usePredictions,
  useUnitIntervals,
  useWorstEngines,
} from '../api/hooks';
import { ForestPlot } from '../charts/AxisCharts';
import { HistogramChart, IntervalFanChart, ScatterPlot } from '../charts/SeriesCharts';
import { SourceCaption } from '../components/SourceCaption';
import { ErrorState, LoadingState } from '../components/StateViews';
import { Badge, Card } from '../design/primitives';
import { getModelColor, getModelLabel, MODEL_ORDER } from '../design/theme';
import { useTheme } from '../design/ThemeContext';
import { formatCI, formatNumber } from '../lib/format';

export function AccuracyPage() {
  const { theme } = useTheme();
  const [sp, setSp] = useSearchParams();
  const dataset = sp.get('dataset') === 'FD003' ? 'FD003' : 'FD001';
  const label = sp.get('label') === 'capped' ? 'capped' : 'raw';
  const model = ['lstm', 'gru', 'cnn_lstm', 'lightgbm'].includes(sp.get('model') ?? '')
    ? sp.get('model')!
    : 'gru';
  const seed = Number(sp.get('seed')) || 42;
  const predSplit = sp.get('split') === 'val' ? 'val' : 'test';
  const selectedValUnit = Number(sp.get('val_unit')) || (dataset === 'FD001' ? 1 : 1);

  const setParam = (k: string, v: string) => {
    const next = new URLSearchParams(sp);
    next.set(k, v);
    setSp(next);
  };

  const acc = useAccuracy(dataset, label);
  const pairwise = usePairwise(dataset);
  const worst = useWorstEngines(dataset);
  const preds = usePredictions(dataset, model, seed, predSplit);
  const overview = useOverview();
  const valTraj = useUnitIntervals(dataset, model, seed, selectedValUnit, 'val');

  const testSplitKey = label === 'capped' ? 'test_capped' : 'test_raw';

  const forestPoints = useMemo(() => {
    const rows = acc.data?.summary.filter((r) => r.split === testSplitKey) ?? [];
    return MODEL_ORDER.map((m) => rows.find((r) => r.model === m))
      .filter((r): r is NonNullable<typeof r> => Boolean(r))
      .map((r) => ({
        label: `${r.dataset} ${getModelLabel(r.model)}`,
        model: r.model,
        mean: r.rmse_mean,
        lo: r.rmse_ci_lo,
        hi: r.rmse_ci_hi,
      }));
  }, [acc.data, testSplitKey]);

  const scatterPts = useMemo(
    () =>
      (preds.data?.points ?? []).map((p) => ({
        x: label === 'capped' ? p.y_true_capped : p.y_true_raw,
        y: p.y_pred,
        label: `Unit ${p.unit}${p.end_cycle ? ` c.${p.end_cycle}` : ''}`,
      })),
    [preds.data, label],
  );

  const errPts = useMemo(
    () =>
      (preds.data?.points ?? []).map((p) => {
        const t = label === 'capped' ? p.y_true_capped : p.y_true_raw;
        return {
          x: t,
          y: p.y_pred - t,
          label: `Unit ${p.unit}`,
        };
      }),
    [preds.data, label],
  );

  const residuals = useMemo(
    () =>
      (preds.data?.points ?? []).map((p) => {
        const t = label === 'capped' ? p.y_true_capped : p.y_true_raw;
        return p.y_pred - t;
      }),
    [preds.data, label],
  );

  if (acc.isLoading || pairwise.isLoading) {
    return <LoadingState label="Loading Accuracy (Axis 1) results..." />;
  }
  if (acc.isError) {
    return (
      <ErrorState error={acc.error} endpoint="/v1/results/accuracy" onRetry={() => acc.refetch()} />
    );
  }

  const testRows = MODEL_ORDER.map((m) =>
    acc.data!.summary.find((r) => r.model === m && r.split === testSplitKey),
  ).filter((r): r is NonNullable<typeof r> => Boolean(r));

  const pairRows =
    pairwise.data?.rows.filter((r) => r.dataset === dataset && r.split === testSplitKey) ?? [];
  const valPairRows =
    pairwise.data?.rows.filter((r) => r.dataset === dataset && r.split === 'val') ?? [];
  const valSigCount = valPairRows.filter((r) => r.distinguishable).length;
  const totalTestDist = (overview.data?.axis1_verdicts ?? [])
    .filter((v) => v.split.startsWith('test'))
    .reduce((a, b) => a + b.distinguishable, 0);
  const totalValDist = (overview.data?.axis1_verdicts ?? [])
    .filter((v) => v.split === 'val')
    .reduce((a, b) => a + b.distinguishable, 0);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Accuracy (Axis 1) — {dataset}</h1>
          <p className="text-sm text-[var(--text-muted)]">
            Official test and held-out validation errors. Null result on official test: models are
            not distinguishable.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 text-xs">
          <label className="flex items-center gap-1.5">
            <span>Label basis:</span>
            <select
              value={label}
              onChange={(e) => setParam('label', e.target.value)}
              className="rounded border border-[var(--border-strong)] bg-[var(--bg-surface)] px-2 py-1"
            >
              <option value="raw">Official raw RUL</option>
              <option value="capped">Capped at 125</option>
            </select>
          </label>
          <label className="flex items-center gap-1.5">
            <span>Detail model:</span>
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
              value={seed}
              onChange={(e) => setParam('seed', e.target.value)}
              className="rounded border border-[var(--border-strong)] bg-[var(--bg-surface)] px-2 py-1"
            >
              {[42, 43, 44, 45, 46].map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </label>
          <label className="flex items-center gap-1.5">
            <span>Plot split:</span>
            <select
              value={predSplit}
              onChange={(e) => setParam('split', e.target.value)}
              className="rounded border border-[var(--border-strong)] bg-[var(--bg-surface)] px-2 py-1"
            >
              <option value="test">Official test (100 engines)</option>
              <option value="val">Held-out validation (downsampled ≤5,000)</option>
            </select>
          </label>
        </div>
      </div>

      <ForestPlot
        title={`${dataset} Official Test RMSE with 95% Bootstrap CIs (${label} RUL)`}
        points={forestPoints}
        xAxisLabel="RMSE (cycles)"
        sourceFile={acc.data!.source_file}
        n="n = 100 official test engines (5 seeds averaged)"
        caveat="Every confidence interval overlaps every other model; do not rank models on RMSE."
        exportBasename={`forest_${dataset}_${label}`}
      />

      <Card>
        <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-base font-semibold">
            {dataset} Test Metrics ({label === 'raw' ? 'Official Raw RUL' : 'Capped RUL <= 125'})
          </h2>
          <Badge tone="neutral">{acc.data!.nasa_caveat}</Badge>
        </div>
        <div
          tabIndex={0}
          role="region"
          aria-label="Accuracy summary table"
          className="overflow-auto rounded border border-[var(--border-subtle)]"
        >
          <table className="w-full border-collapse text-left text-xs tabular-nums">
            <thead className="bg-[var(--bg-subtle)] text-[var(--text-secondary)]">
              <tr>
                <th className="border-b border-[var(--border-subtle)] px-3 py-2">Model</th>
                <th className="border-b border-[var(--border-subtle)] px-3 py-2">RMSE [95% CI]</th>
                <th className="border-b border-[var(--border-subtle)] px-3 py-2">MAE (SD)</th>
                <th className="border-b border-[var(--border-subtle)] px-3 py-2">
                  NASA Score (untested; do not rank)
                </th>
                <th className="border-b border-[var(--border-subtle)] px-3 py-2">RMSE 0–30</th>
                <th className="border-b border-[var(--border-subtle)] px-3 py-2">RMSE 30–100</th>
                <th className="border-b border-[var(--border-subtle)] px-3 py-2">RMSE 100+</th>
              </tr>
            </thead>
            <tbody>
              {testRows.map((r) => (
                <tr
                  key={r.model}
                  className="border-b border-[var(--border-subtle)] last:border-b-0"
                >
                  <td className="px-3 py-2 font-medium">
                    <span className="inline-flex items-center gap-2">
                      <span
                        className="h-2.5 w-2.5 rounded-full"
                        style={{ backgroundColor: getModelColor(r.model, theme) }}
                        aria-hidden="true"
                      />
                      {getModelLabel(r.model)}
                    </span>
                  </td>
                  <td className="px-3 py-2 font-mono">
                    {formatNumber(r.rmse_mean, 2)}{' '}
                    <span className="text-[var(--text-muted)]">
                      {formatCI(r.rmse_ci_lo, r.rmse_ci_hi, 2)}
                    </span>
                  </td>
                  <td className="px-3 py-2 font-mono">
                    {formatNumber(r.mae_mean, 2)} ({formatNumber(r.mae_std, 2)})
                  </td>
                  <td className="px-3 py-2 font-mono">{formatNumber(r.nasa_mean, 1)}</td>
                  <td className="px-3 py-2 font-mono">{formatNumber(r.rmse_0_30, 2)}</td>
                  <td className="px-3 py-2 font-mono">{formatNumber(r.rmse_30_100, 2)}</td>
                  <td className="px-3 py-2 font-mono">{formatNumber(r.rmse_100_125, 2)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <SourceCaption
          title={`${dataset} Test Performance Table`}
          sourceFile={acc.data!.source_file}
          n={`n = ${testRows[0]?.n_engines ?? 100} engines`}
          caveat="All models share identical colorblind-safe identity colors with zero accuracy winner tags; NASA score differences were not hypothesis-tested."
        />
      </Card>

      <Card>
        <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-base font-semibold">
            Paired Bootstrap Comparisons ({dataset}, {testSplitKey})
          </h2>
          <Badge tone="info">
            Across FD001+FD003: {totalValDist} of 12 pairs distinguishable on validation;{' '}
            {totalTestDist} of 24 on official test ({valSigCount} of 6 on {dataset} val did not
            replicate on test)
          </Badge>
        </div>
        <div
          tabIndex={0}
          role="region"
          aria-label="Paired bootstrap comparisons"
          className="overflow-auto rounded border border-[var(--border-subtle)]"
        >
          <table className="w-full border-collapse text-left text-xs tabular-nums">
            <thead className="bg-[var(--bg-subtle)] text-[var(--text-secondary)]">
              <tr>
                <th className="border-b border-[var(--border-subtle)] px-3 py-2">Comparison</th>
                <th className="border-b border-[var(--border-subtle)] px-3 py-2">
                  Mean Diff (A − B)
                </th>
                <th className="border-b border-[var(--border-subtle)] px-3 py-2">95% CI</th>
                <th className="border-b border-[var(--border-subtle)] px-3 py-2">Verdict</th>
              </tr>
            </thead>
            <tbody>
              {pairRows.map((p) => (
                <tr
                  key={`${p.model_a}-${p.model_b}`}
                  className="border-b border-[var(--border-subtle)] last:border-b-0"
                >
                  <td className="px-3 py-2 font-mono">
                    {getModelLabel(p.model_a)} − {getModelLabel(p.model_b)}
                  </td>
                  <td className="px-3 py-2 font-mono">
                    {formatNumber(p.mean_diff_a_minus_b, 2)} cycles
                  </td>
                  <td className="px-3 py-2 font-mono">{formatCI(p.ci_lo, p.ci_hi, 2)}</td>
                  <td className="px-3 py-2">
                    <Badge tone={p.distinguishable ? 'info' : 'neutral'}>
                      {p.distinguishable ? p.verdict : 'not distinguishable'}
                    </Badge>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <SourceCaption
          title="Paired Bootstrap RMSE Differences"
          sourceFile={pairwise.data?.source_file ?? 'results/phase5/pairwise_tests.csv'}
          n="6 model pairs per split"
          caveat="Every confidence interval straddling 0 implies the two models are statistically not distinguishable on this test split."
        />
      </Card>

      <div className="grid gap-4 lg:grid-cols-2">
        <ScatterPlot
          title={`${dataset} ${getModelLabel(model)} (seed ${seed}, ${predSplit}): Predicted vs True`}
          points={scatterPts}
          xAxisLabel="True RUL (cycles)"
          yAxisLabel="Predicted RUL (cycles)"
          model={model}
          showDiagonal
          sourceFile={preds.data?.source_file ?? 'results/phase5/predictions/*.npz'}
          n={`${preds.data?.returned_points ?? 0} of ${preds.data?.total_points ?? 0} points`}
          caveat="Predictions are structurally capped near 125 while official raw test true RUL reaches 145."
        />
        <ScatterPlot
          title={`${dataset} ${getModelLabel(model)} (seed ${seed}, ${predSplit}): Error (Pred − True) vs True RUL`}
          points={errPts}
          xAxisLabel="True RUL (cycles)"
          yAxisLabel="Signed Error (cycles)"
          model={model}
          showZeroLine
          sourceFile={preds.data?.source_file ?? 'results/phase5/predictions/*.npz'}
          n={`${preds.data?.returned_points ?? 0} points`}
          caveat="Negative error above RUL 125 reflects the training label ceiling; moderate overprediction in early/mid life forms an arch pattern."
        />
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <HistogramChart
          title={`${dataset} ${getModelLabel(model)} Residual Distribution (${predSplit})`}
          values={residuals}
          xAxisLabel="Residual Error (pred − true, cycles)"
          model={model}
          sourceFile={preds.data?.source_file ?? 'results/phase5/predictions/*.npz'}
          n={`${residuals.length} points`}
          caveat="Left tail reflects high true-RUL engines clipped below 125."
        />

        {valTraj.data ? (
          <div>
            <div className="mb-2 flex items-center justify-between text-xs">
              <span className="font-medium">Validation Engine Trajectory</span>
              <label className="flex items-center gap-1.5">
                <span>Val Unit:</span>
                <select
                  value={valTraj.data.unit}
                  onChange={(e) => setParam('val_unit', e.target.value)}
                  className="rounded border border-[var(--border-strong)] bg-[var(--bg-surface)] px-2 py-0.5 font-mono"
                >
                  {valTraj.data.available_units.map((u) => (
                    <option key={u} value={u}>
                      Unit {u}
                    </option>
                  ))}
                </select>
              </label>
            </div>
            <IntervalFanChart
              title={`${dataset} Val Unit ${valTraj.data.unit} — ${getModelLabel(model)} (seed ${seed})`}
              model={model}
              points={valTraj.data.points.map((pt) => ({
                xLabel: pt.cycle ?? pt.index,
                yTrue: pt.y_true,
                center: pt.center,
                lo80: pt.lo_80,
                hi80: pt.hi_80,
                lo90: pt.lo_90,
                hi90: pt.hi_90,
                lo95: pt.lo_95,
                hi95: pt.hi_95,
              }))}
              sourceFile={valTraj.data.source_file}
              n={`${valTraj.data.points.length} windows`}
              caveat="True validation RUL is piece-wise capped at 125 during early operating cycles."
            />
          </div>
        ) : null}
      </div>

      {worst.data ? (
        <Card>
          <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-base font-semibold">
              Worst Test Engines & Cross-Model Overlap ({dataset})
            </h2>
            {worst.data.overlap.map((o) => (
              <Badge key={o.dataset} tone="warn">
                Top-{o.top_k} shared across all 4 models: {o.n_shared} engines (
                {o.shared_by_all_4_models.join(', ')})
              </Badge>
            ))}
          </div>
          <div
            tabIndex={0}
            role="region"
            aria-label="Worst test engines table"
            className="max-h-72 overflow-auto rounded border border-[var(--border-subtle)]"
          >
            <table className="w-full border-collapse text-left text-xs tabular-nums">
              <thead className="sticky top-0 bg-[var(--bg-subtle)] text-[var(--text-secondary)]">
                <tr>
                  <th className="border-b border-[var(--border-subtle)] px-3 py-2">Model</th>
                  <th className="border-b border-[var(--border-subtle)] px-3 py-2">Rank</th>
                  <th className="border-b border-[var(--border-subtle)] px-3 py-2">Unit</th>
                  <th className="border-b border-[var(--border-subtle)] px-3 py-2">True RUL</th>
                  <th className="border-b border-[var(--border-subtle)] px-3 py-2">Pred Mean</th>
                  <th className="border-b border-[var(--border-subtle)] px-3 py-2">Error</th>
                </tr>
              </thead>
              <tbody>
                {worst.data.engines.slice(0, 20).map((e) => (
                  <tr
                    key={`${e.model}-${e.rank}`}
                    className="border-b border-[var(--border-subtle)] last:border-b-0"
                  >
                    <td className="px-3 py-1.5 font-medium">{getModelLabel(e.model)}</td>
                    <td className="px-3 py-1.5 font-mono">{e.rank}</td>
                    <td className="px-3 py-1.5 font-mono">Unit {e.engine}</td>
                    <td className="px-3 py-1.5 font-mono">{formatNumber(e.true_rul, 1)}</td>
                    <td className="px-3 py-1.5 font-mono">{formatNumber(e.pred_seed_mean, 1)}</td>
                    <td className="px-3 py-1.5 font-mono">{formatNumber(e.error, 1)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <SourceCaption
            title="Worst Official Test Engines"
            sourceFile={worst.data.source_file}
            n="Top 10 worst errors per model (seed-mean)"
            caveat="All four model families struggle on the same hard test units, showing errors come mainly from trajectory ambiguity rather than architecture choice."
          />
        </Card>
      ) : null}

      <Card>
        <h2 className="text-base font-semibold">Why Test RMSE Exceeds Validation RMSE</h2>
        <p className="mt-1 text-xs leading-relaxed text-[var(--text-secondary)]">
          Validation errors (~12.4–13.3 cycles) are evaluated over 20 held-out engines whose early
          cycles are capped at 125 (29%–39% of windows sit cleanly on the flat 125 plateau).
          Official test metrics evaluate the single final trajectory window across all 100 test
          engines against raw uncapped official RUL (up to 145 cycles: 11 of 100 FD001 engines and
          15 of 100 FD003 engines sit above the 125 cap), adding irreducible label-ceiling residual
          variance.
        </p>
      </Card>
    </div>
  );
}
