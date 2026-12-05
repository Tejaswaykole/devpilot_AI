export type ExecutionStatus =
  | 'pending'
  | 'running'
  | 'completed'
  | 'failed'
  | 'timeout'
  | 'stopped'
  | 'unavailable';

export interface ExecutionSession {
  session_id: string;
  user_id: string;
  project_id: string;
  file_path: string;
  runtime: string;
  status: ExecutionStatus;
  exit_code: number | null;
  timeout_seconds: number;
  started_at: string;
  completed_at: string | null;
}

export interface ExecutionOutput {
  session_id: string;
  stream_type: 'stdout' | 'stderr' | 'system';
  content: string;
  timestamp: string;
}

export interface RuntimeErrorEvent {
  session_id: string;
  runtime: string;
  error_type: string;
  message: string;
  file_path: string;
  line: number | null;
  column: number | null;
  stack_trace: string | null;
  timestamp: string;
}

export type BottomPanelTab = 'terminal' | 'output' | 'problems' | 'debug' | 'preview';
