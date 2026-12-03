import { describe, expect, it } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import { ThemeProvider } from '../../design/ThemeContext';
import { Shell } from '../../components/Shell';
import { AttributionPage } from '../../pages/Attribution';
import { RetrievalPage } from '../../pages/Retrieval';

function wrap(ui: React.ReactElement, route: string) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <ThemeProvider>
      <QueryClientProvider client={qc}>
        <MemoryRouter initialEntries={[route]}>
          <Shell>{ui}</Shell>
        </MemoryRouter>
      </QueryClientProvider>
    </ThemeProvider>,
  );
}

describe('Phase F4 Attribution & Retrieval pages', () => {
  it('Attribution renders unreviewed-map warning, sign convention, and LightGBM note', async () => {
    wrap(<AttributionPage />, '/attribution?dataset=FD001');
    await waitFor(
      () => expect(screen.getByText(/Unreviewed sensor-to-component map/i)).toBeInTheDocument(),
      { timeout: 4000 },
    );
    expect(document.body.textContent).toContain('s6, s10, s12, s15, s17');
    expect(document.body.textContent).toContain('deterministic single seed run');
  });

  it('Retrieval renders 162 chunks, draft gold warning, and retrieval parity verdict', async () => {
    wrap(<RetrievalPage />, '/retrieval');
    await waitFor(
      () => expect(screen.getByText(/Retrieval & Knowledge Base/)).toBeInTheDocument(),
      { timeout: 4000 },
    );
    const txt = document.body.textContent ?? '';
    expect(txt).toContain('162');
    expect(txt).toContain('135 shared / 27 local-only');
    expect(txt).toContain('do not claim RRF wins');
    expect(txt).toContain('0 of 20 draft retrieval questions are verified');
  });
});
