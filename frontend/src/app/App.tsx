import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { ErrorBoundary } from '@components/ErrorBoundary';
import { IdeLayout } from '@layouts/IdeLayout';
import { LandingPage } from '@pages/LandingPage';
import { LoginPage } from '@pages/LoginPage';
import { WorkspacePage } from '@pages/WorkspacePage';

function RequireAuth({ children }: { children: React.ReactNode }) {
  const token = localStorage.getItem('devpilot-access-token');
  if (!token) {
    return <Navigate to="/login" replace />;
  }
  return <>{children}</>;
}

export function App() {
  return (
    <ErrorBoundary>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route
            element={
              <RequireAuth>
                <IdeLayout />
              </RequireAuth>
            }
          >
            <Route path="/ide" element={<WorkspacePage />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </ErrorBoundary>
  );
}

export default App;
