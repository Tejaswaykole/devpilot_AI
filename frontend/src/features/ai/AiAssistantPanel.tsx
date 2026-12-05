import { AlertCircle, Bot, FileText, History, Loader2, Play, RotateCcw, Send, Sparkles, Square, Trash2, Wrench } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import { IconButton } from '@components/IconButton';
import { MarkdownMessage } from '@components/MarkdownMessage';
import { api } from '@services/api';
import type { ChangeHistoryRecord, ExplanationMode, PatchProposal } from '@/types/debugging';

interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  referencedFiles?: Array<{ file_id: string; path: string; symbols: string[] }>;
}

interface AiAssistantPanelProps {
  projectId: string | null;
  activeFileId: string | null;
  activeFileName: string | null;
  onPatchGenerated?: (patch: PatchProposal) => void;
  onRollbackApplied?: () => void;
  onRunSuggestedCommand?: (filePath: string) => void;
}

export function AiAssistantPanel({
  projectId,
  activeFileId,
  activeFileName,
  onPatchGenerated,
  onRollbackApplied,
  onRunSuggestedCommand,
}: AiAssistantPanelProps) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [mode, setMode] = useState<ExplanationMode>(() => {
    const saved = localStorage.getItem('devpilot-explanation-mode');
    return saved === 'beginner' || saved === 'professional' ? saved : 'professional';
  });
  const [selectedModel, setSelectedModel] = useState<string>(() => {
    return localStorage.getItem('devpilot-ai-model') || 'openai/gpt-oss-120b';
  });
  const [showHistory, setShowHistory] = useState(false);
  const [history, setHistory] = useState<ChangeHistoryRecord[]>([]);
  const abortRef = useRef<AbortController | null>(null);
  const messagesEndRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loading]);

  // Reset AI chat context when switching projects
  useEffect(() => {
    abortRef.current?.abort();
    setMessages([]);
    setConversationId(null);
    setError(null);
    setHistory([]);
    setLoading(false);
  }, [projectId]);

  const toggleMode = () => {
    const next: ExplanationMode = mode === 'professional' ? 'beginner' : 'professional';
    setMode(next);
    localStorage.setItem('devpilot-explanation-mode', next);
  };

  const loadHistory = async () => {
    if (!projectId) return;
    try {
      const items = await api.listChangeHistory(projectId);
      setHistory(items);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load change history.');
    }
  };

  const handleGeneratePatch = async () => {
    if (!projectId || loading) return;
    setLoading(true);
    setError(null);
    try {
      const patch = await api.generatePatch({
        project_id: projectId,
        prompt: input.trim() || `Fix or improve ${activeFileName || 'the current file'}`,
        active_file_path: activeFileName,
      });
      onPatchGenerated?.(patch);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to generate patch.');
    } finally {
      setLoading(false);
    }
  };

  const handleRollback = async (changeId: string) => {
    try {
      await api.rollbackChange(changeId);
      await loadHistory();
      onRollbackApplied?.();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Rollback failed.');
    }
  };

  const handleCancel = () => {
    abortRef.current?.abort();
    abortRef.current = null;
    setLoading(false);
  };

  const sendPrompt = async (promptText: string) => {
    if (!projectId || !promptText.trim() || loading) return;
    const trimmed = promptText.trim();
    const userMsg: ChatMessage = {
      id: `user-${Date.now()}`,
      role: 'user',
      content: trimmed,
    };
    const assistantId = `assistant-${Date.now()}`;
    setMessages((prev) => [...prev, userMsg, { id: assistantId, role: 'assistant', content: '' }]);
    setInput('');
    setLoading(true);
    setError(null);

    const controller = new AbortController();
    abortRef.current = controller;

    try {
      await api.aiChatStream(
        {
          project_id: projectId,
          prompt: trimmed,
          conversation_id: conversationId,
          active_file_id: activeFileId,
          model: selectedModel,
        },
        (chunk) => {
          setMessages((prev) =>
            prev.map((m) => (m.id === assistantId ? { ...m, content: m.content + chunk } : m)),
          );
        },
        controller.signal,
      );
    } catch (err) {
      if (err instanceof DOMException && err.name === 'AbortError') {
        return;
      }
      setError(err instanceof Error ? err.message : 'AI request failed.');
    } finally {
      abortRef.current = null;
      setLoading(false);
    }
  };

  const handleClear = async () => {
    if (conversationId) {
      try {
        await api.deleteAiConversation(conversationId);
      } catch {
        // ignore cleanup error
      }
    }
    setConversationId(null);
    setMessages([]);
    setError(null);
  };

  return (
    <aside
      aria-label="AI Assistant"
      className="flex w-[350px] shrink-0 flex-col border-l border-light-border bg-light-surface-sidebar transition-all duration-150 dark:border-dark-border dark:bg-dark-surface-sidebar"
    >
      {/* Header */}
      <div className="flex h-9 shrink-0 items-center justify-between border-b border-light-border px-3 dark:border-dark-border">
        <div className="flex items-center gap-1.5 text-xs font-semibold">
          <Bot className="h-3.5 w-3.5 text-light-primary dark:text-dark-primary" />
          <span>DevPilot AI</span>
        </div>
        <div className="flex items-center gap-1">
          <select
            aria-label="Select AI Model"
            value={selectedModel}
            onChange={(e) => {
              setSelectedModel(e.target.value);
              localStorage.setItem('devpilot-ai-model', e.target.value);
            }}
            className="max-w-[115px] truncate rounded-sm border border-light-border bg-light-surface px-1 py-0.5 text-[10px] dark:border-dark-border dark:bg-dark-surface"
          >
            <option value="openai/gpt-oss-120b">GPT-OSS 120B</option>
            <option value="openai/gpt-oss-20b">GPT-OSS 20B</option>
            <option value="qwen/qwen3.8-27b">Qwen 3.8 27B</option>
            <option value="allam-2-7b">Allam 2 7B</option>
          </select>
          <button
            type="button"
            onClick={toggleMode}
            title="Toggle Beginner / Professional explanation mode"
            className="rounded-sm border border-light-border px-1.5 py-0.5 text-[10px] font-medium capitalize dark:border-dark-border"
          >
            {mode}
          </button>
          <IconButton
            label="Change History"
            active={showHistory}
            onClick={() => {
              const next = !showHistory;
              setShowHistory(next);
              if (next) void loadHistory();
            }}
          >
            <History className="h-3.5 w-3.5" />
          </IconButton>
          <IconButton label="Clear Conversation" onClick={handleClear}>
            <Trash2 className="h-3.5 w-3.5" />
          </IconButton>
        </div>
      </div>

      {/* Quick Actions */}
      {projectId && (
        <div className="flex flex-wrap gap-1.5 border-b border-light-border p-2 dark:border-dark-border">
          {activeFileName && (
            <button
              type="button"
              disabled={loading}
              onClick={() => void sendPrompt(`Explain ${activeFileName} and its key symbols.`)}
              className="inline-flex items-center gap-1 rounded-sm border border-light-border bg-light-surface px-2 py-1 text-[11px] hover:bg-light-surface-panel disabled:opacity-50 dark:border-dark-border dark:bg-dark-surface dark:hover:bg-dark-surface-elevated"
            >
              <FileText className="h-3 w-3 text-light-primary dark:text-dark-primary" />
              Explain {activeFileName}
            </button>
          )}
          <button
            type="button"
            disabled={loading}
            onClick={() => void sendPrompt('Summarize the project structure and main entry points.')}
            className="inline-flex items-center gap-1 rounded-sm border border-light-border bg-light-surface px-2 py-1 text-[11px] hover:bg-light-surface-panel disabled:opacity-50 dark:border-dark-border dark:bg-dark-surface dark:hover:bg-dark-surface-elevated"
          >
            <Sparkles className="h-3 w-3 text-light-primary dark:text-dark-primary" />
            Summarize Project
          </button>
          <button
            type="button"
            disabled={loading}
            onClick={() => void handleGeneratePatch()}
            className="inline-flex items-center gap-1 rounded-sm border border-light-border bg-light-surface px-2 py-1 text-[11px] hover:bg-light-surface-panel disabled:opacity-50 dark:border-dark-border dark:bg-dark-surface dark:hover:bg-dark-surface-elevated"
          >
            <Wrench className="h-3 w-3 text-light-primary dark:text-dark-primary" />
            Propose Fix
          </button>
        </div>
      )}

      {showHistory && (
        <div className="max-h-48 overflow-y-auto border-b border-light-border bg-light-surface p-2 text-xs dark:border-dark-border dark:bg-dark-surface">
          <div className="mb-1.5 text-[10px] font-semibold uppercase tracking-wider text-light-muted-text dark:text-dark-muted-text">
            AI Change History
          </div>
          {history.length === 0 ? (
            <p className="text-light-muted-text dark:text-dark-muted-text">No applied changes yet.</p>
          ) : (
            <div className="space-y-1.5">
              {history.map((item) => (
                <div
                  key={item.change_id}
                  className="flex items-center justify-between gap-2 rounded-sm border border-light-border p-1.5 dark:border-dark-border"
                >
                  <div className="min-w-0">
                    <div className="truncate font-medium">{item.explanation}</div>
                    <div className="text-[10px] text-light-muted-text dark:text-dark-muted-text">
                      {item.status} · {item.file_changes.length} file(s)
                    </div>
                  </div>
                  {item.status === 'applied' && (
                    <IconButton label="Rollback change" onClick={() => void handleRollback(item.change_id)}>
                      <RotateCcw className="h-3 w-3" />
                    </IconButton>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Messages */}
      <div className="flex-1 space-y-3 overflow-y-auto p-3 text-xs">
        {!projectId ? (
          <p className="text-light-muted-text dark:text-dark-muted-text">
            Select or create a project to ask DevPilot AI about your code.
          </p>
        ) : messages.length === 0 ? (
          <p className="text-light-muted-text dark:text-dark-muted-text">
            Ask a question about your project, current file, or code architecture.
          </p>
        ) : (
          messages.map((msg) => (
            <div
              key={msg.id}
              className={[
                'dp-fade-in rounded-sm p-2.5',
                msg.role === 'user'
                  ? 'bg-light-primary/10 text-light-on-surface dark:bg-dark-active dark:text-dark-on-surface'
                  : 'border border-light-border bg-light-surface dark:border-dark-border dark:bg-dark-surface-elevated',
              ].join(' ')}
            >
              <div className="mb-1 text-[10px] font-semibold uppercase tracking-wider text-light-muted-text dark:text-dark-muted-text">
                {msg.role === 'user' ? 'You' : 'DevPilot AI'}
              </div>
              {msg.role === 'assistant' ? (
                <>
                  <MarkdownMessage content={msg.content} />
                  {onRunSuggestedCommand &&
                    activeFileName &&
                    /\b(python|node|pytest)\b/.test(msg.content) && (
                      <button
                        type="button"
                        onClick={() => onRunSuggestedCommand(activeFileName)}
                        className="mt-2 inline-flex items-center gap-1 rounded-sm border border-light-border bg-light-surface-panel px-2 py-1 text-[11px] font-medium hover:bg-light-surface-elevated dark:border-dark-border dark:bg-dark-surface dark:hover:bg-dark-hover"
                      >
                        <Play className="h-3 w-3 text-light-primary dark:text-dark-primary" />
                        Run {activeFileName} in Sandbox
                      </button>
                    )}
                </>
              ) : (
                <div className="whitespace-pre-wrap leading-relaxed">{msg.content}</div>
              )}
              {msg.referencedFiles && msg.referencedFiles.length > 0 && (
                <div className="mt-2 flex flex-wrap gap-1 border-t border-light-border pt-1.5 dark:border-dark-border">
                  {msg.referencedFiles.map((ref) => (
                    <span
                      key={ref.file_id}
                      className="rounded-xs bg-light-surface-panel px-1.5 py-0.5 font-code text-[10px] text-light-secondary-text dark:bg-dark-surface-elevated dark:text-dark-secondary-text"
                    >
                      {ref.path}
                    </span>
                  ))}
                </div>
              )}
            </div>
          ))
        )}

        {loading && (
          <div className="flex items-center gap-2 text-light-secondary-text dark:text-dark-secondary-text">
            <Loader2 className="h-3.5 w-3.5 animate-spin" />
            <span>Analyzing project context...</span>
          </div>
        )}

        {error && (
          <div className="flex items-center gap-1.5 rounded-sm border border-error/30 bg-error/10 p-2 text-error">
            <AlertCircle className="h-3.5 w-3.5 shrink-0" />
            <span>{error}</span>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Input */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          void sendPrompt(input);
        }}
        className="border-t border-light-border p-2 dark:border-dark-border"
      >
        <div className="flex items-center gap-1.5">
          <input
            type="text"
            disabled={!projectId || loading}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={projectId ? 'Ask about your code...' : 'Select a project first'}
            className="min-w-0 flex-1 rounded-sm border border-light-border bg-light-surface px-2.5 py-1.5 text-xs focus:border-light-primary focus:outline-none disabled:opacity-50 dark:border-dark-border dark:bg-dark-surface dark:focus:border-dark-primary"
          />
          {loading ? (
            <button
              type="button"
              onClick={handleCancel}
              aria-label="Cancel stream"
              className="inline-flex items-center justify-center rounded-sm bg-error p-1.5 text-on-error"
            >
              <Square className="h-3.5 w-3.5" />
            </button>
          ) : (
            <button
              type="submit"
              disabled={!projectId || !input.trim()}
              aria-label="Send message"
              className="inline-flex items-center justify-center rounded-sm bg-light-primary p-1.5 text-light-on-primary disabled:opacity-40 dark:bg-dark-primary dark:text-dark-on-primary"
            >
              <Send className="h-3.5 w-3.5" />
            </button>
          )}
        </div>
      </form>
    </aside>
  );
}
