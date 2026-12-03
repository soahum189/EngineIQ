import { useMemo, useRef, useState } from 'react';
import { useVirtualizer } from '@tanstack/react-virtual';
import { Download, Lock, Search } from 'lucide-react';
import {
  useChunks,
  useKbDocuments,
  useKbStats,
  useRetrievalExamples,
  useRetrievalGold,
  useRetrievalMetrics,
} from '../api/hooks';
import { GroupedBarsChart } from '../charts/SeriesCharts';
import { ChunkDrawer, CitationChip } from '../components/ChunkDrawer';
import { SourceCaption } from '../components/SourceCaption';
import { ErrorState, LoadingState } from '../components/StateViews';
import { Badge, Button, Card } from '../design/primitives';
import { toShareableCsv } from '../lib/csv';
import { downloadText } from '../lib/download';
import { formatCI, formatNumber } from '../lib/format';

export function RetrievalPage() {
  const [searchQ, setSearchQ] = useState('');
  const [docFilter, setDocFilter] = useState('');
  const [compFilter, setCompFilter] = useState('');
  const [faultFilter, setFaultFilter] = useState('');
  const [selectedChunkId, setSelectedChunkId] = useState<string | null>(null);
  const [selectedExampleIdx, setSelectedExampleIdx] = useState(0);
  const [exportNotice, setExportNotice] = useState<string | null>(null);

  const kbStats = useKbStats();
  const kbDocs = useKbDocuments();
  const chunksQuery = useChunks();
  const metrics = useRetrievalMetrics();
  const examples = useRetrievalExamples();
  const gold = useRetrievalGold();

  const listParentRef = useRef<HTMLDivElement | null>(null);

  const filteredChunks = useMemo(() => {
    const items = chunksQuery.data?.chunks ?? [];
    const ql = searchQ.trim().toLowerCase();
    return items.filter((c) => {
      if (docFilter && c.doc_id !== docFilter) return false;
      if (compFilter && !(c.component_tags ?? []).includes(compFilter)) return false;
      if (faultFilter && !(c.fault_mode_tags ?? []).includes(faultFilter)) return false;
      if (ql) {
        const hay =
          `${c.chunk_id} ${c.title} ${c.text} ${(c.sensor_tags ?? []).join(' ')}`.toLowerCase();
        if (!hay.includes(ql)) return false;
      }
      return true;
    });
  }, [chunksQuery.data, searchQ, docFilter, compFilter, faultFilter]);

  const rowVirtualizer = useVirtualizer({
    count: filteredChunks.length,
    getScrollElement: () => listParentRef.current,
    estimateSize: () => 84,
    overscan: 6,
  });

  const allComponents = useMemo(() => {
    const set = new Set<string>();
    for (const c of chunksQuery.data?.chunks ?? []) {
      for (const t of c.component_tags ?? []) set.add(t);
    }
    return Array.from(set).sort();
  }, [chunksQuery.data]);

  const allFaults = useMemo(() => {
    const set = new Set<string>();
    for (const c of chunksQuery.data?.chunks ?? []) {
      for (const t of c.fault_mode_tags ?? []) set.add(t);
    }
    return Array.from(set).sort();
  }, [chunksQuery.data]);

  const handleExportShareableChunks = () => {
    const res = toShareableCsv(
      filteredChunks,
      [
        { key: 'chunk_id', header: 'chunk_id' },
        { key: 'doc_id', header: 'doc_id' },
        { key: 'title', header: 'title' },
        { key: 'license', header: 'license' },
        {
          key: 'sensor_tags',
          header: 'sensor_tags',
          accessor: (r) => (r.sensor_tags ?? []).join(';'),
        },
        { key: 'text', header: 'text' },
      ],
      'data/knowledge_base/processed/chunks.jsonl',
    );
    downloadText(res.csv, 'engineiq_shareable_kb_chunks.csv');
    setExportNotice(
      `Exported ${res.includedCount} shareable chunks (excluded ${res.excludedLocalCount} local-only chunks).`,
    );
  };

  if (kbStats.isLoading || metrics.isLoading) {
    return <LoadingState label="Loading Retrieval & KB evidence..." />;
  }
  if (kbStats.isError) {
    return (
      <ErrorState error={kbStats.error} endpoint="/v1/kb/stats" onRetry={() => kbStats.refetch()} />
    );
  }

  const stats = kbStats.data!;
  const metricNames = ['recall@1', 'recall@3', 'recall@5', 'mrr', 'ndcg@5'];
  const modes = ['bm25', 'dense', 'rrf'];
  const currentExample = examples.data?.examples[selectedExampleIdx];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Retrieval & Knowledge Base</h1>
        <p className="text-sm text-[var(--text-muted)]">
          13 documents, 162 chunks ({stats.chunks_shared} shareable, {stats.chunks_local_only}{' '}
          local-only), BM25 vs dense vs RRF benchmarks, and 24 retrieved example contexts.
        </p>
      </div>

      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Card>
          <p className="text-xs text-[var(--text-muted)]">KB Documents</p>
          <p className="mt-1 font-mono text-2xl font-bold tabular-nums">{stats.documents}</p>
          <p className="text-xs text-[var(--text-muted)]">
            {stats.documents_local_only} local-only
          </p>
        </Card>
        <Card>
          <p className="text-xs text-[var(--text-muted)]">Total Chunks</p>
          <p className="mt-1 font-mono text-2xl font-bold tabular-nums">{stats.chunks}</p>
          <p className="text-xs text-[var(--text-muted)]">
            {stats.chunks_shared} shared / {stats.chunks_local_only} local-only
          </p>
        </Card>
        <Card>
          <p className="text-xs text-[var(--text-muted)]">Token Length (Min / Med / Max)</p>
          <p className="mt-1 font-mono text-xl font-bold tabular-nums">
            {stats.tokens_min} / {formatNumber(stats.tokens_median, 0)} / {stats.tokens_max}
          </p>
        </Card>
        <Card>
          <p className="text-xs text-[var(--text-muted)]">Draft Gold Questions</p>
          <p className="mt-1 font-mono text-2xl font-bold tabular-nums">
            {gold.data?.total_questions ?? 20}
          </p>
          <p className="text-xs text-[var(--text-muted)]">
            {gold.data?.n_verified_by_human ?? 0} verified by human
          </p>
        </Card>
      </div>

      {kbDocs.data ? (
        <Card>
          <h2 className="mb-2 text-base font-semibold">
            Knowledge Base Document Inventory & Licenses
          </h2>
          <div
            tabIndex={0}
            role="region"
            aria-label="Knowledge base documents table"
            className="max-h-72 overflow-auto rounded border border-[var(--border-subtle)]"
          >
            <table className="w-full border-collapse text-left text-xs">
              <thead className="sticky top-0 bg-[var(--bg-subtle)] text-[var(--text-secondary)]">
                <tr>
                  <th className="border-b border-[var(--border-subtle)] px-3 py-2">Document</th>
                  <th className="border-b border-[var(--border-subtle)] px-3 py-2">Type</th>
                  <th className="border-b border-[var(--border-subtle)] px-3 py-2">Chunks</th>
                  <th className="border-b border-[var(--border-subtle)] px-3 py-2">License</th>
                  <th className="border-b border-[var(--border-subtle)] px-3 py-2">
                    Redistribution
                  </th>
                </tr>
              </thead>
              <tbody>
                {kbDocs.data.documents.map((d) => (
                  <tr
                    key={d.doc_id}
                    className="border-b border-[var(--border-subtle)] last:border-b-0"
                  >
                    <td className="px-3 py-1.5">
                      <div className="font-medium">{d.title}</div>
                      <div className="font-mono text-[11px] text-[var(--text-muted)]">
                        {d.doc_id}
                      </div>
                    </td>
                    <td className="px-3 py-1.5 font-mono">{d.doc_type}</td>
                    <td className="px-3 py-1.5 font-mono tabular-nums">
                      {stats.chunks_per_document[d.doc_id] ?? 0}
                    </td>
                    <td className="px-3 py-1.5 text-[var(--text-secondary)]">{d.license}</td>
                    <td className="px-3 py-1.5">
                      {d.local_only ? (
                        <Badge tone="warn">
                          <Lock className="h-3 w-3" aria-hidden="true" />
                          local only
                        </Badge>
                      ) : (
                        <Badge tone="ok">shareable</Badge>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <SourceCaption
            title="Knowledge Base Sources & License Status"
            sourceFile={kbDocs.data.source_file}
            n="13 documents (162 chunks)"
            caveat="Chunks from local-only documents (phm08_damage_propagation, cmapss_readme) are never exported."
          />
        </Card>
      ) : null}

      <Card>
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-base font-semibold">
              Virtualized Chunk Browser ({filteredChunks.length} matching)
            </h2>
            {exportNotice ? <p className="text-xs text-[var(--ok-text)]">{exportNotice}</p> : null}
          </div>
          <Button size="sm" variant="secondary" onClick={handleExportShareableChunks}>
            <Download className="h-3.5 w-3.5" aria-hidden="true" />
            Export Shareable Chunks CSV
          </Button>
        </div>

        <div className="mb-3 grid gap-2 sm:grid-cols-2 lg:grid-cols-4 text-xs">
          <label className="relative flex items-center">
            <Search className="pointer-events-none absolute left-2.5 h-3.5 w-3.5 text-[var(--text-muted)]" />
            <input
              aria-label="Search chunks"
              value={searchQ}
              onChange={(e) => setSearchQ(e.target.value)}
              placeholder="Search text or sensor (e.g. s11, BPR)..."
              className="w-full rounded border border-[var(--border-strong)] bg-[var(--bg-canvas)] py-1.5 pl-8 pr-2"
            />
          </label>
          <select
            aria-label="Filter by document"
            value={docFilter}
            onChange={(e) => setDocFilter(e.target.value)}
            className="rounded border border-[var(--border-strong)] bg-[var(--bg-surface)] px-2 py-1.5"
          >
            <option value="">All documents (13)</option>
            {Object.keys(stats.chunks_per_document).map((id) => (
              <option key={id} value={id}>
                {id}
              </option>
            ))}
          </select>
          <select
            aria-label="Filter by component"
            value={compFilter}
            onChange={(e) => setCompFilter(e.target.value)}
            className="rounded border border-[var(--border-strong)] bg-[var(--bg-surface)] px-2 py-1.5"
          >
            <option value="">All component tags</option>
            {allComponents.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
          <select
            aria-label="Filter by fault mode"
            value={faultFilter}
            onChange={(e) => setFaultFilter(e.target.value)}
            className="rounded border border-[var(--border-strong)] bg-[var(--bg-surface)] px-2 py-1.5"
          >
            <option value="">All fault-mode tags</option>
            {allFaults.map((f) => (
              <option key={f} value={f}>
                {f}
              </option>
            ))}
          </select>
        </div>

        <div
          ref={listParentRef}
          tabIndex={0}
          role="region"
          aria-label="Knowledge base chunks virtualized list"
          className="h-96 overflow-auto rounded border border-[var(--border-subtle)] bg-[var(--bg-canvas)]"
        >
          <div style={{ height: `${rowVirtualizer.getTotalSize()}px`, position: 'relative' }}>
            {rowVirtualizer.getVirtualItems().map((vRow) => {
              const ch = filteredChunks[vRow.index]!;
              return (
                <div
                  key={ch.chunk_id}
                  style={{
                    position: 'absolute',
                    top: 0,
                    left: 0,
                    width: '100%',
                    transform: `translateY(${vRow.start}px)`,
                  }}
                  className="border-b border-[var(--border-subtle)] px-3 py-2 hover:bg-[var(--bg-subtle)]"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <button
                      type="button"
                      onClick={() => setSelectedChunkId(ch.chunk_id)}
                      className="font-mono text-xs font-semibold text-[var(--accent)] hover:underline"
                    >
                      {ch.chunk_id}
                    </button>
                    <div className="flex items-center gap-1.5">
                      {ch.local_only ? (
                        <Badge tone="warn">
                          <Lock className="h-3 w-3" aria-hidden="true" />
                          local only
                        </Badge>
                      ) : null}
                      <span className="font-mono text-[11px] text-[var(--text-muted)]">
                        {ch.n_tokens} tok
                      </span>
                    </div>
                  </div>
                  <p className="mt-1 line-clamp-2 text-xs text-[var(--text-secondary)]">
                    {ch.text}
                  </p>
                </div>
              );
            })}
          </div>
        </div>
        <SourceCaption
          title="Knowledge Base Chunk Browser"
          sourceFile="data/knowledge_base/processed/chunks.jsonl"
          n={`${filteredChunks.length} of ${chunksQuery.data?.count ?? 162} chunks shown`}
          caveat="27 chunks carry local_only = true and are omitted from CSV/bundle exports."
        />
      </Card>

      {metrics.data ? (
        <div className="grid gap-4 lg:grid-cols-2">
          <GroupedBarsChart
            title="Retrieval Benchmark: BM25 vs Dense vs RRF"
            categories={metricNames}
            series={modes.map((m) => ({
              name: m.toUpperCase(),
              color: m === 'bm25' ? '#0072B2' : m === 'dense' ? '#009E73' : '#D55E00',
              values: metricNames.map(
                (met) =>
                  metrics.data.metrics.find((r) => r.mode === m && r.metric === met)?.mean ?? 0,
              ),
            }))}
            yAxisLabel="Score (0–1)"
            sourceFile={metrics.data.source_file}
            n="n = 20 unverified draft queries"
            caveat={metrics.data.verdict}
          />

          <Card>
            <h2 className="mb-2 text-base font-semibold">Paired Retrieval Comparison</h2>
            <p className="mb-2 text-xs font-medium text-[var(--warn-text)]">
              {metrics.data.verdict}
            </p>
            <div
              tabIndex={0}
              role="region"
              aria-label="Retrieval paired comparison table"
              className="max-h-72 overflow-auto rounded border border-[var(--border-subtle)]"
            >
              <table className="w-full border-collapse text-left text-xs tabular-nums">
                <thead className="sticky top-0 bg-[var(--bg-subtle)]">
                  <tr>
                    <th className="border-b border-[var(--border-subtle)] px-2.5 py-1.5">
                      Comparison
                    </th>
                    <th className="border-b border-[var(--border-subtle)] px-2.5 py-1.5">Metric</th>
                    <th className="border-b border-[var(--border-subtle)] px-2.5 py-1.5">
                      Diff [95% CI]
                    </th>
                    <th className="border-b border-[var(--border-subtle)] px-2.5 py-1.5">
                      Excludes 0
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {metrics.data.paired.map((p, i) => (
                    <tr key={i} className="border-b border-[var(--border-subtle)] last:border-b-0">
                      <td className="px-2.5 py-1.5 font-mono">{p.comparison}</td>
                      <td className="px-2.5 py-1.5 font-mono">{p.metric}</td>
                      <td className="px-2.5 py-1.5 font-mono">
                        {formatNumber(p.mean_diff, 3)} {formatCI(p.ci_low, p.ci_high, 3)}
                      </td>
                      <td className="px-2.5 py-1.5 font-mono">{String(p.ci_excludes_zero)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <SourceCaption
              title="Retrieval Paired Bootstrap"
              sourceFile={metrics.data.source_file}
              n="n = 20 draft queries"
              caveat="No paired bootstrap CI excludes 0; do not claim RRF beats BM25."
            />
          </Card>
        </div>
      ) : null}

      {examples.data && currentExample ? (
        <Card>
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2 text-xs">
            <h2 className="text-base font-semibold">
              Example Retrieval Inspector (24 Engine Contexts)
            </h2>
            <select
              aria-label="Select retrieval example"
              value={selectedExampleIdx}
              onChange={(e) => setSelectedExampleIdx(Number(e.target.value))}
              className="rounded border border-[var(--border-strong)] bg-[var(--bg-surface)] px-2 py-1"
            >
              {examples.data.examples.map((ex, i) => (
                <option key={i} value={i}>
                  {ex.dataset} · {ex.model} · unit {ex.test_unit} · {ex.example}
                </option>
              ))}
            </select>
          </div>
          <div className="space-y-2 text-xs">
            <div>
              <strong>Predicted RUL:</strong>{' '}
              <span className="font-mono">
                {formatNumber(currentExample.predicted_rul, 1)} cycles
              </span>{' '}
              ({currentExample.health_state}) · Top sensors:{' '}
              <span className="font-mono">
                {currentExample.top_sensors
                  .map((s) => `${s.feature} (${formatNumber(s.delta_cycles, 1)})`)
                  .join(', ')}
              </span>
            </div>
            <div className="rounded bg-[var(--bg-subtle)] p-2.5">
              <strong>Queries:</strong>
              <ul className="mt-1 list-disc pl-5">
                {currentExample.queries.map((q, idx) => (
                  <li key={idx}>{q}</li>
                ))}
              </ul>
            </div>
            <div className="flex flex-wrap gap-2 pt-1">
              {currentExample.retrieved.map((r) => (
                <div
                  key={r.chunk_id}
                  className="flex items-center gap-2 rounded border border-[var(--border-subtle)] bg-[var(--bg-surface)] px-2 py-1"
                >
                  <CitationChip chunkId={r.chunk_id} onSelect={setSelectedChunkId} />
                  <span className="font-mono text-[11px] text-[var(--text-muted)]">
                    rrf={formatNumber(r.score, 3)} | d#{r.dense_rank ?? '—'} | b#
                    {r.bm25_rank ?? '—'}
                  </span>
                </div>
              ))}
            </div>
          </div>
          <SourceCaption
            title="Saved Retrieval Example"
            sourceFile={examples.data.source_file}
            n="24 saved query contexts"
            caveat="Click any chunk id to inspect full text and local-only redistribution flags."
          />
        </Card>
      ) : null}

      {gold.data ? (
        <Card>
          <div className="mb-2 flex items-center justify-between">
            <h2 className="text-base font-semibold">
              Gold Retrieval Set Status (Draft / Unverified)
            </h2>
            <Badge tone="warn">
              {gold.data.n_verified_by_human} of {gold.data.total_questions} human-verified
            </Badge>
          </div>
          <p className="text-xs text-[var(--warn-text)]">{gold.data.warning}</p>
        </Card>
      ) : null}

      <ChunkDrawer chunkId={selectedChunkId} onClose={() => setSelectedChunkId(null)} />
    </div>
  );
}
