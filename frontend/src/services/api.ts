import type { FileNode, FileTreeNode, Project } from '@/types/workspace';
import type { ExecutionSession } from '@/types/execution';
import type {
  ChangeHistoryRecord,
  ExplanationMode,
  InvestigationResult,
  PatchProposal,
} from '@/types/debugging';

const DEFAULT_API_BASE =
  typeof window !== 'undefined' &&
  window.location.hostname !== 'localhost' &&
  window.location.hostname !== '127.0.0.1'
    ? 'https://devpilot-ai-7glj.onrender.com'
    : 'http://localhost:8000';

const API_BASE =
  import.meta.env.VITE_API_BASE_URL?.replace(/\/$/, '') || DEFAULT_API_BASE;

function getAuthHeaders(): Record<string, string> {
  const token = localStorage.getItem('devpilot-access-token');
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...getAuthHeaders(),
      ...(init?.headers ?? {}),
    },
    ...init,
  });

  if (res.status === 401) {
    localStorage.removeItem('devpilot-access-token');
    localStorage.removeItem('devpilot-user-email');
    if (window.location.pathname !== '/login') {
      window.location.href = '/login';
    }
    throw new Error('Session expired or unauthenticated. Please sign in.');
  }

  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (body?.detail) detail = String(body.detail);
    } catch {
      // ignore non-JSON error body
    }
    throw new Error(detail);
  }

  if (res.status === 204) {
    return undefined as T;
  }

  return res.json() as Promise<T>;
}

