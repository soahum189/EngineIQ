import React from 'react';
import { Card } from '../design/primitives';

interface State {
  error: Error | null;
}

export class ErrorBoundary extends React.Component<{ children: React.ReactNode }, State> {
  state: State = { error: null };

  static getDerivedStateFromError(error: Error): State {
    return { error };
  }

  render() {
    if (this.state.error) {
      return (
        <div className="mx-auto max-w-2xl p-8">
          <Card className="border-[var(--crit-border)] bg-[var(--crit-bg)] text-[var(--crit-text)]">
            <h1 className="text-lg font-bold">Unexpected UI Error</h1>
            <p className="mt-2 font-mono text-xs">{this.state.error.message}</p>
          </Card>
        </div>
      );
    }
    return this.props.children;
  }
}
