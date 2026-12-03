import { useState } from 'react';
import { RefreshCw, Save } from 'lucide-react';
import {
  useAxis3,
  useRelevance,
  useRelevanceLabels,
  useRerunRelevance,
  useSaveRelevanceLabel,
} from '../api/hooks';
import { GroupedBarsChart } from '../charts/SeriesCharts';
import { ChunkDrawer, CitationChip } from '../components/ChunkDrawer';
import { SourceCaption } from '../components/SourceCaption';
import { ErrorState, LoadingState } from '../components/StateViews';
import { Badge, Button, Card, InfoTooltip } from '../design/primitives';
import { getModelLabel, MODEL_ORDER } from '../design/theme';
import { formatCI, formatNumber } from '../lib/format';

export function RelevancePage() {
  const rel = useRelevance();
  const axis3 = useAxis3();
  const labels = useRelevanceLabels();
  const saveRow = useSaveRelevanceLabel();
  const rerun = useRerunRelevance();

  const [edits, setEdits] = useState<Record<string, { label: 0 | 1 | 2; notes: string }>>({});
  const [toast, setToast] = useState<string | null>(null);
  const [drawerChunkId, setDrawerChunkId] = useState<string | null>(null);

  if (rel.isLoading || labels.isLoading)
    return <LoadingState label="Loading Relevance (Axis 3)..." />;
  if (rel.isError) {
    return (
      <ErrorState
        error={rel.error}
        endpoint="/v1/results/relevance"
        onRetry={() => rel.refetch()}
      />
    );
  }

  const r = rel.data!;
  const allRows = r.rows.filter((x) => x.dataset === 'all');

  const rowKey = (x: { dataset: string; model: string; unit: number; chunk_id: string }) =>
    `${x.dataset}-${x.model}-${x.unit}-${x.chunk_id}`;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Relevance Study (Axis 3)</h1>
          <p className="text-sm text-[var(--text-muted)]">{r.statement}</p>
        </div>
        <div className="flex items-center gap-2">
          <Badge tone="info">
            {r.n_human_reviewed} of {r.total_pairs} human_reviewed
          </Badge>
          <Button
            size="sm"
            variant="primary"
            disabled={rerun.isPending}
            onClick={() =>
              void rerun.mutateAsync().then(() => setToast('Recomputed relevance_summary.csv'))
            }
          >
            <RefreshCw className={`h-3.5 w-3.5 ${rerun.isPending ? 'animate-spin' : ''}`} />
            Re-run relevance evaluation
          </Button>
        </div>
      </div>

      {toast ? (
        <div
          role="status"
          className="rounded border border-[var(--ok-border)] bg-[var(--ok-bg)] px-3 py-2 text-xs text-[var(--ok-text)]"
        >
          {toast}
        </div>
      ) : null}

      <div className="grid gap-4 lg:grid-cols-2">
        <GroupedBarsChart
          title="Relevance Summary Across Models (Combined FD001 + FD003, n = 10 per model)"
          categories={['mean_label (0–2)', 'share_useful (>=1)', 'share_sufficient (=2)']}
          series={MODEL_ORDER.map((m) => ({
            name: getModelLabel(m),
            model: m,
            values: ['mean_label', 'share_useful', 'share_sufficient'].map(
              (met) => allRows.find((x) => x.model === m && x.metric === met)?.mean ?? 0,
            ),
          }))}
          yAxisLabel="Score / Share"
          sourceFile={r.source_file}
          n="n = 10 pairs per model (5 FD001 + 5 FD003)"
          caveat="Notice B: labels were assigned by an LLM unless explicitly marked human_reviewed."
        />

        <Card>
          <h2 className="mb-2 text-base font-semibold">Per-Model & Per-Dataset Relevance Table</h2>
          <div
            tabIndex={0}
            role="region"
            aria-label="Relevance summary table"
            className="max-h-80 overflow-auto rounded border border-[var(--border-subtle)]"
          >
            <table className="w-full border-collapse text-left text-xs tabular-nums">
              <thead className="sticky top-0 bg-[var(--bg-subtle)]">
                <tr>
                  <th className="border-b border-[var(--border-subtle)] px-2.5 py-1.5">Dataset</th>
                  <th className="border-b border-[var(--border-subtle)] px-2.5 py-1.5">Model</th>
                  <th className="border-b border-[var(--border-subtle)] px-2.5 py-1.5">Metric</th>
                  <th className="border-b border-[var(--border-subtle)] px-2.5 py-1.5">
                    Mean [95% CI]
                  </th>
                  <th className="border-b border-[var(--border-subtle)] px-2.5 py-1.5">n</th>
                </tr>
              </thead>
              <tbody>
                {r.rows.map((x, i) => (
                  <tr key={i} className="border-b border-[var(--border-subtle)] last:border-b-0">
                    <td className="px-2.5 py-1.5 font-mono">{x.dataset}</td>
                    <td className="px-2.5 py-1.5">{getModelLabel(x.model)}</td>
                    <td className="px-2.5 py-1.5 font-mono">{x.metric}</td>
                    <td className="px-2.5 py-1.5 font-mono">
                      {formatNumber(x.mean, 2)} {formatCI(x.ci_low, x.ci_high, 2)}
                    </td>
                    <td className="px-2.5 py-1.5 font-mono">{x.n_pairs}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <SourceCaption
            title="Bootstrap Relevance Estimates"
            sourceFile={r.source_file}
            n="n = 10 pairs per model; 5 per dataset-model"
            caveat="Wide CIs reflect small pair count; do not claim any model ranks higher on relevance."
          />
        </Card>
      </div>

      {axis3.data ? (
        <Card>
          <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-base font-semibold">
              Secondary Automatic Axis 3 Metrics (Circular / Saturated Caveat)
            </h2>
            <Badge tone="warn">tag_precision is circular and saturated (~0.97–1.00)</Badge>
          </div>
          <p className="mb-3 text-xs text-[var(--warn-text)]">{axis3.data.warning}</p>
          <div
            tabIndex={0}
            role="region"
            aria-label="Axis 3 automatic metrics table"
            className="max-h-60 overflow-auto rounded border border-[var(--border-subtle)]"
          >
            <table className="w-full border-collapse text-left text-xs tabular-nums">
              <thead className="sticky top-0 bg-[var(--bg-subtle)]">
                <tr>
                  <th className="border-b border-[var(--border-subtle)] px-2.5 py-1.5">Dataset</th>
                  <th className="border-b border-[var(--border-subtle)] px-2.5 py-1.5">Model</th>
                  <th className="border-b border-[var(--border-subtle)] px-2.5 py-1.5">Metric</th>
                  <th className="border-b border-[var(--border-subtle)] px-2.5 py-1.5">
                    Mean [95% CI]
                  </th>
                </tr>
              </thead>
              <tbody>
                {axis3.data.summary.map((x, i) => (
                  <tr key={i} className="border-b border-[var(--border-subtle)] last:border-b-0">
                    <td className="px-2.5 py-1.5 font-mono">{x.dataset}</td>
                    <td className="px-2.5 py-1.5">{getModelLabel(x.model)}</td>
                    <td className="px-2.5 py-1.5 font-mono">{x.metric}</td>
                    <td className="px-2.5 py-1.5 font-mono">
                      {formatNumber(x.mean, 3)} {formatCI(x.ci_low, x.ci_high, 3)} (n={x.n_engines})
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <SourceCaption
            title="Automatic Retrieval Metrics"
            sourceFile={axis3.data.source_file}
            n="100 official test engines per dataset-model"
            caveat={axis3.data.warning}
          />
        </Card>
      ) : null}

      {labels.data ? (
        <Card>
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-base font-semibold">40 Query-Chunk Pairs Editor</h2>
              <p className="text-xs text-[var(--text-muted)]">
                First edit creates `relevance_labels_before_edit.csv`; saving a changed row sets
                notes to `human_reviewed`.
              </p>
            </div>
            <InfoTooltip label="Rubric: 0 = Off-topic / unrelated, 1 = Related / useful context, 2 = Sufficient on its own to ground an explanation.">
              <span className="cursor-help rounded border border-[var(--info-border)] bg-[var(--info-bg)] px-2 py-0.5 text-xs text-[var(--info-text)]">
                Rubric (0 / 1 / 2)
              </span>
            </InfoTooltip>
          </div>
          <div
            tabIndex={0}
            role="region"
            aria-label="Relevance labels editor table"
            className="max-h-[480px] overflow-auto rounded border border-[var(--border-subtle)]"
          >
            <table className="w-full border-collapse text-left text-xs">
              <thead className="sticky top-0 bg-[var(--bg-subtle)]">
                <tr>
                  <th className="border-b border-[var(--border-subtle)] px-2 py-2">Pair / Chunk</th>
                  <th className="border-b border-[var(--border-subtle)] px-2 py-2">
                    Query & Excerpt
                  </th>
                  <th className="border-b border-[var(--border-subtle)] px-2 py-2">Label</th>
                  <th className="border-b border-[var(--border-subtle)] px-2 py-2">Notes</th>
                  <th className="border-b border-[var(--border-subtle)] px-2 py-2">Save</th>
                </tr>
              </thead>
              <tbody>
                {labels.data.rows.map((row) => {
                  const key = rowKey(row);
                  const cur = edits[key] ?? {
                    label: row.label_0_1_2 as 0 | 1 | 2,
                    notes: row.notes,
                  };
                  return (
                    <tr key={key} className="border-b border-[var(--border-subtle)] align-top">
                      <td className="px-2 py-2 font-mono">
                        <div>
                          {row.dataset} {row.model} u{row.unit}
                        </div>
                        <div className="mt-1">
                          <CitationChip chunkId={row.chunk_id} onSelect={setDrawerChunkId} />
                        </div>
                      </td>
                      <td className="max-w-md px-2 py-2">
                        <p className="font-medium text-[var(--text-primary)]">{row.query}</p>
                        <p className="mt-1 line-clamp-3 text-[11px] text-[var(--text-secondary)]">
                          {row.chunk_text}
                        </p>
                      </td>
                      <td className="px-2 py-2">
                        <select
                          aria-label={`Label for ${key}`}
                          value={cur.label}
                          onChange={(e) =>
                            setEdits((p) => ({
                              ...p,
                              [key]: { ...cur, label: Number(e.target.value) as 0 | 1 | 2 },
                            }))
                          }
                          className="rounded border border-[var(--border-strong)] bg-[var(--bg-surface)] px-2 py-1 font-mono"
                        >
                          <option value={0}>0</option>
                          <option value={1}>1</option>
                          <option value={2}>2</option>
                        </select>
                      </td>
                      <td className="px-2 py-2">
                        <input
                          aria-label={`Notes for ${key}`}
                          value={cur.notes}
                          onChange={(e) =>
                            setEdits((p) => ({ ...p, [key]: { ...cur, notes: e.target.value } }))
                          }
                          className="w-36 rounded border border-[var(--border-strong)] bg-[var(--bg-canvas)] px-2 py-1 text-xs"
                        />
                      </td>
                      <td className="px-2 py-2">
                        <Button
                          size="sm"
                          disabled={saveRow.isPending}
                          onClick={async () => {
                            const updated = await saveRow.mutateAsync({
                              dataset: row.dataset as 'FD001' | 'FD003',
                              model: row.model as 'lstm' | 'gru' | 'cnn_lstm' | 'lightgbm',
                              unit: row.unit,
                              chunk_id: row.chunk_id,
                              label_0_1_2: cur.label,
                              notes: cur.notes,
                            });
                            setToast(
                              `Saved ${key} (${updated.n_human_reviewed} human_reviewed). Backup: ${updated.backup_file}`,
                            );
                          }}
                        >
                          <Save className="h-3.5 w-3.5" aria-hidden="true" />
                          Save
                        </Button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          <SourceCaption
            title="Blinded Query-Chunk Relevance Pairs"
            sourceFile={labels.data.source_file}
            n={`${labels.data.total} pairs (${labels.data.n_human_reviewed} human_reviewed)`}
            caveat="Updating a label changes only that row cleanly and logs `human_reviewed`."
          />
        </Card>
      ) : null}

      <ChunkDrawer chunkId={drawerChunkId} onClose={() => setDrawerChunkId(null)} />
    </div>
  );
}
