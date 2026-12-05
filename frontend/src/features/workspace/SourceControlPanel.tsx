import { Check, GitBranch, Minus, Plus, RefreshCw } from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';
import { IconButton } from '@components/IconButton';
import { api } from '@services/api';

export function SourceControlPanel({ projectId }: { projectId: string | null }) {
  const [initialized, setInitialized] = useState(false);
  const [branch, setBranch] = useState<string | null>(null);
  const [changes, setChanges] = useState<
    Array<{ path: string; staged: boolean; unstaged: boolean; status: string }>
  >([]);
  const [commits, setCommits] = useState<
    Array<{ hash: string; author: string; date: string; message: string }>
  >([]);
  const [message, setMessage] = useState('');
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    if (!projectId) return;
    try {
      setError(null);
      const st = await api.gitStatus(projectId);
      setInitialized(st.initialized);
      setBranch(st.branch);
      setChanges(st.changes);
      if (st.initialized) {
        setCommits(await api.gitLog(projectId));
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Git status failed.');
    }
  }, [projectId]);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  if (!projectId) {
    return <div className="p-3 text-xs text-light-muted-text">Select a project first.</div>;
  }

  return (
    <div className="flex flex-1 flex-col overflow-y-auto p-2.5 text-xs">
      <div className="flex items-center justify-between">
        <span className="text-[11px] font-semibold uppercase tracking-wider text-light-secondary-text dark:text-dark-secondary-text">
          Source Control
        </span>
        <IconButton label="Refresh Git" onClick={() => void refresh()}>
          <RefreshCw className="h-3.5 w-3.5" />
        </IconButton>
      </div>

      {!initialized ? (
        <div className="mt-3 space-y-2">
          <p className="text-light-muted-text dark:text-dark-muted-text">
            This project is not initialized as a Git repository yet.
          </p>
          <button
            type="button"
            onClick={async () => {
              await api.gitInit(projectId);
              await refresh();
            }}
            className="w-full rounded-sm bg-light-primary py-1 text-xs font-medium text-light-on-primary dark:bg-dark-primary dark:text-dark-on-primary"
          >
            Initialize Git Repository
          </button>
        </div>
      ) : (
        <div className="mt-2 space-y-3">
          <div className="inline-flex items-center gap-1 text-[11px] text-light-secondary-text dark:text-dark-secondary-text">
            <GitBranch className="h-3 w-3" />
            <span>{branch}</span>
          </div>

          <div className="space-y-1">
            <input
              type="text"
              value={message}
              onChange={(e) => setMessage(e.target.value)}
              placeholder="Commit message..."
              className="w-full rounded-sm border border-light-border bg-light-surface px-2 py-1 text-xs focus:border-light-primary focus:outline-none dark:border-dark-border dark:bg-dark-surface dark:focus:border-dark-primary"
            />
            <button
              type="button"
              disabled={!message.trim()}
              onClick={async () => {
                try {
                  setError(null);
                  await api.gitCommit(projectId, message.trim());
                  setMessage('');
                  await refresh();
                } catch (err) {
                  setError(err instanceof Error ? err.message : 'Commit failed.');
                }
              }}
              className="inline-flex w-full items-center justify-center gap-1 rounded-sm bg-light-primary py-1 text-xs font-medium text-light-on-primary disabled:opacity-40 dark:bg-dark-primary dark:text-dark-on-primary"
            >
              <Check className="h-3 w-3" />
              Commit Staged
            </button>
          </div>

          {error && <p className="text-[11px] text-error">{error}</p>}

          <div className="space-y-1">
            <div className="text-[10px] font-semibold uppercase text-light-muted-text">
              Changes ({changes.length})
            </div>
            {changes.map((c) => (
              <div key={c.path} className="flex items-center justify-between gap-1 rounded-xs py-0.5">
                <span className="truncate font-code text-[11px]">{c.path}</span>
                <div className="flex items-center gap-1">
                  <span className="text-[10px] text-light-muted-text">
                    {c.staged ? 'S' : 'U'}
                  </span>
                  {c.staged ? (
                    <IconButton
                      label="Unstage"
                      onClick={async () => {
                        await api.gitUnstage(projectId, c.path);
                        await refresh();
                      }}
                    >
                      <Minus className="h-3 w-3" />
                    </IconButton>
                  ) : (
                    <IconButton
                      label="Stage"
                      onClick={async () => {
                        await api.gitStage(projectId, c.path);
                        await refresh();
                      }}
                    >
                      <Plus className="h-3 w-3" />
                    </IconButton>
                  )}
                </div>
              </div>
            ))}
          </div>

          {commits.length > 0 && (
            <div className="space-y-1 border-t border-light-border pt-2 dark:border-dark-border">
              <div className="text-[10px] font-semibold uppercase text-light-muted-text">
                Commits
              </div>
              {commits.map((cm) => (
                <div key={cm.hash} className="rounded-xs border border-light-border p-1.5 dark:border-dark-border">
                  <div className="font-medium">{cm.message}</div>
                  <div className="font-code text-[10px] text-light-muted-text">
                    {cm.hash} · {cm.author}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
