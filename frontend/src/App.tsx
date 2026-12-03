import { lazy, Suspense, useEffect } from 'react';
import { BrowserRouter, Route, Routes, useLocation } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ErrorBoundary } from './components/ErrorBoundary';
import { Shell } from './components/Shell';
import { LoadingState } from './components/StateViews';
import { ThemeProvider } from './design/ThemeContext';
import { NotFoundPage } from './pages/NotFound';

const OverviewPage = lazy(() =>
  import('./pages/Overview').then((m) => ({ default: m.OverviewPage })),
);
const AccuracyPage = lazy(() =>
  import('./pages/Accuracy').then((m) => ({ default: m.AccuracyPage })),
);
const UncertaintyPage = lazy(() =>
  import('./pages/Uncertainty').then((m) => ({ default: m.UncertaintyPage })),
);
const AttributionPage = lazy(() =>
  import('./pages/Attribution').then((m) => ({ default: m.AttributionPage })),
);
const RetrievalPage = lazy(() =>
  import('./pages/Retrieval').then((m) => ({ default: m.RetrievalPage })),
);
const ExplanationsPage = lazy(() =>
  import('./pages/Explanations').then((m) => ({ default: m.ExplanationsPage })),
);
const SpotCheckPage = lazy(() =>
  import('./pages/SpotCheck').then((m) => ({ default: m.SpotCheckPage })),
);
const RelevancePage = lazy(() =>
  import('./pages/Relevance').then((m) => ({ default: m.RelevancePage })),
);
const TrainingPage = lazy(() =>
  import('./pages/Training').then((m) => ({ default: m.TrainingPage })),
);
const ExportPage = lazy(() => import('./pages/Export').then((m) => ({ default: m.ExportPage })));
const PrintableSummaryPage = lazy(() =>
  import('./pages/PrintableSummary').then((m) => ({ default: m.PrintableSummaryPage })),
);
const PresenterPage = lazy(() =>
  import('./pages/Presenter').then((m) => ({ default: m.PresenterPage })),
);
const VerificationPage = lazy(() =>
  import('./pages/Verification').then((m) => ({ default: m.VerificationPage })),
);

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
});

const ROUTE_TITLES: Record<string, string> = {
  '/': 'Overview — EngineIQ',
  '/accuracy': 'Accuracy (Axis 1) — EngineIQ',
  '/uncertainty': 'Uncertainty (Axis 2) — EngineIQ',
  '/attribution': 'Attribution — EngineIQ',
  '/retrieval': 'Retrieval & KB — EngineIQ',
  '/explanations': 'Explanations — EngineIQ',
  '/explanations/spot-check': 'Spot-check — EngineIQ',
  '/relevance': 'Relevance (Axis 3) — EngineIQ',
  '/training': 'Training & Repro — EngineIQ',
  '/export': 'Export & Data — EngineIQ',
  '/summary': 'Printable Summary — EngineIQ',
  '/verification': 'Verification — EngineIQ',
  '/present': 'Presenter Mode — EngineIQ',
};

function RoutedLayout() {
  const loc = useLocation();
  useEffect(() => {
    document.title = ROUTE_TITLES[loc.pathname] ?? 'EngineIQ Workbench';
  }, [loc.pathname]);

  const showNoticeB = ['/', '/relevance', '/summary', '/present'].includes(loc.pathname);
  const showNoticeC = ['/explanations', '/explanations/spot-check', '/present'].includes(
    loc.pathname,
  );

  return (
    <Shell showNoticeB={showNoticeB} showNoticeC={showNoticeC}>
      <Suspense fallback={<LoadingState />}>
        <Routes>
          <Route path="/" element={<OverviewPage />} />
          <Route path="/accuracy" element={<AccuracyPage />} />
          <Route path="/uncertainty" element={<UncertaintyPage />} />
          <Route path="/attribution" element={<AttributionPage />} />
          <Route path="/retrieval" element={<RetrievalPage />} />
          <Route path="/explanations" element={<ExplanationsPage />} />
          <Route path="/explanations/spot-check" element={<SpotCheckPage />} />
          <Route path="/relevance" element={<RelevancePage />} />
          <Route path="/training" element={<TrainingPage />} />
          <Route path="/export" element={<ExportPage />} />
          <Route path="/summary" element={<PrintableSummaryPage />} />
          <Route path="/verification" element={<VerificationPage />} />
          <Route path="/present" element={<PresenterPage />} />
          <Route path="*" element={<NotFoundPage />} />
        </Routes>
      </Suspense>
    </Shell>
  );
}

export function App() {
  return (
    <ErrorBoundary>
      <ThemeProvider>
        <QueryClientProvider client={queryClient}>
          <BrowserRouter basename={import.meta.env.BASE_URL}>
            <RoutedLayout />
          </BrowserRouter>
        </QueryClientProvider>
      </ThemeProvider>
    </ErrorBoundary>
  );
}

export default App;
