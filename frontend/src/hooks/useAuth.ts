import { useCallback, useState } from 'react';

const DEFAULT_API_BASE =
  typeof window !== 'undefined' &&
  window.location.hostname !== 'localhost' &&
  window.location.hostname !== '127.0.0.1'
    ? 'https://devpilot-ai-7glj.onrender.com'
    : 'http://localhost:8000';

const API_BASE =
  import.meta.env.VITE_API_BASE_URL?.replace(/\/$/, '') || DEFAULT_API_BASE;
const SUPABASE_URL =
  import.meta.env.VITE_SUPABASE_URL?.replace(/\/$/, '') ||
  'https://omuokczcparvvgbnlbrh.supabase.co';
const SUPABASE_ANON_KEY = import.meta.env.VITE_SUPABASE_ANON_KEY || '';
export const IS_DEMO_AUTH = import.meta.env.VITE_AUTH_MODE === 'demo';

const TOKEN_KEY = 'devpilot-access-token';
const EMAIL_KEY = 'devpilot-user-email';
const ROLE_KEY = 'devpilot-user-role';

export function useAuth() {
  const [token, setToken] = useState<string | null>(() => localStorage.getItem(TOKEN_KEY));
  const [email, setEmail] = useState<string | null>(() => localStorage.getItem(EMAIL_KEY));
  const [role, setRole] = useState<string | null>(() => localStorage.getItem(ROLE_KEY));

  const saveSession = (accessToken: string, userEmail: string, userRole = 'authenticated') => {
    localStorage.setItem(TOKEN_KEY, accessToken);
    localStorage.setItem(EMAIL_KEY, userEmail);
    localStorage.setItem(ROLE_KEY, userRole);
    setToken(accessToken);
    setEmail(userEmail);
    setRole(userRole);
  };

  const signOut = useCallback(() => {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(EMAIL_KEY);
    localStorage.removeItem(ROLE_KEY);
    setToken(null);
    setEmail(null);
    setRole(null);
  }, []);

  const demoSignIn = async (userEmail: string, password: string) => {
    const res = await fetch(`${API_BASE}/api/v1/auth/demo-login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email: userEmail, password }),
    });
    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.detail || 'Demo sign in failed.');
    }
    saveSession(data.access_token, data.email, data.role);
  };

  const signIn = async (userEmail: string, password: string) => {
    const res = await fetch(`${SUPABASE_URL}/auth/v1/token?grant_type=password`, {
      method: 'POST',
      headers: {
        apikey: SUPABASE_ANON_KEY,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ email: userEmail, password }),
    });
    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.error_description || data.msg || 'Sign in failed.');
    }
    saveSession(data.access_token, data.user?.email || userEmail);
  };

  const signUp = async (userEmail: string, password: string) => {
    const res = await fetch(`${SUPABASE_URL}/auth/v1/signup`, {
      method: 'POST',
      headers: {
        apikey: SUPABASE_ANON_KEY,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ email: userEmail, password }),
    });
    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.error_description || data.msg || 'Registration failed.');
    }
    if (data.access_token) {
      saveSession(data.access_token, data.user?.email || userEmail);
    }
    return Boolean(data.access_token);
  };

  const resetPassword = async (userEmail: string) => {
    const res = await fetch(`${SUPABASE_URL}/auth/v1/recover`, {
      method: 'POST',
      headers: {
        apikey: SUPABASE_ANON_KEY,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ email: userEmail }),
    });
    if (!res.ok) {
      throw new Error('Password reset request failed.');
    }
  };

  const signInWithGoogle = () => {
    const redirectTo = encodeURIComponent(`${window.location.origin}/login`);
    window.location.href = `${SUPABASE_URL}/auth/v1/authorize?provider=google&redirect_to=${redirectTo}`;
  };

  const handleOAuthCallback = useCallback(() => {
    if (!window.location.hash.includes('access_token=')) return false;
    const params = new URLSearchParams(window.location.hash.slice(1));
    const accessToken = params.get('access_token');
    if (accessToken) {
      saveSession(accessToken, 'google-user');
      window.history.replaceState(null, '', window.location.pathname);
      return true;
    }
    return false;
  }, []);

  return {
    token,
    email,
    role,
    isDemoMode: IS_DEMO_AUTH,
    isAuthenticated: Boolean(token),
    demoSignIn,
    signIn,
    signUp,
    resetPassword,
    signInWithGoogle,
    handleOAuthCallback,
    signOut,
  };
}
