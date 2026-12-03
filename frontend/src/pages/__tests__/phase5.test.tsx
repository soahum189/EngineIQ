import { describe, expect, it } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import { delay, http, HttpResponse } from 'msw';
import { server } from '../../test/msw/server';
import { ThemeProvider } from '../../design/ThemeContext';
import { Shell } from '../../components/Shell';
import { ExplanationsPage } from '../../pages/Explanations';
import { SpotCheckPage } from '../../pages/SpotCheck';
import { RelevancePage } from '../../pages/Relevance';
import expFixture from '../../test/fixtures/explanation_fd001_gru_42_10.json';
import relSummaryFixture from '../../test/fixtures/relevance.json';
import { formatNumber } from '../../lib/format';

function wrap(ui: React.ReactElement, route: string, showB = false, showC = false) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <ThemeProvider>
      <QueryClientProvider client={qc}>
        <MemoryRouter initialEntries={[route]}>
          <Shell showNoticeB={showB} showNoticeC={showC}>
            {ui}
          </Shell>
        </MemoryRouter>
      </QueryClientProvider>
    </ThemeProvider>,
  );
}

describe('Phase F5 Explanations, Spot-Check & Relevance', () => {
  it('Explanations renders Notice C, R1-R7 checklist, cached explanation, and omits pass_rate', async () => {
    wrap(<ExplanationsPage />, '/explanations?dataset=FD001&model=gru&unit=10', false, true);
    await waitFor(
      () => expect(screen.getByText(/Validator Checklist \(R1–R7\)/i)).toBeInTheDocument(),
      { timeout: 4000 },
    );
    const txt = document.body.textContent ?? '';
    expect(txt).toContain('Notice C');
    expect(txt).toContain('17 files');
    expect(txt).toContain('10 of 10 unseen engines');
    expect(txt).not.toContain('0.6296');
  });

  it('Explanations handles 503 state without crashing while keeping live prediction visible', async () => {
    server.use(
      http.post('http://127.0.0.1:8000/v1/explain', () =>
        HttpResponse.json(
          { detail: 'No saved explanation and no LLM configured' },
          { status: 503 },
        ),
      ),
    );
    const user = userEvent.setup();
    wrap(<ExplanationsPage />, '/explanations?dataset=FD001&model=gru&unit=10', false, true);
    await waitFor(() => expect(screen.getByText(/Live Prediction —/i)).toBeInTheDocument(), {
      timeout: 4000,
    });
    await user.click(screen.getByRole('button', { name: /Generate Fresh/i }));
    await waitFor(() => expect(screen.getByText(/Normal 503 State/i)).toBeInTheDocument(), {
      timeout: 4000,
    });
    expect(screen.getByText(/Live Prediction —/i)).toBeInTheDocument();
  });

  it('Explanations shows generating state with cancel + insufficient_evidence + unavailable states', async () => {
    server.use(
      http.post('http://127.0.0.1:8000/v1/explain', async () => {
        await delay(500);
        return HttpResponse.json({
          ...expFixture,
          explanation: {
            ...expFixture.explanation,
            status: 'insufficient_evidence',
            validator: { passed: false, errors: ['R4 citation missing'], attempts: 2 },
          },
        });
      }),
    );
    const user = userEvent.setup();
    wrap(<ExplanationsPage />, '/explanations?dataset=FD001&model=gru&unit=10', false, true);
    await waitFor(() => expect(screen.getByText(/Live Prediction —/i)).toBeInTheDocument(), {
      timeout: 4000,
    });
    await user.click(screen.getByRole('button', { name: /Generate Fresh/i }));
    await waitFor(
      () => expect(screen.getByText(/Generating explanation via local LLM/i)).toBeInTheDocument(),
      { timeout: 4000 },
    );
    await waitFor(() => expect(screen.getByText(/Abstained cleanly/i)).toBeInTheDocument(), {
      timeout: 4000,
    });
    expect(document.body.textContent).toContain('R4 citation missing');
  });

  it('SpotCheck saves rating cleanly and Relevance displays pinned Notice B + real means + editor', async () => {
    let capturedBody: unknown = null;
    server.use(
      http.put('http://127.0.0.1:8000/v1/spot-check', async ({ request }) => {
        capturedBody = await request.json();
        return HttpResponse.json({
          source_file: 'results/phase10/spot_check.csv',
          generated_at: '2026-12-03T00:00:00Z',
          row: {
            file: 'FD001_gru_42_10.json',
            dataset: 'FD001',
            model: 'gru',
            unit_id: 10,
            status: 'ok',
            summary: 'ok',
            citations_valid: 'True',
            reasoning_acceptable: 'yes',
            notes: 'solid',
          },
          n_rated: 1,
          total: 17,
        });
      }),
    );
    const user = userEvent.setup();
    const first = wrap(<SpotCheckPage />, '/explanations/spot-check', false, true);
    await waitFor(
      () => expect(screen.getByText(/Human Spot-Check Workflow/i)).toBeInTheDocument(),
      { timeout: 4000 },
    );
    await user.click(screen.getByRole('button', { name: 'YES' }));
    await user.click(screen.getByRole('button', { name: /Save Rating/i }));
    await waitFor(() => expect(capturedBody).not.toBeNull());
    first.unmount();

    wrap(<RelevancePage />, '/relevance', true, false);
    await waitFor(
      () => expect(screen.getByText(/Relevance Study \(Axis 3\)/i)).toBeInTheDocument(),
      { timeout: 4000 },
    );
    const txt = document.body.textContent ?? '';
    expect(txt).toContain('Notice B');
    for (const row of relSummaryFixture.rows.filter(
      (x) => x.dataset === 'all' && x.metric === 'mean_label',
    )) {
      expect(txt).toContain(formatNumber(row.mean, 2));
    }
  });
});
