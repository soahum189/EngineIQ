import * as Dialog from '@radix-ui/react-dialog';
import { BookOpen, X } from 'lucide-react';
import { Button } from '../design/primitives';

interface GlossaryEntry {
  term: string;
  definition: string;
  example: string;
}

const GLOSSARY_ENTRIES: GlossaryEntry[] = [
  {
    term: 'RUL (Remaining Useful Life)',
    definition: 'Number of operating cycles left before an engine reaches its failure threshold.',
    example:
      'Example: If an engine fails at cycle 200 and is currently at cycle 170, true RUL = 30 cycles.',
  },
  {
    term: 'RMSE (Root Mean Squared Error)',
    definition:
      'Square root of mean squared prediction error in cycles; larger errors carry heavier quadratic weight.',
    example: 'Example: FD001 test RMSE is 14.83 cycles [12.45, 17.02] for GRU (seed mean).',
  },
  {
    term: 'NASA Score',
    definition:
      'Asymmetric PHM08 penalty scoring function that penalizes late (over-predicted) RUL more heavily than early warnings.',
    example:
      'Example: On FD001 test, LightGBM scores 309.6 vs GRU 361.1 — differences were NOT tested, so never rank by it.',
  },
  {
    term: 'MC Dropout',
    definition:
      'Running multiple stochastic forward passes with dropout active at inference time to measure epistemic spread.',
    example:
      'Example: Raw MC Dropout 90% intervals cover only ~58%–65% on validation (badly overconfident before widening).',
  },
  {
    term: 'Conformal Widening',
    definition:
      'Split-conformal calibration factor q fitted on held-out validation residuals to expand raw intervals toward nominal coverage.',
    example:
      'Example: Adding conformal offset raises FD001 GRU 90% coverage from 0.618 to 0.891 on held-out validation.',
  },
  {
    term: 'Coverage (PICP)',
    definition:
      'Of 100 true values, how many fall inside the predicted interval. A 90% interval targets about 0.90.',
    example:
      'Example: 0.852 means roughly 85 of 100 true official-test engines fell within [rul_lo, rul_hi].',
  },
  {
    term: 'Interval Width (MPIW)',
    definition: 'Mean width (upper bound minus lower bound) of the prediction interval, in cycles.',
    example:
      'Example: An interval of [12.1, 42.1] has width 30.0 cycles — spanning the entire 0 to 30 Critical band.',
  },
  {
    term: 'Occlusion (Local Attribution)',
    definition:
      'Replacing one feature window with the training mean and recomputing RUL: delta = perturbed − original prediction.',
    example:
      'Example: delta = −6.8 cycles means replacing s12 drops predicted RUL, so s12 was pushing RUL up by 6.8 cycles.',
  },
  {
    term: 'Permutation Importance (Global)',
    definition:
      'Shuffling a single sensor across validation engines and measuring how much RMSE increases.',
    example:
      'Example: Permuting Ps30 (s11) raises validation RMSE noticeably across all 4 models on FD001.',
  },
  {
    term: 'RRF (Reciprocal Rank Fusion)',
    definition:
      'Rank-merging rule combining BM25 lexical ranks and FAISS dense vector ranks without needing score normalization.',
    example:
      'Example: On 20 draft queries, RRF reaches Recall@5 = 0.671 (not distinguishable from BM25 = 0.671).',
  },
  {
    term: 'Validator (R1 to R7)',
    definition:
      'Automated checker verifying JSON structure, citation IDs exist and were retrieved, numeric grounding, and disclaimer rules.',
    example:
      'Example: Passing R1–R7 proves numbers/citations match retrieved chunks, NOT that clinical/mechanical causal reasoning is right.',
  },
];

export function GlossaryDrawer({
  open,
  onOpenChange,
}: {
  open: boolean;
  onOpenChange: (o: boolean) => void;
}) {
  return (
    <Dialog.Root open={open} onOpenChange={onOpenChange}>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-40 bg-black/40" />
        <Dialog.Content
          aria-describedby={undefined}
          className="fixed right-0 top-0 z-50 flex h-full w-full max-w-lg flex-col border-l border-[var(--border-strong)] bg-[var(--bg-surface)] p-5 shadow-2xl"
        >
          <div className="flex items-center justify-between border-b border-[var(--border-subtle)] pb-3">
            <Dialog.Title className="flex items-center gap-2 text-base font-semibold text-[var(--text-primary)]">
              <BookOpen className="h-4 w-4 text-[var(--accent)]" aria-hidden="true" />
              EngineIQ Glossary
            </Dialog.Title>
            <Dialog.Close asChild>
              <Button size="sm" variant="ghost" aria-label="Close glossary">
                <X className="h-4 w-4" aria-hidden="true" />
              </Button>
            </Dialog.Close>
          </div>
          <div className="mt-4 flex-1 space-y-3 overflow-y-auto pr-1">
            {GLOSSARY_ENTRIES.map((item) => (
              <div
                key={item.term}
                className="rounded-md border border-[var(--border-subtle)] bg-[var(--bg-subtle)] p-3"
              >
                <h3 className="text-sm font-semibold text-[var(--text-primary)]">{item.term}</h3>
                <p className="mt-1 text-xs text-[var(--text-secondary)]">{item.definition}</p>
                <p className="mt-1 font-mono text-[11px] text-[var(--text-muted)]">
                  {item.example}
                </p>
              </div>
            ))}
          </div>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
