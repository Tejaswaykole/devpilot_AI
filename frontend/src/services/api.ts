import type { FileNode, FileTreeNode, Project } from '@/types/workspace';
import type { ExecutionSession } from '@/types/execution';
import type {
  ChangeHistoryRecord,
  ExplanationMode,
  InvestigationResult,
  PatchProposal,
} from '@/types/debugging';

const API_BASE =
  import.meta.env.VITE_API_BASE_URL?.replace(/\/$/, '') || 'http://localhost:8000';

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
        onChunk(data);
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
};
