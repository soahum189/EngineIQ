import { useMemo } from 'react';
import { Printer } from 'lucide-react';
import { useAccuracy, useMeta, useOverview, useRelevance, useUncertainty } from '../api/hooks';
import { CalibrationPlot, ForestPlot } from '../charts/AxisCharts';
import { GroupedBarsChart } from '../charts/SeriesCharts';
import { NOTICE_C_TEXT } from '../components/Notices';
import { ErrorState, LoadingState } from '../components/StateViews';
import { Button, Card } from '../design/primitives';
import { getModelLabel, MODEL_ORDER } from '../design/theme';
import { formatNumber } from '../lib/format';

export function PrintableSummaryPage() {
  const ov = useOverview();
  const meta = useMeta();
  const acc = useAccuracy('FD001', 'raw');
  const unc = useUncertainty('FD001');
  const rel = useRelevance();

  const forestPts = useMemo(() => {
    const rows = acc.data?.summary.filter((r) => r.split === 'test_raw') ?? [];
    return MODEL_ORDER.map((m) => rows.find((r) => r.model === m))
      .filter((r): r is NonNullable<typeof r> => Boolean(r))
      .map((r) => ({
        label: getModelLabel(r.model),
        model: r.model,
        mean: r.rmse_mean,
        lo: r.rmse_ci_lo,
        hi: r.rmse_ci_hi,
      }));
  }, [acc.data]);

  const calSeries = useMemo(() => {
    const rows = unc.data?.calibration_curve.filter((r) => r.split === 'test_raw') ?? [];
    return MODEL_ORDER.map((m) => {
      const mRows = rows.filter((r) => r.model === m);
      const nominals = Array.from(new Set(mRows.map((r) => r.nominal))).sort((a, b) => a - b);
      return {
        name: getModelLabel(m),
        model: m,
        points: nominals.map((nom) => {
          const sub = mRows.filter((r) => Math.abs(r.nominal - nom) < 1e-6);
          return {
            nominal: nom,
            empirical: sub.reduce((a, b) => a + b.empirical, 0) / (sub.length || 1),
          };
        }),
      };
    });
  }, [unc.data]);

  if (ov.isLoading || meta.isLoading)
    return <LoadingState label="Preparing A4 printable summary..." />;
  if (ov.isError) return <ErrorState error={ov.error} endpoint="/v1/results/overview" />;

  const relAll =
    rel.data?.rows.filter((x) => x.dataset === 'all' && x.metric === 'mean_label') ?? [];

  return (
    <div className="space-y-4">
      <div className="no-print flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold">Printable One-Page A4 Summary</h1>
          <p className="text-xs text-[var(--text-muted)]">
            Formatted with `@media print` rules for clean A4 export (sidebars and interactive
            controls hidden).
          </p>
        </div>
        <Button variant="primary" onClick={() => window.print()}>
          <Printer className="h-4 w-4" aria-hidden="true" />
          Print / Save as PDF
        </Button>
      </div>

      <Card className="print-break-avoid">
        <h2 className="text-base font-bold">EngineIQ Executive Study Summary</h2>
        <p className="mt-1 text-xs text-[var(--text-primary)]">{ov.data!.headline}</p>
        <p className="mt-1 text-xs text-[var(--text-secondary)]">{ov.data!.subheadline}</p>
        <p className="mt-2 rounded border border-[var(--info-border)] bg-[var(--info-bg)] p-2 text-[11px] text-[var(--info-text)]">
          <strong>Notice C:</strong> {NOTICE_C_TEXT}
        </p>
      </Card>

      <Card className="print-break-avoid">
        <h2 className="mb-2 text-sm font-semibold">Three-Axis Summary (FD001 & FD003)</h2>
        <table className="w-full border-collapse text-left text-[11px] tabular-nums">
          <thead className="bg-[var(--bg-subtle)]">
            <tr>
              <th className="border-b border-[var(--border-subtle)] px-2 py-1">Dataset / Model</th>
              <th className="border-b border-[var(--border-subtle)] px-2 py-1">
                Test RMSE [95% CI]
              </th>
              <th className="border-b border-[var(--border-subtle)] px-2 py-1">90% Test PICP</th>
              <th className="border-b border-[var(--border-subtle)] px-2 py-1">MPIW (cyc)</th>
              <th className="border-b border-[var(--border-subtle)] px-2 py-1">Relevance (n=5)</th>
            </tr>
          </thead>
          <tbody>
            {ov.data!.three_axis.map((r) => (
              <tr
                key={`${r.dataset}-${r.model}`}
                className="border-b border-[var(--border-subtle)]"
              >
                <td className="px-2 py-1 font-mono">
                  {r.dataset} {getModelLabel(r.model)}
                </td>
                <td className="px-2 py-1 font-mono">
                  {formatNumber(r.rmse_test_raw, 2)} [{formatNumber(r.rmse_test_raw_ci_lo, 2)},{' '}
                  {formatNumber(r.rmse_test_raw_ci_hi, 2)}]
                </td>
                <td className="px-2 py-1 font-mono">{formatNumber(r.picp_test_raw, 3)}</td>
                <td className="px-2 py-1 font-mono">{formatNumber(r.mpiw_after, 1)}</td>
                <td className="px-2 py-1 font-mono">{formatNumber(r.relevance_mean_label, 2)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>

      <div className="grid gap-3 md:grid-cols-2 print-break-avoid">
        <ForestPlot
          title="FD001 Test RMSE [95% CI]"
          points={forestPts}
          xAxisLabel="RMSE (cycles)"
          sourceFile="results/phase5/accuracy_table.csv"
          caveat="Intervals overlap; not distinguishable."
        />
        <CalibrationPlot
          title="FD001 Test Calibration"
          series={calSeries}
          sourceFile="results/phase6/calibration_curve.csv"
          caveat="n = 100 official test engines."
        />
      </div>

      <div className="grid gap-3 md:grid-cols-2 print-break-avoid">
        <GroupedBarsChart
          title="Mean Relevance Score (FD001+FD003, n=10/model)"
          categories={relAll.map((r) => getModelLabel(r.model))}
          series={[
            { name: 'Mean label (0–2)', values: relAll.map((r) => r.mean), color: '#0072B2' },
          ]}
          yAxisLabel="Mean label"
          sourceFile="results/phase11/relevance_summary.csv"
          caveat="Notice B: LLM-assigned, not human-reviewed."
        />
        <Card>
          <h2 className="text-sm font-semibold">Study Boundaries (`LIMITATIONS.md`)</h2>
          <ul className="mt-2 list-disc space-y-1 pl-4 text-[11px] text-[var(--text-secondary)]">
            {meta.data!.limitations.slice(0, 6).map((lim, i) => (
              <li key={i}>{lim}</li>
            ))}
          </ul>
        </Card>
      </div>
    </div>
  );
}
