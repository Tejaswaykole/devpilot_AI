import { DiffEditor } from '@monaco-editor/react';
import { Check, X } from 'lucide-react';
import { useState } from 'react';
import { useTheme } from '@hooks/useTheme';
import type { PatchProposal } from '@/types/debugging';
import { getMonacoLanguage } from '@utils/languageRegistry';

interface PatchDiffModalProps {
  patch: PatchProposal;
  onApprove: (approvedFiles: string[]) => Promise<void>;
  onReject: () => Promise<void>;
  onCancel: () => void;
}

export function PatchDiffModal({ patch, onApprove, onReject, onCancel }: PatchDiffModalProps) {
  const { theme } = useTheme();
  const [selectedFile, setSelectedFile] = useState(patch.files[0]?.file_path ?? '');
  const [approved, setApproved] = useState<Record<string, boolean>>(() =>
    Object.fromEntries(patch.files.map((f) => [f.file_path, true])),
  );
  const [applying, setApplying] = useState(false);

  const activePatch = patch.files.find((f) => f.file_path === selectedFile) ?? patch.files[0];
  const approvedList = patch.files.filter((f) => approved[f.file_path]).map((f) => f.file_path);

  const handleApply = async () => {
    if (approvedList.length === 0) return;
    setApplying(true);
    try {
      await onApprove(approvedList);
    } finally {
      setApplying(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4">
      <div className="dp-scale-in flex h-[80vh] w-full max-w-5xl flex-col rounded-md border border-light-border bg-light-surface shadow-xl dark:border-dark-border dark:bg-dark-surface-elevated">
        {/* Header */}
        <div className="flex items-center justify-between border-b border-light-border px-4 py-2.5 dark:border-dark-border">
          <div>
            <h2 className="text-sm font-semibold">Review AI Proposed Changes</h2>
            <p className="text-xs text-light-secondary-text dark:text-dark-secondary-text">
              {patch.explanation} · Risk: <span className="uppercase">{patch.risk_level}</span>
            </p>
          </div>
          <button
            type="button"
            onClick={onCancel}
            aria-label="Close diff review"
            className="rounded-sm p-1 hover:bg-light-surface-panel dark:hover:bg-dark-surface-elevated"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* Body */}
        <div className="flex min-h-0 flex-1">
          {/* File list */}
          <div className="w-60 shrink-0 overflow-y-auto border-r border-light-border p-2 dark:border-dark-border">
            {patch.files.map((f) => (
              <div
                key={f.file_path}
                onClick={() => setSelectedFile(f.file_path)}
                className={[
                  'mb-1 flex cursor-pointer items-center justify-between rounded-sm px-2 py-1.5 text-xs',
                  f.file_path === activePatch?.file_path
                    ? 'bg-light-primary/15 text-light-primary dark:bg-dark-primary/15 dark:text-dark-primary'
                    : 'hover:bg-light-surface-panel dark:hover:bg-dark-surface-elevated',
                ].join(' ')}
              >
                <span className="truncate font-code">{f.file_path}</span>
                <input
                  type="checkbox"
                  checked={Boolean(approved[f.file_path])}
                  onChange={(e) =>
                    setApproved((prev) => ({ ...prev, [f.file_path]: e.target.checked }))
                  }
                  onClick={(e) => e.stopPropagation()}
                />
              </div>
            ))}
          </div>

          {/* Diff Editor */}
          <div className="min-w-0 flex-1">
            {activePatch && (
              <DiffEditor
                height="100%"
                original={activePatch.original_content}
                modified={activePatch.replacement_content}
                language={getMonacoLanguage(activePatch.file_path)}
                theme={theme === 'dark' ? 'vs-dark' : 'light'}
                options={{ readOnly: true, renderSideBySide: true, minimap: { enabled: false } }}
              />
            )}
          </div>
        </div>

        {/* Footer */}
        <div className="flex items-center justify-end gap-2 border-t border-light-border px-4 py-2.5 dark:border-dark-border">
          <button
            type="button"
            onClick={onReject}
            className="rounded-sm border border-light-border px-3 py-1 text-xs hover:bg-light-surface-panel dark:border-dark-border dark:hover:bg-dark-surface-elevated"
          >
            Reject All
          </button>
          <button
            type="button"
            disabled={approvedList.length === 0 || applying}
            onClick={handleApply}
            className="inline-flex items-center gap-1 rounded-sm bg-light-primary px-3 py-1 text-xs font-medium text-light-on-primary disabled:opacity-40 dark:bg-dark-primary dark:text-dark-on-primary"
          >
            <Check className="h-3.5 w-3.5" />
            {applying ? 'Applying...' : `Approve & Apply (${approvedList.length})`}
          </button>
        </div>
      </div>
    </div>
  );
}
