import { Terminal } from 'lucide-react';
import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@hooks/useAuth';

export function LoginPage() {
  const {
    isDemoMode,
    demoSignIn,
    signIn,
    signUp,
    resetPassword,
    signInWithGoogle,
    handleOAuthCallback,
  } = useAuth();
  const navigate = useNavigate();
  const [mode, setMode] = useState<'signin' | 'signup' | 'reset'>('signin');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!isDemoMode && handleOAuthCallback()) {
      navigate('/ide');
    }
  }, [handleOAuthCallback, isDemoMode, navigate]);

  const handleDemoQuickLogin = async (demoEmail: string, demoPass: string) => {
    setError(null);
    setLoading(true);
    try {
      await demoSignIn(demoEmail, demoPass);
      navigate('/ide');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Demo sign in failed.');
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setMessage(null);
    setLoading(true);
    try {
      if (isDemoMode) {
        await demoSignIn(email, password);
        navigate('/ide');
        return;
      }
      if (mode === 'signin') {
        await signIn(email, password);
        navigate('/ide');
      } else if (mode === 'signup') {
        const immediate = await signUp(email, password);
        if (immediate) {
          navigate('/ide');
        } else {
          setMessage('Registration successful. Check your email to verify your account.');
        }
      } else {
        await resetPassword(email);
        setMessage('Password reset email sent if the account exists.');
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Authentication failed.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-light-surface px-4 text-light-on-surface dark:bg-dark-surface dark:text-dark-on-surface">
      <div className="w-full max-w-sm rounded-md border border-light-border bg-light-surface-sidebar p-6 dark:border-dark-border dark:bg-dark-surface-sidebar">
        <div className="flex items-center justify-between text-sm font-semibold">
          <div className="flex items-center gap-2">
            <Terminal className="h-4 w-4 text-light-primary dark:text-dark-primary" />
            <span>DevPilot AI</span>
          </div>
          {isDemoMode && (
            <span className="rounded-xs bg-warning/20 px-1.5 py-0.5 text-[10px] font-semibold uppercase text-warning">
              Demo Mode
            </span>
          )}
        </div>
        <h1 className="mt-3 text-base font-semibold">
          {mode === 'signin'
            ? 'Sign in to your workspace'
            : mode === 'signup'
              ? 'Create an account'
              : 'Reset password'}
        </h1>

        <form onSubmit={handleSubmit} className="mt-4 space-y-3">
          <input
            type="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="Email address"
            className="w-full rounded-sm border border-light-border bg-light-surface px-3 py-1.5 text-xs focus:border-light-primary focus:outline-none dark:border-dark-border dark:bg-dark-surface dark:focus:border-dark-primary"
          />
          {mode !== 'reset' && (
            <input
              type="password"
              required
              minLength={6}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Password"
              className="w-full rounded-sm border border-light-border bg-light-surface px-3 py-1.5 text-xs focus:border-light-primary focus:outline-none dark:border-dark-border dark:bg-dark-surface dark:focus:border-dark-primary"
            />
          )}

          {error && <p className="text-xs text-error">{error}</p>}
          {message && <p className="text-xs text-success">{message}</p>}

          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-sm bg-light-primary py-1.5 text-xs font-medium text-light-on-primary disabled:opacity-50 dark:bg-dark-primary dark:text-dark-on-primary"
          >
            {loading
              ? 'Please wait...'
              : mode === 'signin'
                ? 'Sign In'
                : mode === 'signup'
                  ? 'Create Account'
                  : 'Send Reset Link'}
          </button>
        </form>

        {isDemoMode ? (
          <div className="mt-4 space-y-2 border-t border-light-border pt-3 dark:border-dark-border">
            <p className="text-[11px] font-medium text-light-secondary-text dark:text-dark-secondary-text">
              Quick Demo Accounts (no email sent):
            </p>
            <div className="grid grid-cols-3 gap-1.5">
              <button
                type="button"
                disabled={loading}
                onClick={() => void handleDemoQuickLogin('admin@demo.devpilot.local', 'Admin@123')}
                className="rounded-sm border border-light-border px-2 py-1 text-[11px] hover:bg-light-surface-panel dark:border-dark-border dark:hover:bg-dark-surface-elevated"
              >
                Admin
              </button>
              <button
                type="button"
                disabled={loading}
                onClick={() => void handleDemoQuickLogin('developer@demo.devpilot.local', 'Dev@123')}
                className="rounded-sm border border-light-border px-2 py-1 text-[11px] hover:bg-light-surface-panel dark:border-dark-border dark:hover:bg-dark-surface-elevated"
              >
                Developer
              </button>
              <button
                type="button"
                disabled={loading}
                onClick={() => void handleDemoQuickLogin('beginner@demo.devpilot.local', 'Learn@123')}
                className="rounded-sm border border-light-border px-2 py-1 text-[11px] hover:bg-light-surface-panel dark:border-dark-border dark:hover:bg-dark-surface-elevated"
              >
                Beginner
              </button>
            </div>
            <div className="mt-2 space-y-0.5 rounded-sm border border-light-border bg-light-surface p-2 font-code text-[10px] text-light-secondary-text dark:border-dark-border dark:bg-dark-surface dark:text-dark-secondary-text">
              <div>admin@demo.devpilot.local / Admin@123</div>
              <div>developer@demo.devpilot.local / Dev@123</div>
              <div>beginner@demo.devpilot.local / Learn@123</div>
            </div>
          </div>
        ) : (
          <>
            <div className="mt-3">
              <button
                type="button"
                onClick={signInWithGoogle}
                className="w-full rounded-sm border border-light-border bg-light-surface py-1.5 text-xs font-medium hover:bg-light-surface-panel dark:border-dark-border dark:bg-dark-surface dark:hover:bg-dark-surface-elevated"
              >
                Continue with Google
              </button>
            </div>

            <div className="mt-4 flex justify-between text-[11px] text-light-secondary-text dark:text-dark-secondary-text">
              <button
                type="button"
                onClick={() => setMode(mode === 'signin' ? 'signup' : 'signin')}
                className="hover:underline"
              >
                {mode === 'signin' ? 'Create account' : 'Back to sign in'}
              </button>
              <button type="button" onClick={() => setMode('reset')} className="hover:underline">
                Forgot password?
              </button>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
