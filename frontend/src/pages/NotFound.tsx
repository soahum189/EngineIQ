import { Link } from 'react-router-dom';
import { Card } from '../design/primitives';

export function NotFoundPage() {
  return (
    <Card>
      <h1 className="text-xl font-bold">Page Not Found (404)</h1>
      <p className="mt-2 text-sm text-[var(--text-secondary)]">
        This route does not exist in EngineIQ UI.
      </p>
      <Link
        to="/"
        className="mt-4 inline-block rounded bg-[var(--accent)] px-3 py-1.5 text-sm font-medium text-[var(--accent-contrast)]"
      >
        Return to Overview
      </Link>
    </Card>
  );
}
