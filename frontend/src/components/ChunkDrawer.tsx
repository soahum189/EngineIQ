import * as Dialog from '@radix-ui/react-dialog';
import { ExternalLink, Lock, X } from 'lucide-react';
import { useChunk } from '../api/hooks';
import { Badge, Button } from '../design/primitives';
import { ErrorState, LoadingState } from './StateViews';

export function CitationChip({
  chunkId,
  onSelect,
}: {
  chunkId: string;
  onSelect: (id: string) => void;
}) {
  return (
    <button
      type="button"
      onClick={() => onSelect(chunkId)}
      className="inline-flex items-center gap-1 rounded border border-[var(--border-strong)] bg-[var(--bg-subtle)] px-2 py-0.5 font-mono text-xs text-[var(--accent)] hover:bg-[var(--accent-soft)]"
    >
      <span>{chunkId}</span>
    </button>
  );
}

export function ChunkDrawer({ chunkId, onClose }: { chunkId: string | null; onClose: () => void }) {
  const query = useChunk(chunkId);

  return (
    <Dialog.Root open={Boolean(chunkId)} onOpenChange={(open) => !open && onClose()}>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-40 bg-black/40" />
        <Dialog.Content
          aria-describedby={undefined}
          className="fixed right-0 top-0 z-50 flex h-full w-full max-w-xl flex-col border-l border-[var(--border-strong)] bg-[var(--bg-surface)] p-5 shadow-2xl"
        >
          <div className="flex items-start justify-between gap-3 border-b border-[var(--border-subtle)] pb-3">
            <div>
              <Dialog.Title className="font-mono text-sm font-semibold text-[var(--text-primary)]">
                {chunkId ?? 'Knowledge Base Chunk'}
              </Dialog.Title>
              {query.data ? (
                <p className="mt-0.5 text-xs text-[var(--text-muted)]">
                  {query.data.title} {query.data.page ? `— p. ${query.data.page}` : ''}
                </p>
              ) : null}
            </div>
            <Dialog.Close asChild>
              <Button size="sm" variant="ghost" aria-label="Close chunk drawer">
                <X className="h-4 w-4" aria-hidden="true" />
              </Button>
            </Dialog.Close>
          </div>

          <div className="mt-4 flex-1 space-y-4 overflow-y-auto pr-1 text-sm">
            {query.isLoading ? <LoadingState label="Loading chunk details..." /> : null}
            {query.isError ? (
              <ErrorState
                error={query.error}
                endpoint={`/v1/chunks/${chunkId}`}
                onRetry={() => query.refetch()}
              />
            ) : null}
            {query.data ? (
              <>
                <div className="flex flex-wrap gap-1.5">
                  <Badge tone="neutral">{query.data.doc_id}</Badge>
                  <Badge tone="neutral">{query.data.n_tokens} tokens</Badge>
                  <Badge tone="info">{query.data.license}</Badge>
                  {query.data.local_only ? (
                    <Badge tone="warn">
                      <Lock className="h-3 w-3" aria-hidden="true" />
                      Local only (excluded from exports)
                    </Badge>
                  ) : null}
                </div>

                {query.data.source_url && query.data.source_url.startsWith('http') ? (
                  <p className="text-xs text-[var(--text-muted)]">
                    Source URL:{' '}
                    <span className="inline-flex items-center gap-1 font-mono break-all">
                      {query.data.source_url}
                      <ExternalLink className="h-3 w-3 shrink-0" aria-hidden="true" />
                    </span>
                  </p>
                ) : (
                  <p className="text-xs text-[var(--text-muted)]">
                    Source: {query.data.source_url}
                  </p>
                )}

                <div className="rounded-md border border-[var(--border-subtle)] bg-[var(--bg-subtle)] p-3 font-sans text-sm leading-relaxed text-[var(--text-primary)] whitespace-pre-wrap">
                  {query.data.text}
                </div>

                <div className="space-y-1 text-xs text-[var(--text-muted)]">
                  <div>
                    <strong>Sensors:</strong>{' '}
                    {query.data.sensor_tags?.length ? query.data.sensor_tags.join(', ') : 'none'}
                  </div>
                  <div>
                    <strong>Components:</strong>{' '}
                    {query.data.component_tags?.length
                      ? query.data.component_tags.join(', ')
                      : 'none'}
                  </div>
                  <div>
                    <strong>Fault modes:</strong>{' '}
                    {query.data.fault_mode_tags?.length
                      ? query.data.fault_mode_tags.join(', ')
                      : 'none'}
                  </div>
                </div>
              </>
            ) : null}
          </div>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