export const api = {
  // Projects
  listProjects(params?: { search?: string; sortBy?: string; order?: string }) {
    const qs = new URLSearchParams();
    if (params?.search) qs.set('search', params.search);
    if (params?.sortBy) qs.set('sort_by', params.sortBy);
    if (params?.order) qs.set('order', params.order);
    const query = qs.toString();
    return request<Project[]>(`/api/projects${query ? `?${query}` : ''}`);
  },

  createProject(payload: { name: string; description?: string }) {
    return request<Project>('/api/projects', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  updateProject(projectId: string, payload: { name?: string; description?: string }) {
    return request<Project>(`/api/projects/${projectId}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    });
  },

  deleteProject(projectId: string) {
    return request<void>(`/api/projects/${projectId}`, {
      method: 'DELETE',
    });
  },

  // Files & Folders
  getProjectTree(projectId: string) {
    return request<FileTreeNode[]>(`/api/projects/${projectId}/tree`);
  },

  createFile(
    projectId: string,
    payload: {
      name: string;
      parent_id?: string | null;
      is_folder: boolean;
      language?: string | null;
      content?: string;
    },
  ) {
    return request<FileNode>(`/api/projects/${projectId}/files`, {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  getFile(projectId: string, fileId: string) {
    return request<FileNode>(`/api/projects/${projectId}/files/${fileId}`);
  },

  renameFile(projectId: string, fileId: string, name: string) {
    return request<FileNode>(`/api/projects/${projectId}/files/${fileId}/rename`, {
      method: 'PATCH',
      body: JSON.stringify({ name }),
    });
  },

  saveFileContent(projectId: string, fileId: string, content: string, version: number) {
    return request<FileNode>(`/api/projects/${projectId}/files/${fileId}/content`, {
      method: 'PUT',
      body: JSON.stringify({ content, version }),
    });
  },

  deleteFile(projectId: string, fileId: string) {
    return request<void>(`/api/projects/${projectId}/files/${fileId}`, {
      method: 'DELETE',
    });
  },

  // AI Assistant (/api/v1/ai)
  aiChat(payload: {
    project_id: string;
    prompt: string;
    conversation_id?: string | null;
    active_file_id?: string | null;
    selected_code?: string | null;
  }) {
    return request<{
      conversation_id: string;
      intent: string;
      message: {
        id: string;
        role: 'assistant';
        content: string;
        referenced_files: Array<{ file_id: string; path: string; symbols: string[] }>;
      };
    }>('/api/v1/ai/chat', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  aiProjectSummary(projectId: string) {
    return request<{
      project_name: string;
      total_files: number;
      total_folders: number;
      frameworks: string[];
      entry_points: string[];
    }>(`/api/v1/ai/project-summary?project_id=${encodeURIComponent(projectId)}`, {
      method: 'POST',
    });
  },

  deleteAiConversation(conversationId: string) {
    return request<void>(`/api/v1/ai/conversations/${conversationId}`, {
      method: 'DELETE',
    });
  },

  async aiChatStream(
    payload: {
      project_id: string;
      prompt: string;
      conversation_id?: string | null;
      active_file_id?: string | null;
      selected_code?: string | null;
      model?: string | null;
    },
    onChunk: (chunk: string) => void,
    signal?: AbortSignal,
  ): Promise<void> {
    const res = await fetch(`${API_BASE}/api/v1/ai/chat`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...getAuthHeaders(),
      },
      body: JSON.stringify({ ...payload, stream: true }),
      signal,
    });

    if (res.status === 401) {
      throw new Error('Session expired or unauthenticated. Please sign in.');
    }
    if (!res.ok || !res.body) {
      throw new Error(`Streaming failed (${res.status})`);
    }

    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';

    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');
      buffer = lines.pop() ?? '';
      for (const line of lines) {
        if (!line.startsWith('data: ')) continue;
        const data = line.slice(6);
        if (data === '[DONE]') return;
        try {
          onChunk(JSON.parse(data));
        } catch {
          onChunk(data);
        }
      }
    }
  },

  // Execution (/api/v1/execution)
  startExecution(payload: { project_id: string; file_path: string; language?: string }) {
    return request<ExecutionSession>('/api/v1/execution/run', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  stopExecution(sessionId: string) {
    return request<ExecutionSession>(`/api/v1/execution/${sessionId}/stop`, {
      method: 'POST',
    });
  },

  async getExecutionOutputs(sessionId: string) {
    const res = await fetch(`${API_BASE}/api/v1/execution/${sessionId}/stream`, {
      headers: getAuthHeaders(),
    });
    if (!res.ok) return [];
    const text = await res.text();
    const outputs: Array<{
      session_id: string;
      stream_type: 'stdout' | 'stderr' | 'system';
      content: string;
      timestamp: string;
    }> = [];
    for (const line of text.split('\n')) {
      if (!line.startsWith('data: ')) continue;
      const raw = line.slice(6).trim();
      if (raw === '[DONE]') break;
      try {
        outputs.push(JSON.parse(raw));
      } catch {
        // ignore malformed line
      }
    }
    return outputs;
  },

  // Debugging & Safe Patching (/api/v1/debugging)
  investigateError(payload: {
    project_id: string;
    error_message: string;
    file_path?: string | null;
    line?: number | null;
    stack_trace?: string | null;
    mode: ExplanationMode;
  }) {
    return request<InvestigationResult>('/api/v1/debugging/investigate', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  generatePatch(payload: {
    project_id: string;
    prompt: string;
    active_file_path?: string | null;
    error_message?: string | null;
  }) {
    return request<PatchProposal>('/api/v1/debugging/patches/generate', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  applyPatch(payload: {
    patch: PatchProposal;
    approved_files: string[];
    explicit_approval: boolean;
    conversation_id?: string | null;
  }) {
    return request<ChangeHistoryRecord>('/api/v1/debugging/patches/apply', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  rejectPatch(patchId: string) {
    return request<{ patch_id: string; status: string }>(
      `/api/v1/debugging/patches/${patchId}/reject`,
      { method: 'POST' },
    );
  },

  listChangeHistory(projectId: string) {
    return request<ChangeHistoryRecord[]>(
      `/api/v1/debugging/history?project_id=${encodeURIComponent(projectId)}`,
    );
  },

  rollbackChange(changeId: string) {
    return request<ChangeHistoryRecord>(`/api/v1/debugging/history/${changeId}/rollback`, {
      method: 'POST',
    });
  },

  staticReview(payload: { file_path: string; content: string; language?: string }) {
    return request<{
      file_path: string;
      language: string;
      parser_supported: boolean;
      symbols_count: number;
      imports_count: number;
      issues: Array<{ line: number; severity: string; message: string }>;
    }>('/api/v1/debugging/static-review', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  // Workspace Search, Git, History & State (/api/v1/workspace)
  searchProject(payload: {
    project_id: string;
    query: string;
    case_sensitive?: boolean;
    whole_word?: boolean;
    use_regex?: boolean;
    extension_filter?: string;
  }) {
    return request<{
      total_matches: number;
      files: Array<{
        file_id: string;
        file_path: string;
        matches: Array<{ line: number; column: number; preview: string; match: string }>;
      }>;
    }>('/api/v1/workspace/search', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  gitStatus(projectId: string) {
    return request<{
      initialized: boolean;
      branch: string | null;
      changes: Array<{ path: string; staged: boolean; unstaged: boolean; status: string }>;
    }>(`/api/v1/workspace/git/status?project_id=${encodeURIComponent(projectId)}`);
  },

  gitInit(projectId: string) {
    return request<{ initialized: boolean; branch: string }>(
      `/api/v1/workspace/git/init?project_id=${encodeURIComponent(projectId)}`,
      { method: 'POST' },
    );
  },

  gitStage(projectId: string, filePath: string) {
    return request<{ status: string }>('/api/v1/workspace/git/stage', {
      method: 'POST',
      body: JSON.stringify({ project_id: projectId, file_path: filePath }),
    });
  },

  gitUnstage(projectId: string, filePath: string) {
    return request<{ status: string }>('/api/v1/workspace/git/unstage', {
      method: 'POST',
      body: JSON.stringify({ project_id: projectId, file_path: filePath }),
    });
  },

  gitCommit(projectId: string, message: string) {
    return request<{ status: string; message: string }>('/api/v1/workspace/git/commit', {
      method: 'POST',
      body: JSON.stringify({ project_id: projectId, message }),
    });
  },

  gitLog(projectId: string) {
    return request<Array<{ hash: string; author: string; date: string; message: string }>>(
      `/api/v1/workspace/git/log?project_id=${encodeURIComponent(projectId)}`,
    );
  },

  getProjectHistory(projectId: string) {
    return request<
      Array<{
        id: string;
        file_id: string;
        file_path: string;
        version: number;
        change_type: string;
        change_source: string;
        created_at: string;
      }>
    >(`/api/v1/workspace/history/${encodeURIComponent(projectId)}`);
  },

  restoreProjectVersion(projectId: string, historyId: string) {
    return request<{ status: string; file_id: string; version: number; content: string }>(
      `/api/v1/workspace/history/${encodeURIComponent(projectId)}/restore/${encodeURIComponent(historyId)}`,
      { method: 'POST' },
    );
  },

  getWorkspaceState() {
    return request<{
      last_project_id: string | null;
      open_tabs: string[];
      active_file_id: string | null;
      bottom_open: boolean;
      bottom_tab: string;
      sidebar_view: string;
    }>('/api/v1/workspace/state');
  },

  saveWorkspaceState(state: {
    last_project_id: string | null;
    open_tabs: string[];
    active_file_id: string | null;
    bottom_open: boolean;
    bottom_tab: string;
    sidebar_view: string;
  }) {
    return request('/api/v1/workspace/state', {
      method: 'PUT',
      body: JSON.stringify(state),
    });
  },

  // Code Score (/api/v1/code-score)
  evaluateCodeScore(payload: {
    project_id: string;
    mode: 'static' | 'ai_assisted';
    problem_statement?: string;
  }) {
    return request<{
      evaluation_id: string;
      mode: 'static' | 'ai_assisted';
      overall_score: number;
      ruleset_version: string;
      model_name: string | null;
      dimensions: Array<{
        id: string;
        name: string;
        status: 'evaluated' | 'not_applicable' | 'unavailable';
        score: number;
        max_score: number;
        findings_count: number;
      }>;
      findings: Array<{
        rule_id: string;
        dimension: string;
        severity: 'critical' | 'high' | 'medium' | 'low';
        file_path: string;
        line: number | null;
        message: string;
        recommendation: string;
      }>;
      created_at: string;
    }>('/api/v1/code-score/evaluate', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  getCodeScoreHistory(projectId: string) {
    return request<
      Array<{
        evaluation_id: string;
        mode: 'static' | 'ai_assisted';
        overall_score: number;
        created_at: string;
      }>
    >(`/api/v1/code-score/history/${encodeURIComponent(projectId)}`);
  },
};
