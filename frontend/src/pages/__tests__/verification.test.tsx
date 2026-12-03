import { describe, expect, it } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import { http, HttpResponse } from 'msw';
import { server } from '../../test/msw/server';
import { ThemeProvider } from '../../design/ThemeContext';
import { Shell } from '../../components/Shell';
import { VerificationPage } from '../../pages/Verification';

function renderVerification() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <ThemeProvider>
      <QueryClientProvider client={qc}>
        <MemoryRouter initialEntries={['/verification']}>
          <Shell showNoticeB showNoticeC>
            <VerificationPage />
          </Shell>
        </MemoryRouter>
      </QueryClientProvider>
    </ThemeProvider>,
  );
}

describe('Phase F2 Shell & Verification component states', () => {
  it('renders Verification success state + all mandatory notices from real fixture', async () => {
    renderVerification();
    await waitFor(() => expect(screen.getByText('ALL CHECKS GREEN')).toBeInTheDocument());
    expect(screen.getByText('44 / 44')).toBeInTheDocument();
    expect(screen.getByText(/Notice A/)).toBeInTheDocument();
    expect(screen.getByText(/Notice B/)).toBeInTheDocument();
    expect(screen.getByText(/Notice C/)).toBeInTheDocument();
  });

  it('renders Verification API error state with retry button', async () => {
    server.use(
      http.get('http://127.0.0.1:8000/v1/verify', () =>
        HttpResponse.json({ detail: 'Missing manifest' }, { status: 503 }),
      ),
    );
    renderVerification();
    await waitFor(() => expect(screen.getByText(/Failed to load data/)).toBeInTheDocument());
    expect(screen.getByText(/Missing manifest/)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Retry/ })).toBeInTheDocument();
  });
});
