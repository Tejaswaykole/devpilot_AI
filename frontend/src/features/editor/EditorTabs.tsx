import { FileSearch, Play, Save, Square, X } from 'lucide-react';
import type { EditorTab } from '@/types/workspace';

interface EditorTabsProps {
  tabs: EditorTab[];
  activeFileId: string | null;
  onSelectTab: (fileId: string) => void;
  onCloseTab: (fileId: string) => void;
  onSaveActive: () => void;
  isSaving: boolean;
  isRunning?: boolean;
  onRunActive?: () => void;
  onStopActive?: () => void;
  onStaticReview?: () => void;
}

export function EditorTabs({
  tabs,
  activeFileId,
  onSelectTab,
  onCloseTab,
  onSaveActive,
  isSaving,
  isRunning = false,
  onRunActive,
  onStopActive,
  onStaticReview,
}: EditorTabsProps) {
  const activeTab = tabs.find((t) => t.fileId === activeFileId) ?? null;

  return (
    <div className="flex h-9 shrink-0 items-center justify-between border-b border-light-border bg-light-surface-sidebar dark:border-dark-border dark:bg-dark-surface-sidebar">
      <div className="flex h-full min-w-0 flex-1 items-center overflow-x-auto">
        {tabs.map((tab) => {
          const isActive = tab.fileId === activeFileId;
          return (
            <div
              key={tab.fileId}
              onClick={() => onSelectTab(tab.fileId)}
              className={[
                'group flex h-full cursor-pointer items-center gap-2 border-r border-light-border px-3 text-xs dark:border-dark-border',
                isActive
                  ? 'bg-light-surface-editor text-light-on-surface dark:bg-dark-surface-editor dark:text-dark-on-surface'
                  : 'text-light-secondary-text hover:bg-light-surface-panel dark:text-dark-secondary-text dark:hover:bg-dark-surface-panel',
              ].join(' ')}
            >
              <span className="truncate">{tab.name}</span>
              {tab.isDirty && (
                <span
                  title="Unsaved changes"
                  className="h-2 w-2 shrink-0 rounded-full bg-light-primary dark:bg-dark-primary"
                />
              )}
              <button
                type="button"
                aria-label={`Close ${tab.name}`}
                onClick={(e) => {
                  e.stopPropagation();
                  onCloseTab(tab.fileId);
                }}
                className="rounded-xs p-0.5 text-light-muted-text opacity-70 hover:bg-light-surface-panel hover:opacity-100 dark:text-dark-muted-text dark:hover:bg-dark-surface-elevated"
              >
                <X className="h-3 w-3" />
              </button>
            </div>
          );
        })}
      </div>

      {activeTab && (
        <div className="flex items-center gap-1.5 px-2">
          {isRunning ? (
            <button
              type="button"
              onClick={onStopActive}
              className="inline-flex items-center gap-1 rounded-sm bg-error px-2 py-1 text-[11px] font-medium text-on-error"
            >
              <Square className="h-3 w-3" />
              Stop
            </button>
          ) : (
            <button
              type="button"
              onClick={onRunActive}
              className="inline-flex items-center gap-1 rounded-sm bg-light-primary px-2 py-1 text-[11px] font-medium text-light-on-primary dark:bg-dark-primary dark:text-dark-on-primary"
            >
              <Play className="h-3 w-3" />
              Run
            </button>
          )}
          {onStaticReview && (
            <button
              type="button"
              onClick={onStaticReview}
              title="Static Code Review (No AI)"
              className="inline-flex items-center gap-1 rounded-sm border border-light-border px-2 py-1 text-[11px] font-medium hover:bg-light-surface-panel dark:border-dark-border dark:hover:bg-dark-surface-elevated"
            >
              <FileSearch className="h-3 w-3" />
              Review
            </button>
          )}
          <button
            type="button"
            disabled={!activeTab.isDirty || isSaving}
            onClick={onSaveActive}
            className="inline-flex items-center gap-1 rounded-sm border border-light-border px-2 py-1 text-[11px] font-medium text-light-on-surface transition-colors hover:bg-light-surface-panel disabled:cursor-not-allowed disabled:opacity-40 dark:border-dark-border dark:text-dark-on-surface dark:hover:bg-dark-surface-elevated"
          >
            <Save className="h-3 w-3" />
            {isSaving ? 'Saving...' : 'Save'}
          </button>
        </div>
      )}
    </div>
  );
}
