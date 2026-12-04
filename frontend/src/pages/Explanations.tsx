import { useEffect, useRef, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { CheckCircle2, Clock, Info, ShieldAlert, Sparkles, XCircle } from 'lucide-react';
import { apiGet, apiPost, ApiError } from '../api/client';
import { useEngines, useExplanationsList, useExplanationsSummary, usePredict } from '../api/hooks';
import { ExplainResponseSchema, type ExplainData } from '../api/zod';
import { HealthBadge, IntervalValue, StatusChip } from '../components/Badges';
import { ChunkDrawer, CitationChip } from '../components/ChunkDrawer';
import { NOTICE_C_TEXT } from '../components/Notices';
import { SourceCaption } from '../components/SourceCaption';
import { ErrorState, LoadingState } from '../components/StateViews';
import { Badge, Button, Card, InfoTooltip } from '../design/primitives';
import { getModelLabel, MODEL_ORDER } from '../design/theme';
import { formatNumber, signToWords } from '../lib/format';

const R_RULES = [
  { id: 'R1', label: 'Valid structured JSON matches output schema' },
  { id: 'R2', label: 'Each finding cites at least one supporting chunk' },
  { id: 'R3', label: 'All cited chunk IDs exist in the KB index' },
  { id: 'R4', label: 'All cited chunk IDs appear in this query’s retrieved set' },
  { id: 'R5', label: 'Every numeric RUL or sensor value matches prediction/evidence' },
  { id: 'R6', label: 'Mandatory disclaimer intact and no unverified fault claims' },
  { id: 'R7', label: 'Status and caveats respect evidence boundaries' },
];

export function ExplanationsPage() {
  const [sp, setSp] = useSearchParams();
  const dataset = sp.get('dataset') === 'FD003' ? 'FD003' : 'FD001';
  const model = ['lstm', 'gru', 'cnn_lstm', 'lightgbm'].includes(sp.get('model') ?? '')
    ? sp.get('model')!
    : 'gru';
  const seed = Number(sp.get('seed')) || 42;
  const unitId = Number(sp.get('unit')) || 10;

  const setParams = (updates: Record<string, string | number>) => {
    const next = new URLSearchParams(sp);
    for (const [k, v] of Object.entries(updates)) next.set(k, String(v));
    setSp(next);
  };

  const engines = useEngines(dataset);
  const pred = usePredict(dataset, model, unitId, seed);
  const savedList = useExplanationsList();
  const summary = useExplanationsSummary();

  const [explainState, setExplainState] = useState<
    | { kind: 'idle' }
    | { kind: 'generating'; elapsedS: number }
    | { kind: 'ready'; data: ExplainData }
    | { kind: '503'; detail: string }
    | { kind: 'error'; detail: string }
  >({ kind: 'idle' });

  const [highlightedChunk, setHighlightedChunk] = useState<string | null>(null);
  const [drawerChunkId, setDrawerChunkId] = useState<string | null>(null);
  const [statusFilter, setStatusFilter] = useState('');
  const [promptFilter, setPromptFilter] = useState('');
  const abortRef = useRef<AbortController | null>(null);
  const timerRef = useRef<number | null>(null);

  const savedSet = new Set(
    (savedList.data?.items ?? []).map((x) => `${x.dataset}_${x.model}_${x.seed}_${x.unit_id}`),
  );

  const stopTimer = () => {
    if (timerRef.current !== null) {
      window.clearInterval(timerRef.current);
      timerRef.current = null;
    }
  };

  const runExplain = async (useCache: boolean) => {
    if (explainState.kind === 'generating') return;
    abortRef.current?.abort();
    const ctrl = new AbortController();
    abortRef.current = ctrl;
    const timeoutId = window.setTimeout(() => ctrl.abort(), 300_000);
    const startMs = Date.now();
    setExplainState({ kind: 'generating', elapsedS: 0 });
    stopTimer();
    timerRef.current = window.setInterval(() => {
      setExplainState((prev) =>
        prev.kind === 'generating'
          ? { kind: 'generating', elapsedS: Math.floor((Date.now() - startMs) / 1000) }
          : prev,
      );
    }, 1000);

    try {
      const data = await apiPost(
        '/v1/explain',
        { dataset, model, unit_id: unitId, seed, use_cache: useCache },
        ExplainResponseSchema,
        ctrl.signal,
      );
      stopTimer();
      window.clearTimeout(timeoutId);
      setExplainState({ kind: 'ready', data });
      void savedList.refetch();
    } catch (err) {
      stopTimer();
      window.clearTimeout(timeoutId);
      if (err instanceof DOMException && err.name === 'AbortError') {
        setExplainState({ kind: 'idle' });
        return;
      }
      if (err instanceof ApiError && err.status === 503) {
        setExplainState({ kind: '503', detail: err.detail });
        return;
      }
      setExplainState({
        kind: 'error',
        detail: err instanceof Error ? err.message : String(err),
      });
    }
  };

  // Auto-load saved explanation cache whenever selection matches an existing saved artifact
  const selectionKey = `${dataset}_${model}_${seed}_${unitId}`;
  useEffect(() => {
    let active = true;
    abortRef.current?.abort();
    stopTimer();
    if (!savedSet.has(selectionKey)) {
      setExplainState({ kind: 'idle' });
      return;
    }
    const ctrl = new AbortController();
    apiGet(
      `/v1/explanations/${dataset}/${model}/${seed}/${unitId}`,
      ExplainResponseSchema,
      ctrl.signal,
    )
      .then((parsed) => {
        if (active) setExplainState({ kind: 'ready', data: parsed });
      })
      .catch(() => {
        // leave idle if uncached
      });
    return () => {
      active = false;
      ctrl.abort();
      stopTimer();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectionKey, savedList.data]);

  const cancelGeneration = () => {
    abortRef.current?.abort();
    stopTimer();
    setExplainState({ kind: 'idle' });
  };

  const filteredGallery = (summary.data?.rows ?? []).filter((r) => {
    if (statusFilter && r.status !== statusFilter) return false;
    if (promptFilter && r.prompt_version !== promptFilter) return false;
    return true;
  });
  const promptVersions = Array.from(
    new Set((summary.data?.rows ?? []).map((r) => r.prompt_version)),
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Explanations & Validator (R1–R7)</h1>
          <p className="text-sm text-[var(--text-muted)]">
            Live predictions with calibrated 90% intervals, cache-first grounded explanations, and
            saved gallery.
          </p>
        </div>
        <Link
          to="/explanations/spot-check"
          className="rounded-md bg-[var(--accent)] px-3 py-1.5 text-sm font-medium text-[var(--accent-contrast)] hover:opacity-90"
        >
          Open Human Spot-Check Workflow
        </Link>
      </div>

      {/* Engine picker */}
      <Card>
        <div className="flex flex-wrap items-end gap-3 text-xs">
          <label className="flex flex-col gap-1">
            <span className="font-medium">Dataset</span>
            <select
              value={dataset}
              onChange={(e) => setParams({ dataset: e.target.value })}
              className="rounded border border-[var(--border-strong)] bg-[var(--bg-surface)] px-2.5 py-1.5"
            >
              <option value="FD001">FD001</option>
              <option value="FD003">FD003</option>
            </select>
          </label>
          <label className="flex flex-col gap-1">
            <span className="font-medium">Model</span>
            <select
              value={model}
              onChange={(e) => setParams({ model: e.target.value })}
              className="rounded border border-[var(--border-strong)] bg-[var(--bg-surface)] px-2.5 py-1.5"
            >
              {MODEL_ORDER.map((m) => (
                <option key={m} value={m}>
                  {getModelLabel(m)}
                </option>
              ))}
            </select>
          </label>
          <label className="flex flex-col gap-1">
            <span className="font-medium">Test Engine Unit</span>
            <select
              value={unitId}
              onChange={(e) => setParams({ unit: e.target.value })}
              className="rounded border border-[var(--border-strong)] bg-[var(--bg-surface)] px-2.5 py-1.5 font-mono"
            >
              {(engines.data?.unit_ids ?? [10, 24, 34, 68, 81, 100]).map((u) => {
                const isSaved = savedSet.has(`${dataset}_${model}_${seed}_${u}`);
                return (
                  <option key={u} value={u}>
                    Unit {u} {isSaved ? '(saved cache)' : ''}
                  </option>
                );
              })}
            </select>
          </label>
          <Button
            variant="primary"
            disabled={explainState.kind === 'generating'}
            onClick={() => runExplain(true)}
          >
            <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
            Explain (Cache-first)
          </Button>
          <Button
            variant="secondary"
            disabled={explainState.kind === 'generating'}
            onClick={() => runExplain(false)}
          >
            Generate Fresh (No Cache)
          </Button>
        </div>
      </Card>

      {/* Prediction card (always available independently via /v1/predict) */}
      {pred.isLoading ? <LoadingState label="Computing live prediction and occlusion..." /> : null}
      {pred.isError ? (
        <ErrorState error={pred.error} endpoint="/v1/predict" onRetry={() => pred.refetch()} />
      ) : null}
      {pred.data ? (
        <Card>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex flex-wrap items-center gap-3">
              <h2 className="text-base font-semibold">
                Live Prediction — {pred.data.dataset} {getModelLabel(pred.data.model)} (seed{' '}
                {pred.data.seed}, unit {pred.data.unit_id})
              </h2>
              <HealthBadge state={pred.data.health_state} />
              {dataset === 'FD003' && model === 'lightgbm' ? (
                <InfoTooltip label="LightGBM FD003 live predictions can differ from saved results by 0.2 to 1.4 cycles depending on the machine.">
                  <span className="inline-flex cursor-help items-center gap-1 text-xs text-[var(--info-text)]">
                    <Info className="h-3.5 w-3.5" aria-hidden="true" />
                    FD003 LGBM note
                  </span>
                </InfoTooltip>
              ) : null}
            </div>
            <span className="font-mono text-xs text-[var(--text-muted)]">
              Official test label:{' '}
              <strong>{formatNumber(pred.data.official_true_rul, 1)} cycles</strong>
            </span>
          </div>

          <div className="mt-3 text-lg">
            <IntervalValue
              pred={pred.data.rul_pred}
              lo={pred.data.rul_lo}
              hi={pred.data.rul_hi}
              level={pred.data.interval_level}
            />
          </div>

          <div className="mt-3 grid gap-3 md:grid-cols-2">
            <div className="rounded bg-[var(--bg-subtle)] p-3 text-xs">
              <strong>Top-3 Local Occlusion Sensors:</strong>
              <ul className="mt-1.5 space-y-1 font-mono">
                {pred.data.top_sensors.map((s) => (
                  <li key={s.feature}>
                    {s.feature}: {formatNumber(s.delta_cycles, 2)} (
                    {signToWords(s.delta_cycles).text})
                  </li>
                ))}
              </ul>
            </div>
            <div className="rounded bg-[var(--bg-subtle)] p-3 text-xs">
              <strong>Service Calibration Notes:</strong>
              <ul className="mt-1.5 list-disc space-y-1 pl-4 text-[var(--text-secondary)]">
                {pred.data.notes.map((n, i) => (
                  <li key={i}>{n}</li>
                ))}
              </ul>
            </div>
          </div>
          <SourceCaption
            title="Live Prediction & Conformal Interval"
            sourceFile="POST /v1/predict"
            caveat="Displayed 90% interval always contains the point prediction; simulated data only."
          />
        </Card>
      ) : null}

      {/* Explanation states: generating / 503 / error / ready */}
      {explainState.kind === 'generating' ? (
        <Card className="border-[var(--info-border)] bg-[var(--info-bg)] text-[var(--info-text)]">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2.5 text-sm">
              <Clock className="h-4 w-4 animate-spin" aria-hidden="true" />
              <div>
                <strong>Generating grounded RAG explanation...</strong>{' '}
                <span className="font-mono tabular-nums">{explainState.elapsedS}s</span> (typical
                time: 2 to 10s cloud / 30 to 120s local CPU; timeout: 300s)
              </div>
            </div>
            <Button size="sm" variant="danger" onClick={cancelGeneration}>
              Cancel
            </Button>
          </div>
        </Card>
      ) : null}

      {explainState.kind === '503' ? (
        <Card className="border-[var(--warn-border)] bg-[var(--warn-bg)] text-[var(--warn-text)]">
          <div className="flex items-start gap-2.5 text-xs">
            <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0" aria-hidden="true" />
            <div>
              <h3 className="text-sm font-semibold">
                No Cached Explanation & No LLM Reachable (Normal 503 State)
              </h3>
              <p className="mt-1">{explainState.detail}</p>
              <p className="mt-1 font-mono">
                Live predictions above remain active. Configure a cloud key (`GEMINI_API_KEY`,
                `GROQ_API_KEY`, `OPENROUTER_API_KEY`, or `OPENAI_API_KEY`), start local Ollama
                (`ollama serve`), or pick a `(saved cache)` unit.
              </p>
            </div>
          </div>
        </Card>
      ) : null}

      {explainState.kind === 'error' ? (
        <ErrorState
          error={explainState.detail}
          endpoint="/v1/explain"
          onRetry={() => runExplain(true)}
        />
      ) : null}

      {explainState.kind === 'ready' ? (
        <div className="grid gap-4 lg:grid-cols-3">
          <Card className="lg:col-span-2 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <h2 className="text-base font-semibold">Grounded Explanation</h2>
                <StatusChip status={explainState.data.explanation.status} />
              </div>
              <span className="font-mono text-[11px] text-[var(--text-muted)]">
                {explainState.data.explanation.llm.provider} ·{' '}
                {explainState.data.explanation.llm.model} ·{' '}
                {explainState.data.explanation.llm.prompt_version ?? 'v4'} ·{' '}
                {explainState.data.explanation.llm.from_cache ? 'from cache' : 'live'} ·{' '}
                {explainState.data.explanation.validator.attempts ?? 1} attempt(s) ·{' '}
                {formatNumber(explainState.data.explanation.llm.latency_s, 1)}s
              </span>
            </div>

            {explainState.data.explanation.status === 'insufficient_evidence' ? (
              <Badge tone="warn">
                Abstained cleanly (`insufficient_evidence`) — retrieved context did not support a
                causal claim.
              </Badge>
            ) : null}

            {explainState.data.explanation.summary ? (
              <p className="rounded bg-[var(--bg-subtle)] p-3 text-sm font-medium text-[var(--text-primary)]">
                {explainState.data.explanation.summary}
              </p>
            ) : null}

            <div className="space-y-2">
              <h3 className="text-xs font-semibold uppercase tracking-wide text-[var(--text-muted)]">
                Findings & Inline Citations
              </h3>
              {explainState.data.explanation.findings.map((f, i) => (
                <div
                  key={i}
                  className="rounded border border-[var(--border-subtle)] bg-[var(--bg-canvas)] p-3 text-xs"
                >
                  <p className="text-[var(--text-primary)]">{f.claim}</p>
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {f.citations.map((cid) => (
                      <CitationChip
                        key={cid}
                        chunkId={cid}
                        onSelect={(id) => {
                          setHighlightedChunk(id);
                          setDrawerChunkId(id);
                        }}
                      />
                    ))}
                  </div>
                </div>
              ))}
            </div>

            {explainState.data.explanation.caveats.length ? (
              <div className="text-xs">
                <strong>Caveats:</strong>
                <ul className="mt-1 list-disc pl-5 text-[var(--text-secondary)]">
                  {explainState.data.explanation.caveats.map((c, idx) => (
                    <li key={idx}>{c}</li>
                  ))}
                </ul>
              </div>
            ) : null}

            <p className="text-[11px] text-[var(--text-muted)]">
              Disclaimer: {explainState.data.disclaimer}
            </p>
          </Card>

          <div className="space-y-4">
            <Card>
              <h2 className="text-sm font-semibold">Validator Checklist (R1–R7)</h2>
              <p className="mt-1 rounded border border-[var(--info-border)] bg-[var(--info-bg)] p-2 text-[11px] text-[var(--info-text)]">
                {NOTICE_C_TEXT}
              </p>
              <ul className="mt-3 space-y-1.5 text-xs">
                {R_RULES.map((rule) => {
                  const errMatch = explainState.data.explanation.validator.errors.find((e) =>
                    e.startsWith(rule.id),
                  );
                  const passed = explainState.data.explanation.validator.passed && !errMatch;
                  return (
                    <li key={rule.id} className="flex items-start gap-2">
                      {passed ? (
                        <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[var(--ok-text)]" />
                      ) : (
                        <XCircle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[var(--crit-text)]" />
                      )}
                      <div>
                        <span className="font-mono font-semibold">{rule.id}:</span> {rule.label}
                        {errMatch ? (
                          <p className="font-mono text-[11px] text-[var(--crit-text)]">
                            {errMatch}
                          </p>
                        ) : null}
                      </div>
                    </li>
                  );
                })}
              </ul>
            </Card>

            <Card>
              <h2 className="text-sm font-semibold">Retrieved Supporting Evidence</h2>
              <ul className="mt-2 space-y-1.5 text-xs">
                {explainState.data.explanation.retrieved.map((r) => (
                  <li
                    key={r.chunk_id}
                    className={`rounded border p-2 ${
                      highlightedChunk === r.chunk_id
                        ? 'border-[var(--accent)] bg-[var(--accent-soft)]'
                        : 'border-[var(--border-subtle)]'
                    }`}
                  >
                    <CitationChip chunkId={r.chunk_id} onSelect={setDrawerChunkId} />
                    <div className="mt-1 font-mono text-[11px] text-[var(--text-muted)]">
                      rrf={formatNumber(r.score, 3)} | dense#{r.dense_rank ?? '—'} | bm25#
                      {r.bm25_rank ?? '—'}
                    </div>
                  </li>
                ))}
              </ul>
            </Card>
          </div>
        </div>
      ) : null}

      {/* Saved Gallery + Failures */}
      {summary.data ? (
        <Card>
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-base font-semibold">
                Saved Explanations Gallery ({summary.data.total_saved} files; aggregate pass rate
                omitted)
              </h2>
              <p className="text-xs text-[var(--text-muted)]">{summary.data.unseen_eval_note}</p>
            </div>
            <div className="flex flex-wrap gap-2 text-xs">
              {Object.entries(summary.data.counts_by_status).map(([st, ct]) => (
                <Badge key={st} tone={st === 'ok' ? 'ok' : 'warn'}>
                  {st}: {ct}
                </Badge>
              ))}
              <select
                aria-label="Filter gallery status"
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
                className="rounded border border-[var(--border-strong)] bg-[var(--bg-surface)] px-2 py-1"
              >
                <option value="">All statuses</option>
                <option value="ok">ok</option>
                <option value="insufficient_evidence">insufficient_evidence</option>
              </select>
              <select
                aria-label="Filter gallery prompt"
                value={promptFilter}
                onChange={(e) => setPromptFilter(e.target.value)}
                className="rounded border border-[var(--border-strong)] bg-[var(--bg-surface)] px-2 py-1"
              >
                <option value="">All prompt versions</option>
                {promptVersions.map((pv) => (
                  <option key={pv} value={pv}>
                    {pv}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div
            tabIndex={0}
            role="region"
            aria-label="Saved explanations table"
            className="max-h-72 overflow-auto rounded border border-[var(--border-subtle)]"
          >
            <table className="w-full border-collapse text-left text-xs tabular-nums">
              <thead className="sticky top-0 bg-[var(--bg-subtle)]">
                <tr>
                  <th className="border-b border-[var(--border-subtle)] px-3 py-2">Unit</th>
                  <th className="border-b border-[var(--border-subtle)] px-3 py-2">Status</th>
                  <th className="border-b border-[var(--border-subtle)] px-3 py-2">Prompt</th>
                  <th className="border-b border-[var(--border-subtle)] px-3 py-2">Citations</th>
                  <th className="border-b border-[var(--border-subtle)] px-3 py-2">Summary</th>
                </tr>
              </thead>
              <tbody>
                {filteredGallery.map((r) => (
                  <tr
                    key={r.file}
                    onClick={() =>
                      setParams({
                        dataset: r.dataset,
                        model: r.model,
                        seed: r.seed,
                        unit: r.unit_id,
                      })
                    }
                    className="cursor-pointer border-b border-[var(--border-subtle)] hover:bg-[var(--bg-subtle)] last:border-b-0"
                  >
                    <td className="px-3 py-1.5 font-mono font-semibold text-[var(--accent)]">
                      {r.dataset} {r.model} u{r.unit_id}
                    </td>
                    <td className="px-3 py-1.5">
                      <StatusChip status={r.status} />
                    </td>
                    <td className="px-3 py-1.5 font-mono">{r.prompt_version}</td>
                    <td className="px-3 py-1.5 font-mono">{r.n_citations}</td>
                    <td className="px-3 py-1.5 text-[var(--text-secondary)]">{r.summary}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {summary.data.failures.length ? (
            <details className="mt-3 text-xs">
              <summary className="cursor-pointer font-medium text-[var(--crit-text)]">
                Logged Validation Failures Not Saved ({summary.data.failures.length} historical
                entries)
              </summary>
              <ul className="mt-2 space-y-1 rounded border border-[var(--border-subtle)] bg-[var(--bg-subtle)] p-2 font-mono text-[11px]">
                {summary.data.failures.map((fl, i) => (
                  <li key={i}>
                    {fl.dataset} {fl.model} seed {fl.seed} unit {fl.unit_id}:{' '}
                    {JSON.stringify((fl.validator as { errors?: unknown }).errors ?? [])}
                  </li>
                ))}
              </ul>
            </details>
          ) : null}

          <SourceCaption
            title="Saved & Failed Explanation Logs"
            sourceFile={`${summary.data.source_file}, results/phase10/failures.jsonl`}
            n={`${summary.data.total_saved} saved JSON artifacts`}
            caveat="Aggregate `summary.json` pass_rate is intentionally omitted because it mixes pre-fix debug runs."
          />
        </Card>
      ) : null}

      <ChunkDrawer chunkId={drawerChunkId} onClose={() => setDrawerChunkId(null)} />
    </div>
  );
}
