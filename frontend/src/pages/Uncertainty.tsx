import { useMemo } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useMeta, useRawByBucket, useUncertainty, useUnitIntervals } from '../api/hooks';
import { CalibrationPlot } from '../charts/AxisCharts';
import { GroupedBarsChart, IntervalFanChart } from '../charts/SeriesCharts';
import { SourceCaption } from '../components/SourceCaption';
import { ErrorState, LoadingState } from '../components/StateViews';
import { Badge, Card } from '../design/primitives';
import { getModelColor, getModelLabel, MODEL_ORDER } from '../design/theme';
import { useTheme } from '../design/ThemeContext';
import { formatNumber } from '../lib/format';

export function UncertaintyPage() {
  const { theme } = useTheme();
  const [sp, setSp] = useSearchParams();
  const dataset = sp.get('dataset') === 'FD003' ? 'FD003' : 'FD001';
  const split = ['val_heldout', 'test_raw', 'test_capped'].includes(sp.get('split') ?? '')
    ? sp.get('split')!
    : 'test_raw';
  const level = Number(sp.get('level')) || 0.9;
  const fanModel = ['lstm', 'gru', 'cnn_lstm', 'lightgbm'].includes(sp.get('model') ?? '')
    ? sp.get('model')!
    : 'gru';
  const unit = Number(sp.get('unit')) || 1;

  const setParam = (k: string, v: string) => {
    const next = new URLSearchParams(sp);
    next.set(k, v);
    setSp(next);
  };

  const unc = useUncertainty(dataset);
  const rawBucket = useRawByBucket(dataset);
  const meta = useMeta();
  const fan = useUnitIntervals(dataset, fanModel, 42, unit, 'val');

  const summaryRows = useMemo(() => {
    const rows =
      unc.data?.summary.filter((r) => r.split === split && Math.abs(r.level - level) < 1e-6) ?? [];
    return MODEL_ORDER.map((m) => rows.find((r) => r.model === m)).filter(
      (r): r is NonNullable<typeof r> => Boolean(r),
    );
  }, [unc.data, split, level]);

  const calSeries = useMemo(() => {
    const targetSplit = split === 'val_heldout' ? 'val' : split;
    const rows = unc.data?.calibration_curve.filter((r) => r.split === targetSplit) ?? [];
    return MODEL_ORDER.map((m) => {
      const mRows = rows.filter((r) => r.model === m);
      const nominals = Array.from(new Set(mRows.map((r) => r.nominal))).sort((a, b) => a - b);
      const pts = nominals.map((nom) => {
        const sub = mRows.filter((r) => Math.abs(r.nominal - nom) < 1e-6);
        const mean = sub.reduce((a, b) => a + b.empirical, 0) / (sub.length || 1);
        return { nominal: nom, empirical: mean };
      });
      return { name: getModelLabel(m), model: m, points: pts };
    });
  }, [unc.data, split]);

  const bucketSeries = useMemo(() => {
    const buckets = ['0-30', '30-100', '100-125'];
    const raw = rawBucket.data?.raw_by_bucket ?? [];
    return {
      buckets,
      series: MODEL_ORDER.map((m) => ({
        name: getModelLabel(m),
        model: m,
        values: buckets.map(
          (b) => raw.find((r) => r.model === m && r.bucket === b)?.raw_coverage ?? 0,
        ),
      })),
    };
  }, [rawBucket.data]);

  if (unc.isLoading) return <LoadingState label="Loading Uncertainty (Axis 2) results..." />;
  if (unc.isError) {
    return (
      <ErrorState
        error={unc.error}
        endpoint="/v1/results/uncertainty"
        onRetry={() => unc.refetch()}
      />
    );
  }

  const u = unc.data!;
  const dsCounts = meta.data?.counts.find((c) => c.dataset === dataset);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">
            Uncertainty & Conformal Calibration — {dataset}
          </h1>
          <p className="text-sm text-[var(--text-muted)]">
            {u.binomial_noise_note} A 30-cycle-wide interval near end of life spans the whole 0 to
            30 Critical range.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 text-xs">
          <label className="flex items-center gap-1.5">
            <span>Split:</span>
            <select
              value={split}
              onChange={(e) => setParam('split', e.target.value)}
              className="rounded border border-[var(--border-strong)] bg-[var(--bg-surface)] px-2 py-1"
            >
              <option value="val_heldout">Held-out validation</option>
              <option value="test_raw">Official test (raw RUL)</option>
              <option value="test_capped">Official test (capped ≤125)</option>
            </select>
          </label>
          <label className="flex items-center gap-1.5">
            <span>Nominal level:</span>
            <select
              value={level}
              onChange={(e) => setParam('level', e.target.value)}
              className="rounded border border-[var(--border-strong)] bg-[var(--bg-surface)] px-2 py-1"
            >
              <option value={0.8}>0.80 (80%)</option>
              <option value={0.9}>0.90 (90%)</option>
              <option value={0.95}>0.95 (95%)</option>
            </select>
          </label>
        </div>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <CalibrationPlot
          title={`${dataset} Calibration Curve (${split})`}
          series={calSeries}
          sourceFile="results/phase6/calibration_curve.csv"
          n={
            split === 'val_heldout'
              ? '20 held-out val engines'
              : '100 test engines (±3–5 pt binomial SE)'
          }
          caveat="Seed-mean empirical conformal coverage vs nominal level; raw intervals prior to widening sit well below y = x."
        />

        <GroupedBarsChart
          title={`${dataset} Mean Interval Width vs Critical-Bucket Width (${Math.round(level * 100)}%)`}
          categories={summaryRows.map((r) => getModelLabel(r.model))}
          series={[
            {
              name: 'Before widening (MPIW)',
              color: '#94a3b8',
              values: summaryRows.map((r) => r.before_mpiw),
            },
            {
              name: 'After conformal (MPIW)',
              color: '#0072B2',
              values: summaryRows.map((r) => r.after_mpiw),
            },
            {
              name: 'Critical RUL<30 (after)',
              color: '#D55E00',
              values: summaryRows.map((r) => r.after_mpiw_crit),
            },
          ]}
          yAxisLabel="Width (cycles)"
          sourceFile={u.source_file}
          n={`Critical engines: ${dsCounts?.n_test_eol_lt30 ?? 'about 20-25'} on test`}
          caveat="A ~30–40 cycle wide interval near end of life spans the entire 0 to 30 Critical health band."
        />
      </div>

      <Card>
        <h2 className="mb-2 text-base font-semibold">
          Before vs After Conformal Widening ({dataset}, {split}, nominal {Math.round(level * 100)}
          %)
        </h2>
        <div
          tabIndex={0}
          role="region"
          aria-label="Conformal calibration table"
          className="overflow-auto rounded border border-[var(--border-subtle)]"
        >
          <table className="w-full border-collapse text-left text-xs tabular-nums">
            <thead className="bg-[var(--bg-subtle)] text-[var(--text-secondary)]">
              <tr>
                <th className="border-b border-[var(--border-subtle)] px-3 py-2">Model</th>
                <th className="border-b border-[var(--border-subtle)] px-3 py-2">Offset q</th>
                <th className="border-b border-[var(--border-subtle)] px-3 py-2">Before PICP</th>
                <th className="border-b border-[var(--border-subtle)] px-3 py-2">
                  After PICP (SD)
                </th>
                <th className="border-b border-[var(--border-subtle)] px-3 py-2">Before MPIW</th>
                <th className="border-b border-[var(--border-subtle)] px-3 py-2">After MPIW</th>
                <th className="border-b border-[var(--border-subtle)] px-3 py-2">
                  Crit PICP (&lt;30)
                </th>
                <th className="border-b border-[var(--border-subtle)] px-3 py-2">Crit Width</th>
              </tr>
            </thead>
            <tbody>
              {summaryRows.map((r) => (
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
                  <td className="px-3 py-2 font-mono">{formatNumber(r.q_cycles, 2)}</td>
                  <td className="px-3 py-2 font-mono">{formatNumber(r.before_picp, 3)}</td>
                  <td className="px-3 py-2 font-mono font-semibold">
                    {formatNumber(r.after_picp, 3)} ({formatNumber(r.after_picp_std, 3)})
                  </td>
                  <td className="px-3 py-2 font-mono">{formatNumber(r.before_mpiw, 1)}</td>
                  <td className="px-3 py-2 font-mono">{formatNumber(r.after_mpiw, 1)}</td>
                  <td className="px-3 py-2 font-mono">{formatNumber(r.after_picp_crit, 3)}</td>
                  <td className="px-3 py-2 font-mono">{formatNumber(r.after_mpiw_crit, 1)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <SourceCaption
          title="Conformal Calibration Table"
          sourceFile={u.source_file}
          n={split === 'val_heldout' ? '20 val engines' : '100 test engines'}
          caveat={u.binomial_noise_note}
        />
      </Card>

      <div className="grid gap-4 lg:grid-cols-2">
        <GroupedBarsChart
          title={`${dataset} Raw MC-Dropout / Quantile Coverage by True-RUL Bucket`}
          categories={bucketSeries.buckets}
          series={bucketSeries.series}
          yAxisLabel="Raw 90% coverage (proportion)"
          sourceFile={rawBucket.data?.source_file ?? 'results/paper/raw_coverage_by_bucket.csv'}
          n="Validation windows across 5 seeds"
          caveat="Raw neural MC Dropout intervals are severely overconfident before split-conformal widening."
        />

        <Card>
          <div className="mb-2 flex items-center justify-between">
            <h2 className="text-base font-semibold">
              Label-Ceiling Artifact (True RUL Above Cap 125)
            </h2>
            <Badge tone="warn">
              {dsCounts?.n_test_above_cap ?? '?'} of 100 {dataset} test engines &gt; 125
            </Badge>
          </div>
          <p className="mb-3 text-xs text-[var(--text-secondary)]">
            Training labels are capped at 125 cycles, so models never learn to predict higher RUL.
            On official raw test targets up to 145 cycles, coverage depends purely on how far the
            conformal upper bound extends beyond 125.
          </p>
          <div
            tabIndex={0}
            role="region"
            aria-label="Above-cap test coverage table"
            className="overflow-auto rounded border border-[var(--border-subtle)]"
          >
            <table className="w-full border-collapse text-left text-xs tabular-nums">
              <thead className="bg-[var(--bg-subtle)] text-[var(--text-secondary)]">
                <tr>
                  <th className="border-b border-[var(--border-subtle)] px-3 py-1.5">Model</th>
                  <th className="border-b border-[var(--border-subtle)] px-3 py-1.5">Max Point</th>
                  <th className="border-b border-[var(--border-subtle)] px-3 py-1.5">
                    Max Upper (After)
                  </th>
                  <th className="border-b border-[var(--border-subtle)] px-3 py-1.5">
                    Coverage &gt; 125
                  </th>
                </tr>
              </thead>
              <tbody>
                {u.above_cap
                  .filter((a) => a.dataset === dataset)
                  .map((a) => {
                    const ub = u.upper_bounds.find(
                      (x) => x.model === a.model && x.dataset === a.dataset,
                    );
                    return (
                      <tr
                        key={`${a.dataset}-${a.model}`}
                        className="border-b border-[var(--border-subtle)] last:border-b-0"
                      >
                        <td className="px-3 py-1.5 font-medium">{getModelLabel(a.model)}</td>
                        <td className="px-3 py-1.5 font-mono">
                          {formatNumber(ub?.max_test_point, 1)}
                        </td>
                        <td className="px-3 py-1.5 font-mono">
                          {formatNumber(ub?.max_test_upper_after, 1)}
                        </td>
                        <td className="px-3 py-1.5 font-mono">
                          {formatNumber(a.after_coverage_above_cap, 3)} (n = {a.n_engines_above_cap}
                          )
                        </td>
                      </tr>
                    );
                  })}
              </tbody>
            </table>
          </div>
          <SourceCaption
            title="Above-Cap Coverage Breakdown"
            sourceFile="results/paper/test_coverage_above_cap.csv"
            n={`n = ${dsCounts?.n_test_above_cap ?? 11} engines above 125`}
            caveat="Upper bounds are intentionally not clipped at 125 so conformal coverage accounts for uncapped test horizons."
          />
        </Card>
      </div>

      {fan.data ? (
        <Card>
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2 text-xs">
            <h2 className="text-base font-semibold">
              Conformal Interval Fan Over Engine Trajectory
            </h2>
            <div className="flex flex-wrap items-center gap-2">
              <label className="flex items-center gap-1">
                <span>Model:</span>
                <select
                  value={fanModel}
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
              <label className="flex items-center gap-1">
                <span>Val Unit:</span>
                <select
                  value={fan.data.unit}
                  onChange={(e) => setParam('unit', e.target.value)}
                  className="rounded border border-[var(--border-strong)] bg-[var(--bg-surface)] px-2 py-1 font-mono"
                >
                  {fan.data.available_units.map((un) => (
                    <option key={un} value={un}>
                      Unit {un}
                    </option>
                  ))}
                </select>
              </label>
            </div>
          </div>
          <IntervalFanChart
            title={`${dataset} Val Unit ${fan.data.unit} — ${getModelLabel(fanModel)} 80% / 90% / 95% Conformal Bands`}
            model={fanModel}
            points={fan.data.points.map((pt) => ({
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
            sourceFile={fan.data.source_file}
            n={`${fan.data.points.length} trajectory windows`}
            caveat="Bands show conformalized quantiles widened around center predictions for held-out validation trajectories."
          />
        </Card>
      ) : null}

      <Card>
        <h2 className="text-base font-semibold">
          Method Note: LightGBM Quantile Regression Fix (`boost_from_average=False`)
        </h2>
        <p className="mt-1 text-xs text-[var(--text-secondary)]">
          Approximately 30%–44% of training windows equal the 125 cap. With default initialization
          (`boost_from_average=True`), upper quantile heads initialized at 125 stuck at zero tree
          updates (`n_distinct_val_predictions = 1`). Setting `boost_from_average=False` resolves
          the flat upper bound cleanly; earlier invalid LightGBM interval numbers are excluded
          everywhere.
        </p>
        <div
          tabIndex={0}
          role="region"
          aria-label="LightGBM quantile diagnostic table"
          className="mt-3 overflow-auto rounded border border-[var(--border-subtle)]"
        >
          <table className="w-full border-collapse text-left text-xs tabular-nums">
            <thead className="bg-[var(--bg-subtle)] text-[var(--text-secondary)]">
              <tr>
                <th className="border-b border-[var(--border-subtle)] px-3 py-1.5">Variant</th>
                <th className="border-b border-[var(--border-subtle)] px-3 py-1.5">Alpha</th>
                <th className="border-b border-[var(--border-subtle)] px-3 py-1.5">Best Iter</th>
                <th className="border-b border-[var(--border-subtle)] px-3 py-1.5">Val Pinball</th>
                <th className="border-b border-[var(--border-subtle)] px-3 py-1.5">
                  Distinct Val Preds
                </th>
                <th className="border-b border-[var(--border-subtle)] px-3 py-1.5">Max Val Pred</th>
              </tr>
            </thead>
            <tbody>
              {u.lgbm_quantile_check.slice(0, 6).map((q, i) => (
                <tr key={i} className="border-b border-[var(--border-subtle)] last:border-b-0">
                  <td className="px-3 py-1.5 font-mono">{q.variant}</td>
                  <td className="px-3 py-1.5 font-mono">{q.alpha}</td>
                  <td className="px-3 py-1.5 font-mono">{q.best_iteration ?? '—'}</td>
                  <td className="px-3 py-1.5 font-mono">{formatNumber(q.val_pinball, 3)}</td>
                  <td className="px-3 py-1.5 font-mono">{q.n_distinct_val_predictions}</td>
                  <td className="px-3 py-1.5 font-mono">{formatNumber(q.max_val_prediction, 1)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <SourceCaption
          title="LightGBM Quantile Regression Diagnostic"
          sourceFile="results/paper/lgbm_quantile_check.csv"
          caveat="Shows upper quantiles collapsing to 1 distinct prediction under default settings prior to the fix."
        />
      </Card>
    </div>
  );
}
