export function SourceCaption({
  title,
  sourceFile,
  caveat,
  n,
}: {
  title: string;
  sourceFile: string;
  caveat: string;
  n?: string;
}) {
  return (
    <figcaption className="mt-2 rounded border border-[var(--border-subtle)] bg-[var(--bg-subtle)] px-3 py-2 text-xs text-[var(--text-secondary)]">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="font-medium text-[var(--text-primary)]">{title}</span>
        <div className="flex flex-wrap items-center gap-2">
          {n ? (
            <span className="rounded bg-[var(--bg-surface)] px-1.5 py-0.5 font-mono text-[11px] text-[var(--text-muted)]">
              {n}
            </span>
          ) : null}
          <code className="rounded bg-[var(--bg-surface)] px-1.5 py-0.5 font-mono text-[11px] text-[var(--text-muted)]">
            source: {sourceFile}
          </code>
        </div>
      </div>
      <p className="mt-1 text-[11px] text-[var(--text-muted)]">Caveat: {caveat}</p>
    </figcaption>
  );
}
