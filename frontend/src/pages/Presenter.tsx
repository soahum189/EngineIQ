import { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { ChevronLeft, ChevronRight, LogOut, Pause, Play, RotateCcw, Timer } from 'lucide-react';
import {
  useAccuracy,
  useAttributionComponents,
  useMeta,
  useOverview,
  useRelevance,
  useRetrievalMetrics,
  useRuns,
  useUncertainty,
} from '../api/hooks';
import { CalibrationPlot, ForestPlot } from '../charts/AxisCharts';
import { GroupedBarsChart } from '../charts/SeriesCharts';
import { Badge, Button, Card } from '../design/primitives';
import { getModelLabel, MODEL_ORDER } from '../design/theme';

export function PresenterPage() {
  const [slide, setSlide] = useState(0);
  const [sec, setSec] = useState(0);
  const [running, setRunning] = useState(true);

  const meta = useMeta();
  const ov = useOverview();
  const acc = useAccuracy('FD001', 'raw');
  const unc = useUncertainty('FD001');
  const attrComp = useAttributionComponents('FD001');
  const ret = useRetrievalMetrics();
  const rel = useRelevance();
  const runs = useRuns();

  useEffect(() => {
    if (!running) return;
    const id = window.setInterval(() => setSec((s) => s + 1), 1000);
    return () => window.clearInterval(id);
  }, [running]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'ArrowRight' || e.key === 'PageDown' || e.key === ' ') {
        e.preventDefault();
        setSlide((s) => Math.min(9, s + 1));
      } else if (e.key === 'ArrowLeft' || e.key === 'PageUp') {
        e.preventDefault();
        setSlide((s) => Math.max(0, s - 1));
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);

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
      const mr = rows.filter((r) => r.model === m);
      const noms = Array.from(new Set(mr.map((r) => r.nominal))).sort((a, b) => a - b);
      return {
        name: getModelLabel(m),
        model: m,
        points: noms.map((n) => {
          const sub = mr.filter((r) => Math.abs(r.nominal - n) < 1e-6);
          return {
            nominal: n,
            empirical: sub.reduce((a, b) => a + b.empirical, 0) / (sub.length || 1),
          };
        }),
      };
    });
  }, [unc.data]);

  const compPts = useMemo(() => {
    const rows = attrComp.data?.rows.filter((r) => r.model === 'gru') ?? [];
    return rows.sort((a, b) => b.importance_mean - a.importance_mean);
  }, [attrComp.data]);

  const relAll =
    rel.data?.rows.filter((x) => x.dataset === 'all' && x.metric === 'mean_label') ?? [];

  const slides = [
    {
      title: '1. Research Question & Problem',
      body: 'Does the model that predicts Remaining Useful Life (RUL) most accurately also provide the most trustworthy uncertainty intervals and most retrieval-compatible explanations — or do those three axes pull in different directions?',
      detail: ov.data?.headline ?? '',
    },
    {
      title: '2. Simulated Data: NASA C-MAPSS FD001 & FD003',
      body: 'FD001 models 1 fault mode (HPC degradation); FD003 models 2 fault modes (HPC + fan) without per-engine labels. Training RUL is capped at 125 cycles; 100 official test engines are evaluated per dataset against raw uncapped RUL up to 145 cycles.',
      detail: `Above cap: ${meta.data?.counts.map((c) => `${c.dataset}: ${c.n_test_above_cap}/100`).join(' | ') ?? '11/100, 15/100'}`,
    },
    {
      title: '3. Four Model Families & Reproducibility',
      body: 'We trained LSTM, GRU, 1D-CNN+LSTM, and deterministic quantile-capable LightGBM across 5 seeds (42–46) on both datasets — 40 full runs, 0 failed, minimum prediction SD 38.0 cycles (no collapsed runs).',
      detail: `Collapse check: ${runs.data?.n_collapsed ?? 0} collapsed across ${runs.data?.runs.length ?? 40} runs`,
    },
    {
      title: '4. Axis 1: Accuracy Null Result on Official Test',
      body: 'All four models achieve indistinguishable official-test RMSE (0 of 24 paired bootstrap CIs exclude zero). Three validation differences did not generalize to test.',
      visual: (
        <ForestPlot
          title="FD001 Test RMSE [95% CI]"
          points={forestPts}
          xAxisLabel="RMSE (cycles)"
          sourceFile="results/phase5/accuracy_table.csv"
          caveat="All 95% CIs overlap cleanly."
        />
      ),
    },
    {
      title: '5. Axis 2: Conformal Uncertainty & Label Ceiling',
      body: 'Raw neural MC Dropout covers only ~58%–65%. Split-conformal widening lifts held-out validation coverage to ~89% and test coverage to ~77%–86%, limited near upper trajectories by the 125 training cap.',
      visual: (
        <CalibrationPlot
          title="FD001 Test Conformal Calibration"
          series={calSeries}
          sourceFile="results/phase6/calibration_curve.csv"
          caveat="Binomial SE ≈ ±3–5 percentage points on n = 100 test engines."
        />
      ),
    },
    {
      title: '6. Feature Attribution & Unreviewed Component Caveat',
      body: 'Global permutation & local occlusion highlight HPC/turbine temperatures & pressures (s11, s4, s9). Sensor-to-component mapping remains unreviewed (low confidence on s6, s10, s12, s15, s17).',
      visual: (
        <GroupedBarsChart
          title="FD001 GRU Component Roll-up (Unreviewed Map)"
          categories={compPts.map((c) => c.component)}
          series={[
            { name: 'GRU importance', model: 'gru', values: compPts.map((c) => c.importance_mean) },
          ]}
          yAxisLabel="Importance"
          sourceFile="results/phase7/component_importance.csv"
          caveat="Unreviewed sensor-to-component mapping."
        />
      ),
    },
    {
      title: '7. Hybrid Retrieval (BM25 + Dense -> RRF)',
      body: '13 KB documents, 162 chunks (135 shareable, 27 local-only excluded from exports). Across 20 unverified draft gold queries, no paired bootstrap interval excludes zero.',
      detail: ret.data?.verdict ?? '',
    },
    {
      title: '8. Grounded Explanations & Validator (R1–R7)',
      body: 'Prompt explain_v4 passes structural/numeric validator checks R1–R7 on 10 of 10 unseen GRU seed-42 engines (n = 10 — never claim universal reliability). Validator checks citation existence & numbers, NOT reasoning validity (Notice C).',
      detail:
        'Live CPU generation takes 30–120s via Ollama qwen2.5:7b; cached fallbacks load instantaneously.',
    },
    {
      title: '9. Axis 3: Relevance Study & Limitations',
      body: 'Blinded chunk ratings (Notice B: LLM-assigned, awaiting human review) show retrieved chunks are almost always related (share >= 1: 90–100%) but rarely sufficient on their own (share = 2: 10–50%).',
      visual: (
        <GroupedBarsChart
          title="Mean Relevance Label (FD001+FD003, n=10/model)"
          categories={relAll.map((r) => getModelLabel(r.model))}
          series={[
            { name: 'Mean relevance (0–2)', values: relAll.map((r) => r.mean), color: '#009E73' },
          ]}
          yAxisLabel="Mean score"
          sourceFile="results/phase11/relevance_summary.csv"
          caveat="Small sample n = 10 per model; Notice B applies."
        />
      ),
    },
    {
      title: '10. What Comes Next (Human-in-the-Loop Agenda)',
      body: '1) Complete human spot-check of the 17 saved explanations (/explanations/spot-check); 2) Human-review the 40 LLM relevance labels (/relevance); 3) Expert review of the 5 low-confidence sensor component mappings.',
      detail: 'All results stay strictly scoped to simulated C-MAPSS research prototypes.',
    },
  ];

  const cur = slides[slide]!;
  const mm = String(Math.floor(sec / 60)).padStart(2, '0');
  const ss = String(sec % 60).padStart(2, '0');

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-surface)] px-4 py-2.5">
        <div className="flex items-center gap-2">
          <Badge tone="info">Presenter Mode</Badge>
          <span className="font-mono text-xs tabular-nums">
            Slide {slide + 1} / {slides.length}
          </span>
        </div>

        <div className="flex items-center gap-2">
          <span className="inline-flex items-center gap-1 rounded bg-[var(--bg-subtle)] px-2 py-1 font-mono text-xs tabular-nums">
            <Timer className="h-3.5 w-3.5" aria-hidden="true" />
            {mm}:{ss}
          </span>
          <Button size="sm" onClick={() => setRunning((r) => !r)} aria-label="Toggle timer">
            {running ? <Pause className="h-3.5 w-3.5" /> : <Play className="h-3.5 w-3.5" />}
          </Button>
          <Button size="sm" onClick={() => setSec(0)} aria-label="Reset timer">
            <RotateCcw className="h-3.5 w-3.5" />
          </Button>
          <Link
            to="/"
            className="inline-flex items-center gap-1 rounded border border-[var(--border-strong)] px-2.5 py-1 text-xs hover:bg-[var(--bg-subtle)]"
          >
            <LogOut className="h-3.5 w-3.5" aria-hidden="true" />
            Exit Presenter
          </Link>
        </div>
      </div>

      <Card className="min-h-[460px] p-6 space-y-5">
        <h1 className="text-2xl font-bold tracking-tight text-[var(--text-primary)]">
          {cur.title}
        </h1>
        <p className="max-w-4xl text-base leading-relaxed text-[var(--text-secondary)]">
          {cur.body}
        </p>
        {cur.detail ? (
          <p className="rounded border border-[var(--border-subtle)] bg-[var(--bg-subtle)] p-3 font-mono text-sm text-[var(--text-primary)]">
            {cur.detail}
          </p>
        ) : null}
        {cur.visual ?? null}
      </Card>

      <div className="flex items-center justify-between">
        <Button disabled={slide <= 0} onClick={() => setSlide((s) => Math.max(0, s - 1))}>
          <ChevronLeft className="h-4 w-4" aria-hidden="true" />
          Previous
        </Button>
        <div className="flex gap-1.5">
          {slides.map((_, i) => (
            <button
              key={i}
              type="button"
              aria-label={`Jump to slide ${i + 1}`}
              onClick={() => setSlide(i)}
              className={`h-2.5 w-2.5 rounded-full ${
                i === slide ? 'bg-[var(--accent)]' : 'bg-[var(--border-strong)]'
              }`}
            />
          ))}
        </div>
        <Button
          variant="primary"
          disabled={slide >= slides.length - 1}
          onClick={() => setSlide((s) => Math.min(slides.length - 1, s + 1))}
        >
          Next
          <ChevronRight className="h-4 w-4" aria-hidden="true" />
        </Button>
      </div>
    </div>
  );
}
