import { CheckCircle2, ShieldCheck, XCircle } from 'lucide-react';
import { useMeta, useVerify } from '../api/hooks';
import { SourceCaption } from '../components/SourceCaption';
import { ErrorState, LoadingState } from '../components/StateViews';
import { Badge, Card } from '../design/primitives';

export function VerificationPage() {
  const verify = useVerify();
  const meta = useMeta();

  if (verify.isLoading) return <LoadingState label="Verifying artifacts..." />;
  if (verify.isError) {
    return (
      <ErrorState error={verify.error} endpoint="/v1/verify" onRetry={() => verify.refetch()} />
    );
  }
  const d = verify.data!;
  const allOk = d.n_ok === d.n_total && d.openapi_v4_present;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Verification & File Integrity</h1>
          <p className="text-sm text-[var(--text-muted)]">
            Live verification of required artifacts, counts, API health, and OpenAPI v0.4.0
            contract.
          </p>
        </div>
        <Badge tone={allOk ? 'ok' : 'crit'}>
          <ShieldCheck className="h-4 w-4" aria-hidden="true" />
          {allOk ? 'ALL CHECKS GREEN' : 'MISSING ARTIFACTS'}
        </Badge>
      </div>

      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Card>
          <p className="text-xs text-[var(--text-muted)]">Required UI Files</p>
          <p className="mt-1 font-mono text-2xl font-bold tabular-nums">
            {d.n_ok} / {d.n_total}
          </p>
        </Card>
        <Card>
          <p className="text-xs text-[var(--text-muted)]">Knowledge Base Chunks</p>
          <p className="mt-1 font-mono text-2xl font-bold tabular-nums">{d.kb_chunks}</p>
          <p className="text-xs text-[var(--text-muted)]">
            {d.kb_chunks_shared} shared + {d.kb_chunks_local} local-only
          </p>
        </Card>
        <Card>
          <p className="text-xs text-[var(--text-muted)]">Saved Explanations</p>
          <p className="mt-1 font-mono text-2xl font-bold tabular-nums">{d.saved_explanations}</p>
        </Card>
        <Card>
          <p className="text-xs text-[var(--text-muted)]">Neural Training Logs</p>
          <p className="mt-1 font-mono text-2xl font-bold tabular-nums">{d.training_logs}</p>
        </Card>
      </div>

      <Card>
        <h2 className="text-sm font-semibold">API, OpenAPI & Reproducibility Status</h2>
        <div className="mt-2 grid gap-2 text-xs sm:grid-cols-2">
          <div>
            <strong>API Version:</strong> <code className="font-mono">{d.api_version}</code> (
            {d.api_status})
          </div>
          <div>
            <strong>OpenAPI v0.4.0 Snapshot:</strong>{' '}
            {d.openapi_v4_present ? 'docs/openapi_v0.4.0.json present' : 'MISSING'}
          </div>
          <div className="sm:col-span-2">
            <strong>Baseline Test Note:</strong> {d.test_suite_note}
          </div>
          {meta.data?.git_sha ? (
            <div className="sm:col-span-2">
              <strong>Git HEAD:</strong> <code className="font-mono">{meta.data.git_sha}</code>
            </div>
          ) : null}
        </div>
      </Card>

      <Card>
        <h2 className="mb-3 text-sm font-semibold">
          Required Artifact Checklist ({d.n_total} files)
        </h2>
        <div
          tabIndex={0}
          role="region"
          aria-label="Required artifact checklist table"
          className="max-h-[480px] overflow-auto rounded border border-[var(--border-subtle)]"
        >
          <table className="w-full border-collapse text-left text-xs tabular-nums">
            <thead className="sticky top-0 bg-[var(--bg-subtle)] text-[var(--text-secondary)]">
              <tr>
                <th className="border-b border-[var(--border-subtle)] px-3 py-2">Status</th>
                <th className="border-b border-[var(--border-subtle)] px-3 py-2">File Path</th>
                <th className="border-b border-[var(--border-subtle)] px-3 py-2">Description</th>
                <th className="border-b border-[var(--border-subtle)] px-3 py-2 text-right">
                  Size (B)
                </th>
                <th className="border-b border-[var(--border-subtle)] px-3 py-2">Modified (UTC)</th>
              </tr>
            </thead>
            <tbody>
              {d.files.map((f) => (
                <tr key={f.path} className="border-b border-[var(--border-subtle)] last:border-b-0">
                  <td className="px-3 py-1.5">
                    {f.status === 'OK' ? (
                      <Badge tone="ok">
                        <CheckCircle2 className="h-3 w-3" aria-hidden="true" />
                        OK
                      </Badge>
                    ) : (
                      <Badge tone="crit">
                        <XCircle className="h-3 w-3" aria-hidden="true" />
                        MISSING
                      </Badge>
                    )}
                  </td>
                  <td className="px-3 py-1.5 font-mono">{f.path}</td>
                  <td className="px-3 py-1.5 text-[var(--text-secondary)]">{f.label}</td>
                  <td className="px-3 py-1.5 text-right font-mono">{f.bytes}</td>
                  <td className="px-3 py-1.5 font-mono text-[var(--text-muted)]">
                    {f.mtime_utc ?? '—'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <SourceCaption
          title="Artifact Verification Manifest"
          sourceFile={d.source_file}
          n={`${d.n_ok} of ${d.n_total} files present`}
          caveat="Checks file existence and KB/log counts; run `python tasks.py test` locally for live unit/integration assertion checks."
        />
      </Card>
    </div>
  );
}
