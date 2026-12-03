import { useCallback, useEffect, useState } from 'react';
import { ChevronLeft, ChevronRight, Save } from 'lucide-react';
import { apiGet } from '../api/client';
import { useSaveSpotCheck, useSpotCheck } from '../api/hooks';
import { ExplainResponseSchema, type ExplainData } from '../api/zod';
import { StatusChip } from '../components/Badges';
import { ChunkDrawer, CitationChip } from '../components/ChunkDrawer';
import { SourceCaption } from '../components/SourceCaption';
import { ErrorState, LoadingState } from '../components/StateViews';
import { Badge, Button, Card } from '../design/primitives';

export function SpotCheckPage() {
  const sc = useSpotCheck();
  const saveMut = useSaveSpotCheck();
  const [idx, setIdx] = useState(0);
  const [rating, setRating] = useState<'' | 'yes' | 'no'>('');
  const [notes, setNotes] = useState('');
  const [loadedExp, setLoadedExp] = useState<ExplainData | null>(null);
  const [drawerChunkId, setDrawerChunkId] = useState<string | null>(null);
  const [savedToast, setSavedToast] = useState<string | null>(null);

  const row = sc.data?.rows[idx];

  useEffect(() => {
    if (!row) return;
    setRating(
      row.reasoning_acceptable === 'yes' || row.reasoning_acceptable === 'no'
        ? row.reasoning_acceptable
        : '',
    );
    setNotes(row.notes ?? '');
    setSavedToast(null);
    apiGet(`/v1/explanations/${row.dataset}/${row.model}/42/${row.unit_id}`, ExplainResponseSchema)
      .then(setLoadedExp)
      .catch(() => setLoadedExp(null));
  }, [row]);

  const handleSave = useCallback(
    async (overrideRating?: '' | 'yes' | 'no') => {
      if (!row) return;
      const targetRating = overrideRating ?? rating;
      const res = await saveMut.mutateAsync({
        file: row.file,
        reasoning_acceptable: targetRating,
        notes,
      });
      setSavedToast(`Saved ${res.row.file} (${res.n_rated} of ${res.total} rated).`);
    },
    [row, rating, notes, saveMut],
  );

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const tag = (e.target as HTMLElement)?.tagName;
      if (tag === 'TEXTAREA' || tag === 'INPUT') return;
      if (e.key === 'ArrowRight' || e.key.toLowerCase() === 'j') {
        setIdx((i) => Math.min((sc.data?.rows.length ?? 1) - 1, i + 1));
      } else if (e.key === 'ArrowLeft' || e.key.toLowerCase() === 'k') {
        setIdx((i) => Math.max(0, i - 1));
      } else if (e.key.toLowerCase() === 'y') {
        setRating('yes');
      } else if (e.key.toLowerCase() === 'n') {
        setRating('no');
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [sc.data]);

  if (sc.isLoading) return <LoadingState label="Loading spot-check queue..." />;
  if (sc.isError) {
    return <ErrorState error={sc.error} endpoint="/v1/spot-check" onRetry={() => sc.refetch()} />;
  }

  const total = sc.data!.total;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Human Spot-Check Workflow</h1>
          <p className="text-sm text-[var(--text-muted)]">
            Rate saved explanations alongside cited KB chunks. Shortcuts: <kbd>Y</kbd> = yes,{' '}
            <kbd>N</kbd> = no, <kbd>←</kbd>/<kbd>→</kbd> = prev/next.
          </p>
        </div>
        <Badge tone={sc.data!.n_rated === total ? 'ok' : 'warn'}>
          {sc.data!.n_rated} of {total} rated
        </Badge>
      </div>

      {row ? (
        <div className="grid gap-4 lg:grid-cols-2">
          <Card className="space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <span className="font-mono text-sm font-bold">{row.file}</span>
                <StatusChip status={row.status} />
              </div>
              <div className="flex items-center gap-1">
                <Button
                  size="sm"
                  disabled={idx <= 0}
                  onClick={() => setIdx((i) => Math.max(0, i - 1))}
                  aria-label="Previous explanation"
                >
                  <ChevronLeft className="h-4 w-4" aria-hidden="true" />
                </Button>
                <span className="px-2 font-mono text-xs tabular-nums">
                  {idx + 1} / {total}
                </span>
                <Button
                  size="sm"
                  disabled={idx >= total - 1}
                  onClick={() => setIdx((i) => Math.min(total - 1, i + 1))}
                  aria-label="Next explanation"
                >
                  <ChevronRight className="h-4 w-4" aria-hidden="true" />
                </Button>
              </div>
            </div>

            <p className="rounded bg-[var(--bg-subtle)] p-3 text-sm">{row.summary}</p>

            {loadedExp ? (
              <div className="space-y-2 text-xs">
                <h2 className="font-semibold text-[var(--text-muted)]">Findings & Citations</h2>
                {loadedExp.explanation.findings.map((f, i) => (
                  <div key={i} className="rounded border border-[var(--border-subtle)] p-2.5">
                    <p>{f.claim}</p>
                    <div className="mt-1.5 flex flex-wrap gap-1">
                      {f.citations.map((cid) => (
                        <CitationChip key={cid} chunkId={cid} onSelect={setDrawerChunkId} />
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            ) : null}

            <div className="space-y-3 border-t border-[var(--border-subtle)] pt-3">
              <div className="flex flex-wrap items-center gap-2 text-xs">
                <span className="font-semibold">Reasoning acceptable:</span>
                {(['yes', 'no', ''] as const).map((opt) => (
                  <Button
                    key={opt || 'unset'}
                    size="sm"
                    variant={rating === opt ? 'primary' : 'secondary'}
                    onClick={() => setRating(opt)}
                  >
                    {opt === '' ? 'Unrated' : opt.toUpperCase()}
                  </Button>
                ))}
              </div>
              <label className="block text-xs">
                <span className="font-medium">Reviewer notes</span>
                <textarea
                  rows={2}
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  className="mt-1 w-full rounded border border-[var(--border-strong)] bg-[var(--bg-canvas)] p-2 text-xs"
                  placeholder="Optional mechanical/grounding observations..."
                />
              </label>
              <div className="flex items-center gap-3">
                <Button
                  variant="primary"
                  disabled={saveMut.isPending}
                  onClick={() => void handleSave()}
                >
                  <Save className="h-3.5 w-3.5" aria-hidden="true" />
                  Save Rating
                </Button>
                {savedToast ? (
                  <span className="text-xs text-[var(--ok-text)]">{savedToast}</span>
                ) : null}
              </div>
            </div>
          </Card>

          <Card>
            <h2 className="mb-2 text-sm font-semibold">Cited KB Evidence Excerpts</h2>
            {loadedExp?.explanation.citations.length ? (
              <div className="space-y-2 text-xs">
                {loadedExp.explanation.citations.map((c) => (
                  <div
                    key={c.chunk_id}
                    className="rounded border border-[var(--border-subtle)] p-2.5"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <CitationChip chunkId={c.chunk_id} onSelect={setDrawerChunkId} />
                      <span className="font-mono text-[11px] text-[var(--text-muted)]">
                        {c.license}
                      </span>
                    </div>
                    <p className="mt-1 font-medium">{c.title}</p>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-xs text-[var(--text-muted)]">
                No citations present (e.g. abstained).
              </p>
            )}
            <SourceCaption
              title="Spot-check file"
              sourceFile={sc.data!.source_file}
              caveat="Creates spot_check_before_edit.csv backup before first write; updates only the selected row."
            />
          </Card>
        </div>
      ) : null}

      <ChunkDrawer chunkId={drawerChunkId} onClose={() => setDrawerChunkId(null)} />
    </div>
  );
}
