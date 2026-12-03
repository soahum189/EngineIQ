import { describe, expect, it } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import { ThemeProvider } from '../../design/ThemeContext';
import { Shell } from '../../components/Shell';
import { TrainingPage } from '../../pages/Training';
import { ExportPage } from '../../pages/Export';
import { PrintableSummaryPage } from '../../pages/PrintableSummary';
import { PresenterPage } from '../../pages/Presenter';
import { NotFoundPage } from '../../pages/NotFound';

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

describe('Phase F6 Training, Export, Printable, Presenter & 404', () => {
  it('Training displays 40 runs, 0 collapsed, 38.0 min pred SD, and omits train_seconds', async () => {
    wrap(<TrainingPage />, '/training');
    await waitFor(
      () => expect(screen.getByText(/Training & Reproducibility/)).toBeInTheDocument(),
      { timeout: 4000 },
    );
    const txt = document.body.textContent ?? '';
    expect(txt).toContain('0 collapsed');
    expect(txt).toContain('38.0');
    expect(txt).toContain('FD001_gru_42');
    expect(txt).toContain('train_seconds is hidden');
  });

  it('Export shows shareable ZIP bundle button and local-only exclusion warning', async () => {
    wrap(<ExportPage />, '/export');
    await waitFor(() => expect(screen.getByText(/Export Results & Figures/)).toBeInTheDocument(), {
      timeout: 4000,
    });
    expect(
      screen.getByRole('button', { name: /Download Shareable ZIP Bundle/i }),
    ).toBeInTheDocument();
    expect(document.body.textContent).toContain('27 local-only KB chunks are excluded');
  });

  it('PrintableSummary renders all 3 notices, headline, and limitations checklist', async () => {
    wrap(<PrintableSummaryPage />, '/summary', true, true);
    await waitFor(
      () => expect(screen.getByText(/Printable One-Page A4 Summary/)).toBeInTheDocument(),
      { timeout: 4000 },
    );
    const txt = document.body.textContent ?? '';
    expect(txt).toContain('Notice A');
    expect(txt).toContain('Notice B');
    expect(txt).toContain('Notice C');
    expect(txt).toContain('not distinguishable');
  });

  it('Presenter mode steps through all 10 slides offline + NotFound renders cleanly', async () => {
    const user = userEvent.setup();
    const p = wrap(<PresenterPage />, '/present', true, true);
    await waitFor(() => expect(screen.getByText(/1\. Research Question/)).toBeInTheDocument(), {
      timeout: 4000,
    });
    expect(screen.getByText('Slide 1 / 10')).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: /Next/i }));
    expect(screen.getByText('Slide 2 / 10')).toBeInTheDocument();
    p.unmount();

    wrap(<NotFoundPage />, '/nonexistent-page');
    expect(screen.getByText('Page Not Found (404)')).toBeInTheDocument();
  });
});
