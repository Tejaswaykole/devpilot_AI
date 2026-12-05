import { AlertTriangle, ChevronDown, ChevronUp, Terminal, Trash2 } from 'lucide-react';
import { IconButton } from '@components/IconButton';
import { WebPreview } from '@features/preview/WebPreview';
import type { BottomPanelTab, ExecutionOutput, RuntimeErrorEvent } from '@/types/execution';

interface BottomPanelProps {
  isOpen: boolean;
  onToggle: () => void;
  activeTab: BottomPanelTab;
  onSelectTab: (tab: BottomPanelTab) => void;
  outputs: ExecutionOutput[];
  errors: RuntimeErrorEvent[];
  onClearOutputs: () => void;
  onNavigateError: (filePath: string, line: number | null) => void;
  previewHtml: string | null;
  onPreviewError: (msg: string) => void;
}

const TABS: Array<{ id: BottomPanelTab; label: string }> = [
  { id: 'terminal', label: 'Terminal' },
  { id: 'output', label: 'Output' },
  { id: 'problems', label: 'Problems' },
  { id: 'debug', label: 'Debug Console' },
  { id: 'preview', label: 'Preview' },
];

export function BottomPanel({
  isOpen,
  onToggle,
  activeTab,
  onSelectTab,
  outputs,
  errors,
  onClearOutputs,
  onNavigateError,
  previewHtml,
  onPreviewError,
}: BottomPanelProps) {
  return (
    <section
      aria-label="Bottom Panel"
      className={[
        'flex shrink-0 flex-col border-t border-light-border bg-light-surface-sidebar transition-all duration-150 dark:border-dark-border dark:bg-dark-surface-sidebar',
        isOpen ? 'h-36' : 'h-8',
      ].join(' ')}
    >
      {/* Tab Bar */}
      <div className="flex h-8 shrink-0 items-center justify-between border-b border-light-border px-2 dark:border-dark-border">
        <div className="flex items-center gap-1">
          {TABS.map((t) => {
            const isActive = activeTab === t.id && isOpen;
            return (
              <button
                key={t.id}
                type="button"
                onClick={() => {
                  onSelectTab(t.id);
                  if (!isOpen) onToggle();
                }}
                className={[
                  'rounded-sm px-2 py-0.5 text-[11px] font-medium transition-colors',
                  isActive
                    ? 'bg-light-surface-editor text-light-on-surface dark:bg-dark-surface-editor dark:text-dark-on-surface'
                    : 'text-light-secondary-text hover:text-light-on-surface dark:text-dark-secondary-text dark:hover:text-dark-on-surface',
                ].join(' ')}
              >
                {t.label}
                {t.id === 'problems' && errors.length > 0 ? ` (${errors.length})` : ''}
              </button>
            );
          })}
        </div>

        <div className="flex items-center gap-1">
          <IconButton label="Clear output" onClick={onClearOutputs}>
            <Trash2 className="h-3.5 w-3.5" />
          </IconButton>
          <IconButton label={isOpen ? 'Collapse panel' : 'Expand panel'} onClick={onToggle}>
            {isOpen ? (
              <ChevronDown className="h-3.5 w-3.5" />
            ) : (
              <ChevronUp className="h-3.5 w-3.5" />
            )}
          </IconButton>
        </div>
      </div>

      {/* Content */}
      {isOpen && (
        <div className="min-h-0 flex-1 overflow-y-auto bg-light-surface-editor p-2 font-code text-xs dark:bg-dark-surface-editor">
          {(activeTab === 'terminal' || activeTab === 'output' || activeTab === 'debug') && (
            <div className="space-y-1">
              {outputs.length === 0 ? (
                <div className="flex items-center gap-1.5 text-light-muted-text dark:text-dark-muted-text">
                  <Terminal className="h-3.5 w-3.5" />
                  <span>No execution output yet. Click Run to execute the active file.</span>
                </div>
              ) : (
                outputs.map((out, idx) => (
                  <div
                    key={`${out.session_id}-${idx}`}
                    className={
                      out.stream_type === 'stderr'
                        ? 'text-error'
                        : out.stream_type === 'system'
                          ? 'text-light-secondary-text dark:text-dark-secondary-text'
                          : 'text-light-on-surface dark:text-dark-on-surface'
                    }
                  >
                    {out.content}
                  </div>
                ))
              )}
            </div>
          )}

          {activeTab === 'problems' && (
            <div className="space-y-1 font-sans">
              {errors.length === 0 ? (
                <p className="text-light-muted-text dark:text-dark-muted-text">
                  No runtime problems detected.
                </p>
              ) : (
                errors.map((err, idx) => (
                  <button
                    key={`${err.session_id}-${idx}`}
                    type="button"
                    onClick={() => onNavigateError(err.file_path, err.line)}
                    className="flex w-full items-center justify-between rounded-sm px-2 py-1 text-left text-xs hover:bg-light-surface-panel dark:hover:bg-dark-surface-elevated"
                  >
                    <span className="inline-flex items-center gap-1.5 text-error">
                      <AlertTriangle className="h-3.5 w-3.5 shrink-0" />
                      <span>{err.message}</span>
                    </span>
                    <span className="font-code text-[11px] text-light-muted-text dark:text-dark-muted-text">
                      {err.file_path}
                      {err.line ? `:${err.line}` : ''}
                    </span>
                  </button>
                ))
              )}
            </div>
          )}

          {activeTab === 'preview' && (
            <div className="h-full font-sans">
              {previewHtml ? (
                <WebPreview htmlContent={previewHtml} onRuntimeError={onPreviewError} />
              ) : (
                <p className="text-light-muted-text dark:text-dark-muted-text">
                  Open an HTML file to preview it here.
                </p>
              )}
            </div>
          )}
        </div>
      )}
    </section>
  );
}
