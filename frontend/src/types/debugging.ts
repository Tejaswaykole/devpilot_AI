export type ExplanationMode = 'beginner' | 'professional';
export type RiskLevel = 'low' | 'medium' | 'high';
export type ChangeStatus = 'pending' | 'applied' | 'rejected' | 'rolled_back';

export interface InvestigationResult {
  investigation_id: string;
  error_summary: string;
  error_category: string;
  root_cause: string;
  affected_files: string[];
  reasoning: string;
  suggested_solutions: string[];
  confidence: string;
  recommended_next_action: string;
  mode: ExplanationMode;
}

export interface FilePatch {
  file_path: string;
  original_content: string;
  replacement_content: string;
  change_description: string;
}

export interface PatchProposal {
  patch_id: string;
  project_id: string;
  explanation: string;
  risk_level: RiskLevel;
  expected_outcome: string;
  files: FilePatch[];
}

export interface AppliedFileSnapshot {
  file_id: string;
  file_path: string;
  previous_content: string;
  new_content: string;
  previous_version: number;
  new_version: number;
}

export interface ChangeHistoryRecord {
  change_id: string;
  project_id: string;
  owner_id: string;
  conversation_id: string | null;
  patch_id: string;
  explanation: string;
  risk_level: RiskLevel;
  status: ChangeStatus;
  file_changes: AppliedFileSnapshot[];
  created_at: string;
}
