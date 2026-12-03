import { useState } from 'react';
import JSZip from 'jszip';
import { Archive, Download, FileSpreadsheet, Image } from 'lucide-react';
import { API_BASE } from '../api/client';
import {
  useAccuracy,
  useAttributionStability,
  useChunks,
  useFigures,
  useOverview,
  usePairwise,
  useRelevance,
  useReport,
  useRetrievalMetrics,
  useUncertainty,
} from '../api/hooks';
import { SourceCaption } from '../components/SourceCaption';
import { Badge, Button, Card } from '../design/primitives';
import { toShareableCsv } from '../lib/csv';
import { downloadBlob, downloadText } from '../lib/download';

export function ExportPage() {
  const overview = useOverview();
  const acc = useAccuracy();
  const pair = usePairwise();
  const unc = useUncertainty();
  const stab = useAttributionStability();
  const ret = useRetrievalMetrics();
  const rel = useRelevance();
  const chunks = useChunks();
  const figures = useFigures();
  const report = useReport();
  const [status, setStatus] = useState<string | null>(null);

  const downloadTable = <T extends Record<string, unknown>>(
    rows: T[] | undefined,
    sourceFile: string,
    filename: string,
  ) => {
    if (!rows?.length) return;
    const keys = Object.keys(rows[0]!);
    const cols = keys.map((k) => ({ key: k, header: k }));
    const res = toShareableCsv(rows as (T & { local_only?: boolean })[], cols, sourceFile);
    downloadText(res.csv, filename);
    setStatus(`Downloaded ${filename} (${res.includedCount} rows, source: ${sourceFile}).`);
  };

  const buildBundleZip = async () => {
    const zip = new JSZip();
    const manifest: string[] = [
      'EngineIQ Shareable Results Bundle',
      'Excluded: 27 local_only KB chunks from PHM08 & C-MAPSS README due to unverified license.',
      '',
    ];

    const addCsv = <T extends Record<string, unknown>>(
      name: string,
      rows: T[] | undefined,
      source: string,
    ) => {
      if (!rows?.length) return;
      const keys = Object.keys(rows[0]!);
      const res = toShareableCsv(
        rows as (T & { local_only?: boolean })[],
        keys.map((k) => ({ key: k, header: k })),
        source,
      );
      zip.file(name, res.csv);
      manifest.push(
        `${name} <- ${source} (rows: ${res.includedCount}, local-only excluded: ${res.excludedLocalCount})`,
      );
    };

    addCsv('three_axis.csv', overview.data?.three_axis, 'results/phase12/three_axis.csv');
    addCsv('accuracy_table.csv', acc.data?.summary, 'results/phase5/accuracy_table.csv');
    addCsv('pairwise_tests.csv', pair.data?.rows, 'results/phase5/pairwise_tests.csv');
    addCsv('uncertainty_table.csv', unc.data?.summary, 'results/phase6/uncertainty_table.csv');
    addCsv('attribution_stability.csv', stab.data?.rows, 'results/phase7/stability.csv');
    addCsv('retrieval_metrics.csv', ret.data?.metrics, 'results/phase9/retrieval_metrics.csv');
    addCsv('relevance_summary.csv', rel.data?.rows, 'results/phase11/relevance_summary.csv');
    addCsv(
      'shareable_kb_chunks.csv',
      chunks.data?.chunks.map((c) => ({
        chunk_id: c.chunk_id,
        doc_id: c.doc_id,
        title: c.title,
        license: c.license,
        local_only: c.local_only,
        text: c.text,
      })),
      'data/knowledge_base/processed/chunks.jsonl',
    );
    if (report.data?.markdown) {
      zip.file('RESULTS.md', report.data.markdown);
      manifest.push('RESULTS.md <- RESULTS.md');
    }
    zip.file('MANIFEST.txt', manifest.join('\n'));
    const blob = await zip.generateAsync({ type: 'blob' });
    downloadBlob(blob, 'engineiq_shareable_results_bundle.zip');
    setStatus(
      'Built engineiq_shareable_results_bundle.zip (27 local-only KB chunks strictly excluded).',
    );
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Export Results & Figures</h1>
          <p className="text-sm text-[var(--text-muted)]">
            Every CSV embeds its exact repository source file; all 27 local-only KB chunks are
            excluded from exports and bundles.
          </p>
        </div>
        <Button variant="primary" onClick={() => void buildBundleZip()}>
          <Archive className="h-4 w-4" aria-hidden="true" />
          Download Shareable ZIP Bundle
        </Button>
      </div>

      {status ? (
        <div
          role="status"
          className="rounded border border-[var(--ok-border)] bg-[var(--ok-bg)] px-3 py-2 text-xs text-[var(--ok-text)]"
        >
          {status}
        </div>
      ) : null}

      <Card>
        <h2 className="mb-3 text-base font-semibold">
          Shareable CSV Tables (With Embedded Source Path)
        </h2>
        <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-3 text-xs">
          {[
            {
              label: 'Three-Axis Comparison',
              file: 'three_axis.csv',
              src: 'results/phase12/three_axis.csv',
              rows: overview.data?.three_axis as Record<string, unknown>[] | undefined,
            },
            {
              label: 'Accuracy Summary',
              file: 'accuracy_table.csv',
              src: 'results/phase5/accuracy_table.csv',
              rows: acc.data?.summary as Record<string, unknown>[] | undefined,
            },
            {
              label: 'Pairwise Bootstrap Tests',
              file: 'pairwise_tests.csv',
              src: 'results/phase5/pairwise_tests.csv',
              rows: pair.data?.rows as Record<string, unknown>[] | undefined,
            },
            {
              label: 'Uncertainty Calibration',
              file: 'uncertainty_table.csv',
              src: 'results/phase6/uncertainty_table.csv',
              rows: unc.data?.summary as Record<string, unknown>[] | undefined,
            },
            {
              label: 'Attribution Stability',
              file: 'stability.csv',
              src: 'results/phase7/stability.csv',
              rows: stab.data?.rows as Record<string, unknown>[] | undefined,
            },
            {
              label: 'Retrieval Metrics',
              file: 'retrieval_metrics.csv',
              src: 'results/phase9/retrieval_metrics.csv',
              rows: ret.data?.metrics as Record<string, unknown>[] | undefined,
            },
            {
              label: 'Relevance Summary',
              file: 'relevance_summary.csv',
              src: 'results/phase11/relevance_summary.csv',
              rows: rel.data?.rows as Record<string, unknown>[] | undefined,
            },
          ].map((item) => (
            <div
              key={item.file}
              className="flex items-center justify-between gap-2 rounded border border-[var(--border-subtle)] p-2.5"
            >
              <div>
                <div className="flex items-center gap-1.5 font-semibold">
                  <FileSpreadsheet
                    className="h-3.5 w-3.5 text-[var(--accent)]"
                    aria-hidden="true"
                  />
                  {item.label}
                </div>
                <div className="font-mono text-[11px] text-[var(--text-muted)]">{item.src}</div>
              </div>
              <Button
                size="sm"
                disabled={!item.rows?.length}
                onClick={() => downloadTable(item.rows, item.src, item.file)}
              >
                <Download className="h-3.5 w-3.5" aria-hidden="true" />
                CSV
              </Button>
            </div>
          ))}
        </div>
        <SourceCaption
          title="Shareable Table Export Directory"
          sourceFile="results/phase5..phase12"
          caveat="All 27 local_only KB chunks (PHM08 & C-MAPSS README) are excluded automatically."
        />
      </Card>

      {figures.data ? (
        <Card>
          <h2 className="mb-3 text-base font-semibold">
            Saved Publication PNG Figures (Whitelisted)
          </h2>
          <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3 text-xs">
            {figures.data.figures.map((f) => (
              <a
                key={f.id}
                href={`${API_BASE}/v1/figures/${f.id}`}
                download={`${f.id}.png`}
                className="flex items-center justify-between rounded border border-[var(--border-subtle)] p-2.5 hover:bg-[var(--bg-subtle)]"
              >
                <div>
                  <div className="flex items-center gap-1.5 font-medium">
                    <Image className="h-3.5 w-3.5 text-[var(--accent)]" aria-hidden="true" />
                    {f.title}
                  </div>
                  <div className="font-mono text-[11px] text-[var(--text-muted)]">
                    {f.source_file}
                  </div>
                </div>
                <Badge tone="neutral">PNG</Badge>
              </a>
            ))}
          </div>
          <SourceCaption
            title="Server-Served Whitelisted PNGs"
            sourceFile={figures.data.source_file}
            n={`${figures.data.figures.length} figures`}
            caveat="Served via whitelisted IDs; no path traversal accepted."
          />
        </Card>
      ) : null}
    </div>
  );
}
