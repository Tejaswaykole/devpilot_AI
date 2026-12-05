import { Component, type ErrorInfo, type ReactNode } from 'react';

interface Props {
  children: ReactNode;
}

interface State {
  hasError: boolean;
  message: string;
}

export class ErrorBoundary extends Component<Props, State> {
  state: State = { hasError: false, message: '' };

  static getDerivedStateFromError(error: Error): State {
    return { hasError: true, message: error.message };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error('DevPilot ErrorBoundary:', error, info);
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="flex h-screen flex-col items-center justify-center bg-dark-surface p-6 text-center text-dark-on-surface">
          <h1 className="text-sm font-semibold">Something went wrong</h1>
          <p className="mt-1 text-xs text-dark-secondary-text">{this.state.message}</p>
          <button
            type="button"
            onClick={() => window.location.reload()}
            className="mt-4 rounded-sm bg-dark-primary px-3 py-1.5 text-xs font-medium text-dark-on-primary"
          >
            Reload Workspace
          </button>
        </div>
      );
    }
    return this.props.children;
  }
}
