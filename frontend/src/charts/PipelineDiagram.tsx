import { useNavigate } from 'react-router-dom';
import { SourceCaption } from '../components/SourceCaption';

interface StepNode {
  id: string;
  label: string;
  sub: string;
  to: string;
  x: number;
  y: number;
}

const STEPS: StepNode[] = [
  { id: 'data', label: '1. C-MAPSS', sub: 'FD001 / FD003 windows', to: '/training', x: 10, y: 20 },
  {
    id: 'models',
    label: '2. 4 Models',
    sub: 'LSTM, GRU, CNN-LSTM, LGBM',
    to: '/accuracy',
    x: 185,
    y: 20,
  },
  {
    id: 'interval',
    label: '3. Intervals',
    sub: 'Conformal 90% + Health',
    to: '/uncertainty',
    x: 360,
    y: 20,
  },
  {
    id: 'occl',
    label: '4. Occlusion',
    sub: 'Top-3 sensor deltas',
    to: '/attribution',
    x: 535,
    y: 20,
  },
  {
    id: 'query',
    label: '5. Query Builder',
    sub: 'Template + sensor names',
    to: '/retrieval',
    x: 710,
    y: 20,
  },
  { id: 'kb', label: '6. Hybrid RAG', sub: 'BM25 + Dense -> RRF', to: '/retrieval', x: 10, y: 120 },
  {
    id: 'llm',
    label: '7. Grounded LLM',
    sub: 'explain_v4 (qwen2.5:7b)',
    to: '/explanations',
    x: 185,
    y: 120,
  },
  {
    id: 'val',
    label: '8. Validator',
    sub: 'R1-R7 grounded check',
    to: '/explanations',
    x: 360,
    y: 120,
  },
  {
    id: 'api',
    label: '9. FastAPI v0.4.0',
    sub: 'Typed whitelisted API',
    to: '/verification',
    x: 535,
    y: 120,
  },
  { id: 'ui', label: '10. Workbench', sub: 'Honest research views', to: '/', x: 710, y: 120 },
];

export function PipelineDiagram() {
  const navigate = useNavigate();

  return (
    <figure className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-4">
      <div className="mb-2 flex items-center justify-between">
        <h2 className="text-sm font-semibold">EngineIQ End-to-End Architecture (Click Any Step)</h2>
      </div>
      <div className="overflow-x-auto">
        <svg
          viewBox="0 0 880 205"
          className="h-auto w-full min-w-[680px]"
          aria-label="10-step EngineIQ pipeline from C-MAPSS data to verified explanations"
        >
          <defs>
            <marker
              id="arrowHead"
              viewBox="0 0 10 10"
              refX="8"
              refY="5"
              markerWidth="6"
              markerHeight="6"
              orient="auto-start-reverse"
            >
              <path d="M 0 1 L 10 5 L 0 9 z" fill="var(--text-muted)" />
            </marker>
          </defs>

          {/* Row 1 connectors */}
          {[0, 1, 2, 3].map((i) => {
            const a = STEPS[i]!;
            const b = STEPS[i + 1]!;
            return (
              <line
                key={`c1-${i}`}
                x1={a.x + 150}
                y1={a.y + 30}
                x2={b.x - 4}
                y2={b.y + 30}
                stroke="var(--text-muted)"
                strokeWidth={1.5}
                markerEnd="url(#arrowHead)"
              />
            );
          })}

          {/* Turnaround connector 5 -> 6 */}
          <path
            d="M 785 82 L 785 100 L 85 100 L 85 116"
            fill="none"
            stroke="var(--text-muted)"
            strokeWidth={1.5}
            markerEnd="url(#arrowHead)"
          />

          {/* Row 2 connectors */}
          {[5, 6, 7, 8].map((i) => {
            const a = STEPS[i]!;
            const b = STEPS[i + 1]!;
            return (
              <line
                key={`c2-${i}`}
                x1={a.x + 150}
                y1={a.y + 30}
                x2={b.x - 4}
                y2={b.y + 30}
                stroke="var(--text-muted)"
                strokeWidth={1.5}
                markerEnd="url(#arrowHead)"
              />
            );
          })}

          {STEPS.map((node) => (
            <g
              key={node.id}
              tabIndex={0}
              role="link"
              className="cursor-pointer focus:outline-none"
              onClick={() => navigate(node.to)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' || e.key === ' ') {
                  e.preventDefault();
                  navigate(node.to);
                }
              }}
            >
              <rect
                x={node.x}
                y={node.y}
                width={150}
                height={60}
                rx={8}
                fill="var(--bg-subtle)"
                stroke="var(--border-strong)"
                strokeWidth={1.5}
              />
              <text
                x={node.x + 10}
                y={node.y + 24}
                fill="var(--text-primary)"
                fontSize="12"
                fontWeight="600"
              >
                {node.label}
              </text>
              <text x={node.x + 10} y={node.y + 43} fill="var(--text-muted)" fontSize="10.5">
                {node.sub}
              </text>
            </g>
          ))}
        </svg>
      </div>
      <SourceCaption
        title="EngineIQ Three-Axis Research Pipeline"
        sourceFile="configs/base.yaml"
        caveat="Live /v1/explain requires an active local LLM (e.g. Ollama qwen2.5:7b) when a prediction is uncached."
      />
    </figure>
  );
}
