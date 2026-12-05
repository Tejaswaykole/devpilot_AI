import {
  Award,
  Files,
  GitBranch,
  History,
  LogIn,
  LogOut,
  Moon,
  Search,
  Settings,
  Sun,
  Terminal,
} from 'lucide-react';
import { Outlet, useNavigate, useSearchParams } from 'react-router-dom';
import { IconButton } from '@components/IconButton';
import { useAuth } from '@hooks/useAuth';
import { useTheme } from '@hooks/useTheme';

export function IdeLayout() {
  const { theme, toggleTheme } = useTheme();
  const { isAuthenticated, isDemoMode, email, role, signOut } = useAuth();
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const activeView = searchParams.get('view') || 'explorer';

  return (
    <div className="flex h-screen w-screen flex-col overflow-hidden bg-light-surface text-light-on-surface dark:bg-dark-surface dark:text-dark-on-surface">
      {/* Top Titlebar */}
      <header className="flex h-9 shrink-0 items-center justify-between border-b border-light-border bg-light-surface-sidebar px-3 dark:border-dark-border dark:bg-dark-surface-sidebar">
        <div className="flex items-center gap-2 text-xs font-medium">
          <Terminal className="h-4 w-4 text-light-primary dark:text-dark-primary" />
          <span className="tracking-tight">DevPilot AI</span>
          <span className="text-light-muted-text dark:text-dark-muted-text">/</span>
          <span className="text-light-secondary-text dark:text-dark-secondary-text">
            workspace
          </span>
        </div>

        <div className="flex items-center gap-1.5">
          {isAuthenticated ? (
            <>
              {isDemoMode && (
                <span className="rounded-xs bg-warning/20 px-1.5 py-0.5 text-[10px] font-semibold uppercase text-warning">
                  DEMO ({role || 'user'})
                </span>
              )}
              <span className="hidden text-[11px] text-light-secondary-text sm:inline dark:text-dark-secondary-text">
                {email}
              </span>
              <IconButton
                label="Sign Out"
                onClick={() => {
                  signOut();
                  navigate('/login');
                }}
              >
                <LogOut className="h-3.5 w-3.5" />
              </IconButton>
            </>
          ) : (
            <IconButton label="Sign In" onClick={() => navigate('/login')}>
              <LogIn className="h-3.5 w-3.5" />
            </IconButton>
          )}
          <IconButton
            label={theme === 'dark' ? 'Switch to light theme' : 'Switch to dark theme'}
            onClick={toggleTheme}
          >
            {theme === 'dark' ? (
              <Sun className="h-3.5 w-3.5" />
            ) : (
              <Moon className="h-3.5 w-3.5" />
            )}
          </IconButton>
        </div>
      </header>

      {/* Main IDE Body */}
      <div className="flex min-h-0 flex-1">
        {/* Activity Bar (48px) */}
        <aside
          aria-label="Activity Bar"
          className="flex w-12 shrink-0 flex-col items-center justify-between border-r border-light-border bg-light-surface-sidebar py-2 dark:border-dark-border dark:bg-dark-surface-sidebar"
        >
          <div className="flex flex-col items-center gap-2">
            <IconButton
              label="Explorer"
              active={activeView === 'explorer'}
              onClick={() => setSearchParams({ view: 'explorer' })}
            >
              <Files className="h-5 w-5" />
            </IconButton>
            <IconButton
              label="Search"
              active={activeView === 'search'}
              onClick={() => setSearchParams({ view: 'search' })}
            >
              <Search className="h-5 w-5" />
            </IconButton>
            <IconButton
              label="Source Control"
              active={activeView === 'git'}
              onClick={() => setSearchParams({ view: 'git' })}
            >
              <GitBranch className="h-5 w-5" />
            </IconButton>
            <IconButton
              label="Project History"
              active={activeView === 'history'}
              onClick={() => setSearchParams({ view: 'history' })}
            >
              <History className="h-5 w-5" />
            </IconButton>
            <IconButton
              label="Code Score"
              active={activeView === 'score'}
              onClick={() => setSearchParams({ view: 'score' })}
            >
              <Award className="h-5 w-5" />
            </IconButton>
          </div>

          <div className="flex flex-col items-center gap-2">
            <IconButton label="Settings">
              <Settings className="h-5 w-5" />
            </IconButton>
          </div>
        </aside>

        {/* Workspace Area */}
        <main className="flex min-w-0 flex-1 flex-col bg-light-surface-editor dark:bg-dark-surface-editor">
          <Outlet />
        </main>
      </div>

      {/* Status Bar */}
      <footer className="flex h-6 shrink-0 items-center justify-between border-t border-light-border bg-light-surface-sidebar px-3 text-[11px] text-light-secondary-text dark:border-dark-border dark:bg-dark-surface-sidebar dark:text-dark-secondary-text">
        <div className="flex items-center gap-3">
          <span className="inline-flex items-center gap-1">
            <GitBranch className="h-3 w-3 text-light-primary dark:text-dark-primary" />
            develop
          </span>
          <span>Ready</span>
        </div>
        <div className="flex items-center gap-3 font-code">
          <span>UTF-8</span>
          <span>TypeScript</span>
        </div>
      </footer>
    </div>
  );
}
