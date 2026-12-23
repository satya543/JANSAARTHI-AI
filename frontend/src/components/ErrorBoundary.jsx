import { Component } from 'react';
import { AlertTriangle, RefreshCw } from 'lucide-react';

export default class ErrorBoundary extends Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, errorMessage: '' };
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, errorMessage: error?.message || 'Unexpected application error' };
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="flex min-h-[60vh] flex-col items-center justify-center bg-[#F5F2E8] p-6 text-center">
          <div className="rounded-3xl border border-[#B7C5A5] bg-white p-8 max-w-md">
            <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-full bg-[#DCE3C8] text-[#293F30]">
              <AlertTriangle className="h-6 w-6" />
            </div>
            <h2 className="font-heading text-2xl font-bold text-[#293F30]">Something went wrong</h2>
            <p className="mt-2 text-sm text-[#30352F]/80">{this.state.errorMessage}</p>
            <button
              type="button"
              onClick={() => window.location.reload()}
              className="mt-5 inline-flex items-center gap-2 rounded-full bg-[#405B43] px-5 py-2.5 text-sm font-semibold text-[#F5F2E8] hover:bg-[#293F30]"
            >
              <RefreshCw className="h-4 w-4" />
              Reload Page
            </button>
          </div>
        </div>
      );
    }

    return this.props.children;
  }
}
