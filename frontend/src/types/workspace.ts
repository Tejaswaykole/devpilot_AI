export interface Project {
  id: string;
  owner_id: string;
  name: string;
  description: string;
  created_at: string;
  updated_at: string;
}

export interface FileTreeNode {
  id: string;
  project_id: string;
  parent_id: string | null;
  name: string;
  path: string;
  is_folder: boolean;
  language: string | null;
  version: number;
  updated_at: string;
  children: FileTreeNode[];
}

export interface FileNode {
  id: string;
  project_id: string;
  parent_id: string | null;
  name: string;
  path: string;
  is_folder: boolean;
  language: string | null;
  content: string;
  version: number;
  created_at: string;
  updated_at: string;
}

export interface EditorTab {
  fileId: string;
  projectId: string;
  name: string;
  path: string;
  language: string;
  content: string;
  savedContent: string;
  version: number;
  isDirty: boolean;
}

export interface LanguageConfig {
  id: string;
  displayName: string;
  extensions: string[];
  monacoLanguage: string;
  iconColorClass: string;
  enabled: boolean;
}
