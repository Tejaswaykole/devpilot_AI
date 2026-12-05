import { RotateCcw } from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';
import { IconButton } from '@components/IconButton';
import { api } from '@services/api';

export function ProjectHistoryPanel({
  projectId,
  onRestored,
}: {
  projectId: string | null;
  onRestored: () => void;
}) {
  const [items, setItems] = useState<
    Array<{
      id: string;
      file_id: string;
      file_path: string;
      version: number;
      change_type: string;
      change_source: string;
      created_at: string;
    }>
  >([]);

  const load = useCallback(async () => {
    if (!projectId) return;
    setItems(await api.getProjectHistory(projectId));
  }, [projectId]);

  useEffect(() => {
    void load();
  }, [load]);

  if (!projectId) {
    return <div className="p-3 text-xs text-light-muted-text">Select a project first.</div>;
  }

  return (
    <div className="flex flex-1 flex-col overflow-y-auto p-2.5 text-xs">
      <div className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-light-secondary-text dark:text-dark-secondary-text">
        Project History
      </div>
      {items.length === 0 ? (
        <p className="text-light-muted-text dark:text-dark-muted-text">
          No file changes recorded yet.
        </p>
      ) : (
        <div className="space-y-1.5">
          {items.map((h) => (
            <div
              key={h.id}
              className="flex items-center justify-between gap-2 rounded-sm border border-light-border p-1.5 dark:border-dark-border"
            >
              <div className="min-w-0">
                <div className="truncate font-code text-[11px]">{h.file_path}</div>
                <div className="text-[10px] text-light-muted-text">
                  v{h.version} · {h.change_type} ({h.change_source})
                </div>
              </div>
              <IconButton
                label="Restore previous version"
                onClick={async () => {
                  if (!window.confirm(`Restore "${h.file_path}" to previous version?`)) return;
                  await api.restoreProjectVersion(projectId, h.id);
                  await load();
                  onRestored();
                }}
              >
                <RotateCcw className="h-3 w-3" />
              </IconButton>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
