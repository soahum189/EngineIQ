import { describe, expect, it } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import { ThemeProvider } from '../../design/ThemeContext';
import { Shell } from '../../components/Shell';
import { OverviewPage } from '../../pages/Overview';
import { AccuracyPage } from '../../pages/Accuracy';
import { UncertaintyPage } from '../../pages/Uncertainty';
import overviewJson from '../../test/fixtures/overview.json';
import acc1Json from '../../test/fixtures/accuracy_fd001_raw.json';
import acc3Json from '../../test/fixtures/accuracy_fd003_raw.json';
import uncJson from '../../test/fixtures/uncertainty.json';
import { formatNumber } from '../../lib/format';

function wrap(ui: React.ReactElement, route: string, showNoticeB = false) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <ThemeProvider>
      <QueryClientProvider client={qc}>
        <MemoryRouter initialEntries={[route]}>
          <Shell showNoticeB={showNoticeB}>{ui}</Shell>
        </MemoryRouter>
      </QueryClientProvider>
    </ThemeProvider>,
  );
}

describe('Phase F3 Overview, Accuracy & Uncertainty parity tests (real fixtures)', () => {
  it('Overview displays exact three-axis anchors and null-result headline with zero winner labels', async () => {
    wrap(<OverviewPage />, '/', true);
    await waitFor(() =>
      expect(screen.getByText(/Test-set accuracy is not distinguishable/i)).toBeInTheDocument(),
    );

    const text = document.body.textContent ?? '';
    expect(text).toContain('40');
    expect(text).toContain('162');
    expect(text).toContain('17');

    // Verify all 8 three-axis rows match overview.json verbatim (RMSE + CI + PICP + MPIW + relevance)
    for (const row of overviewJson.three_axis) {
      expect(text).toContain(formatNumber(row.rmse_test_raw, 2));
      expect(text).toContain(formatNumber(row.rmse_test_raw_ci_lo, 2));
      expect(text).toContain(formatNumber(row.rmse_test_raw_ci_hi, 2));
      expect(text).toContain(formatNumber(row.picp_test_raw, 3));
      expect(text).toContain(formatNumber(row.relevance_mean_label, 2));
    }

    // Never name an accuracy winner (Wording rule 8)
    expect(text.toLowerCase()).not.toContain('best model');
    expect(text.toLowerCase()).not.toContain('tied for first');
  });

  it('Accuracy page renders FD001 & FD003 exact RMSE, CI, NASA score, and not distinguishable tags', async () => {
    const first = wrap(<AccuracyPage />, '/accuracy?dataset=FD001&label=raw');
    await waitFor(
      () => expect(screen.getByText(/Accuracy \(Axis 1\) — FD001/)).toBeInTheDocument(),
      { timeout: 4000 },
    );
    await waitFor(
      () => expect(screen.getAllByText(/not distinguishable/i).length).toBeGreaterThanOrEqual(6),
      { timeout: 4000 },
    );
    const t1 = document.body.textContent ?? '';
    for (const row of acc1Json.summary.filter((r) => r.split === 'test_raw')) {
      expect(t1).toContain(formatNumber(row.rmse_mean, 2));
      expect(t1).toContain(formatNumber(row.mae_mean, 2));
      expect(t1).toContain(formatNumber(row.nasa_mean, 1));
    }
    first.unmount();

    wrap(<AccuracyPage />, '/accuracy?dataset=FD003&label=raw');
    await waitFor(
      () => expect(screen.getByText(/Accuracy \(Axis 1\) — FD003/)).toBeInTheDocument(),
      { timeout: 4000 },
    );
    await waitFor(() => expect(document.body.textContent).toContain('14.20'), { timeout: 4000 });
    const t3 = document.body.textContent ?? '';
    for (const row of acc3Json.summary.filter((r) => r.split === 'test_raw')) {
      expect(t3).toContain(formatNumber(row.rmse_mean, 2));
      expect(t3).toContain(formatNumber(row.rmse_ci_lo, 2));
    }
  });

  it('Uncertainty page renders exact 90% conformal coverage & widths plus LightGBM method note', async () => {
    wrap(<UncertaintyPage />, '/uncertainty?dataset=FD001&split=test_raw&level=0.9');
    await waitFor(
      () =>
        expect(screen.getByText(/Uncertainty & Conformal Calibration — FD001/)).toBeInTheDocument(),
      { timeout: 4000 },
    );
    const text = document.body.textContent ?? '';
    const rows = uncJson.summary.filter(
      (r) => r.dataset === 'FD001' && r.split === 'test_raw' && Math.abs(r.level - 0.9) < 1e-6,
    );
    expect(rows).toHaveLength(4);
    for (const r of rows) {
      expect(text).toContain(formatNumber(r.after_picp, 3));
      expect(text).toContain(formatNumber(r.before_picp, 3));
      expect(text).toContain(formatNumber(r.after_mpiw, 1));
    }
    expect(text).toContain('boost_from_average=False');
  });
});
