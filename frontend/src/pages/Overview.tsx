import { useState } from 'react';
import { Link } from 'react-router-dom';
import { ChevronDown, ChevronRight } from 'lucide-react';
import { useMeta, useOverview, useReport } from '../api/hooks';
import { PipelineDiagram } from '../charts/PipelineDiagram';
import { SourceCaption } from '../components/SourceCaption';
import { ErrorState, LoadingState } from '../components/StateViews';
import { Badge, Button, Card } from '../design/primitives';
import { getModelColor, getModelLabel, MODEL_ORDER } from '../design/theme';
import { useTheme } from '../design/ThemeContext';
import { formatNumber } from '../lib/format';

export function OverviewPage() {
  const { theme } = useTheme();
  const overview = useOverview();
  const meta = useMeta();
  const report = useReport();
  const [showReport, setShowReport] = useState(false);

  if (overview.isLoading || meta.isLoading) {
    return <LoadingState label="Loading study overview..." />;
  }
  if (overview.isError) {
    return (
      <ErrorState
        error={overview.error}
        endpoint="/v1/results/overview"
        onRetry={() => overview.refetch()}
      />
    );
  }
  if (meta.isError) {
    return <ErrorState error={meta.error} endpoint="/v1/meta" onRetry={() => meta.refetch()} />;
  }

  const ov = overview.data!;
  const md = meta.data!;
  const kpis = ov.kpis;

  const kpiCards = [
    {
      label: 'Training Runs',
      value: `${kpis.runs ?? 40}`,
      sub: `${kpis.runs_failed ?? 0} failed`,
      to: '/training',
    },
    { label: 'Datasets', value: `${kpis.datasets ?? 2}`, sub: 'FD001, FD003', to: '/accuracy' },
    {
      label: 'Models',
      value: `${kpis.models ?? 4}`,
      sub: `${kpis.seeds ?? 5} seeds each`,
      to: '/accuracy',
    },
    {
      label: 'KB Chunks',
      value: `${kpis.kb_chunks ?? 162}`,
      sub: '13 docs (27 local-only)',
      to: '/retrieval',
    },
    {
      label: 'Saved Explanations',
      value: `${kpis.saved_explanations ?? 17}`,
      sub: 'Validated R1-R7 cache',
      to: '/explanations',
    },
  ];

  const byDataset = (ds: string) =>
    MODEL_ORDER.map((m) => ov.three_axis.find((r) => r.dataset === ds && r.model === m)).filter(
      (r): r is NonNullable<typeof r> => Boolean(r),
    );

  return (
    <div className="space-y-6">
      <Card className="border-l-4 border-l-[var(--accent)]">
        <div className="flex flex-wrap items-center gap-2">
          <Badge tone="info">Research Question Answer</Badge>
          <span className="text-xs text-[var(--text-muted)]">
            Evaluated across predictive accuracy, uncertainty calibration, and retrieval relevance
          </span>
        </div>
        <h1 className="mt-2 text-xl font-bold tracking-tight text-[var(--text-primary)]">
          {ov.headline}
        </h1>
        <p className="mt-2 text-sm text-[var(--text-secondary)]">{ov.subheadline}</p>
        <SourceCaption
          title="Server-computed headline conclusion"
          sourceFile={ov.source_file}
          caveat="Computed from official test paired bootstrap CIs and Phase 12 three-axis table; never ranks a winning model."
        />
      </Card>

      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
        {kpiCards.map((k) => (
          <Link
            key={k.label}
            to={k.to}
            className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-3.5 transition-colors hover:border-[var(--accent)]"
          >
            <p className="text-xs text-[var(--text-muted)]">{k.label}</p>
            <p className="mt-1 font-mono text-2xl font-bold tabular-nums text-[var(--text-primary)]">
              {k.value}
            </p>
            <p className="mt-0.5 text-xs text-[var(--text-secondary)]">{k.sub}</p>
          </Link>
        ))}
      </div>

      {(['FD001', 'FD003'] as const).map((ds) => (
        <Card key={ds}>
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-base font-semibold">
              Three-Axis Comparison — {ds} (No Accuracy Winner Claimed)
            </h2>
            <span className="text-xs text-[var(--text-muted)]">
              Fixed model order; differences are within the 95% confidence intervals
            </span>
          </div>
          <div
            tabIndex={0}
            role="region"
            aria-label={`${ds} three-axis comparison table`}
            className="overflow-auto rounded border border-[var(--border-subtle)]"
          >
            <table className="w-full border-collapse text-left text-xs tabular-nums">
              <thead className="bg-[var(--bg-subtle)] text-[var(--text-secondary)]">
                <tr>
                  <th className="border-b border-[var(--border-subtle)] px-3 py-2">Model</th>
                  <th className="border-b border-[var(--border-subtle)] px-3 py-2">
                    Axis 1: Official Test RMSE [95% CI]
                  </th>
                  <th className="border-b border-[var(--border-subtle)] px-3 py-2">
                    NASA Score (untested)
                  </th>
                  <th className="border-b border-[var(--border-subtle)] px-3 py-2">
                    Axis 2: 90% Test PICP (after conformal)
                  </th>
                  <th className="border-b border-[var(--border-subtle)] px-3 py-2">
                    Mean Width (MPIW)
                  </th>
                  <th className="border-b border-[var(--border-subtle)] px-3 py-2">
                    Axis 3: Relevance Mean (LLM, 0–2)
                  </th>
                </tr>
              </thead>
              <tbody>
                {byDataset(ds).map((r) => (
                  <tr
                    key={`${ds}-${r.model}`}
                    className="border-b border-[var(--border-subtle)] last:border-b-0"
                  >
                    <td className="px-3 py-2 font-medium text-[var(--text-primary)]">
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
                      {formatNumber(r.rmse_test_raw, 2)} cycles{' '}
                      <span className="text-[var(--text-muted)]">
                        [{formatNumber(r.rmse_test_raw_ci_lo, 2)},{' '}
                        {formatNumber(r.rmse_test_raw_ci_hi, 2)}]
                      </span>
                    </td>
                    <td className="px-3 py-2 font-mono">{formatNumber(r.nasa_test_raw, 1)}</td>
                    <td className="px-3 py-2 font-mono">
                      {formatNumber(r.picp_test_raw, 3)}{' '}
                      <span className="text-[var(--text-muted)]">(n = 100)</span>
                    </td>
                    <td className="px-3 py-2 font-mono">{formatNumber(r.mpiw_after, 1)} cycles</td>
                    <td className="px-3 py-2 font-mono">
                      {formatNumber(r.relevance_mean_label, 2)}{' '}
                      <span className="text-[var(--text-muted)]">(n = {r.relevance_n_pairs})</span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <SourceCaption
            title={`${ds} Three-Axis Matrix`}
            sourceFile={ov.source_file}
            n="100 official test engines; 5 relevance pairs per dataset-model (10 across FD001+FD003)"
            caveat="Differences in official-test RMSE across models are within 95% bootstrap CIs (not distinguishable); Notice B applies to Axis 3 relevance means."
          />
        </Card>
      ))}

      <PipelineDiagram />

      <Card>
        <h2 className="text-base font-semibold">What This Study Can and Cannot Claim</h2>
        <ul className="mt-2 list-disc space-y-1.5 pl-5 text-xs text-[var(--text-secondary)]">
          {md.limitations.map((lim, i) => (
            <li key={i}>{lim}</li>
          ))}
        </ul>
        <SourceCaption
          title="Documented study boundaries & limitations"
          sourceFile="LIMITATIONS.md"
          caveat="All findings remain confined to simulated C-MAPSS single-condition trajectories."
        />
      </Card>

      <Card>
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-semibold">Full Results Summary (`RESULTS.md`)</h2>
          <Button size="sm" variant="secondary" onClick={() => setShowReport((v) => !v)}>
            {showReport ? (
              <ChevronDown className="h-4 w-4" aria-hidden="true" />
            ) : (
              <ChevronRight className="h-4 w-4" aria-hidden="true" />
            )}
            {showReport ? 'Hide report' : 'Read full RESULTS.md'}
          </Button>
        </div>
        {showReport ? (
          <pre className="mt-3 max-h-96 overflow-auto whitespace-pre-wrap rounded border border-[var(--border-subtle)] bg-[var(--bg-subtle)] p-3 font-mono text-xs text-[var(--text-primary)]">
            {report.data?.markdown ?? 'Loading markdown...'}
          </pre>
        ) : null}
      </Card>
    </div>
  );
}
