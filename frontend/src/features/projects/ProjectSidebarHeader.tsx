import { FolderOpen, FolderPlus, Pencil, Plus, Search, Trash2 } from 'lucide-react';
import { useRef, useState } from 'react';
import { IconButton } from '@components/IconButton';
import type { Project } from '@/types/workspace';

interface ProjectSidebarHeaderProps {
  projects: Project[];
  activeProject: Project | null;
  search: string;
  onSearchChange: (value: string) => void;
  onSelectProject: (project: Project) => void;
  onCreateProject: (name: string, description: string) => Promise<void>;
  onOpenLocalFolder?: (files: FileList) => Promise<void>;
  onRenameProject: (projectId: string, name: string) => Promise<void>;
  onDeleteProject: (projectId: string) => Promise<void>;
}

export function ProjectSidebarHeader({
  projects,
  activeProject,
  search,
  onSearchChange,
  onSelectProject,
  onCreateProject,
  onOpenLocalFolder,
  onRenameProject,
  onDeleteProject,
}: ProjectSidebarHeaderProps) {
  const [isCreating, setIsCreating] = useState(false);
  const [newName, setNewName] = useState('');
  const [newDesc, setNewDesc] = useState('');
  const folderRef = useRef<HTMLInputElement | null>(null);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newName.trim()) return;
    await onCreateProject(newName.trim(), newDesc.trim());
    setNewName('');
    setNewDesc('');
    setIsCreating(false);
  };

  const handleRename = async () => {
    if (!activeProject) return;
    const next = window.prompt('Rename project:', activeProject.name);
    if (next && next.trim() && next.trim() !== activeProject.name) {
      await onRenameProject(activeProject.id, next.trim());
    }
  };

  const handleDelete = async () => {
    if (!activeProject) return;
    if (window.confirm(`Delete project "${activeProject.name}" and all its files?`)) {
      await onDeleteProject(activeProject.id);
    }
  };

  return (
    <div className="border-b border-light-border p-2.5 dark:border-dark-border">
      <div className="flex items-center justify-between gap-1">
        <span className="text-[11px] font-semibold uppercase tracking-wider text-light-secondary-text dark:text-dark-secondary-text">
          Projects
        </span>
        <div className="flex items-center gap-0.5">
          <input
            ref={folderRef}
            type="file"
            multiple
            webkitdirectory=""
            className="hidden"
            onChange={(e) => {
              if (e.target.files && e.target.files.length > 0) {
                void onOpenLocalFolder?.(e.target.files);
                e.target.value = '';
              }
            }}
          />
          <IconButton label="Open Folder from PC" onClick={() => folderRef.current?.click()}>
            <FolderOpen className="h-3.5 w-3.5" />
          </IconButton>
          <IconButton label="New Project" onClick={() => setIsCreating((v) => !v)}>
            <Plus className="h-3.5 w-3.5" />
          </IconButton>
          {activeProject && (
            <>
              <IconButton label="Rename Project" onClick={handleRename}>
                <Pencil className="h-3.5 w-3.5" />
              </IconButton>
              <IconButton label="Delete Project" onClick={handleDelete}>
                <Trash2 className="h-3.5 w-3.5" />
              </IconButton>
            </>
          )}
        </div>
      </div>

      {/* Search */}
      <div className="relative mt-2">
        <Search className="pointer-events-none absolute left-2 top-1/2 h-3 w-3 -translate-y-1/2 text-light-muted-text dark:text-dark-muted-text" />
        <input
          type="text"
          value={search}
          onChange={(e) => onSearchChange(e.target.value)}
          placeholder="Filter projects..."
          className="w-full rounded-sm border border-light-border bg-light-surface py-1 pl-6 pr-2 text-xs text-light-on-surface placeholder:text-light-muted-text focus:border-light-primary focus:outline-none dark:border-dark-border dark:bg-dark-surface dark:text-dark-on-surface dark:focus:border-dark-primary"
        />
      </div>

      {/* Project Selector */}
      <select
        aria-label="Active Project"
        value={activeProject?.id ?? ''}
        onChange={(e) => {
          const found = projects.find((p) => p.id === e.target.value);
          if (found) onSelectProject(found);
        }}
        className="mt-2 w-full rounded-sm border border-light-border bg-light-surface px-2 py-1 text-xs font-medium text-light-on-surface focus:border-light-primary focus:outline-none dark:border-dark-border dark:bg-dark-surface dark:text-dark-on-surface dark:focus:border-dark-primary"
      >
        {projects.length === 0 ? (
          <option value="">No projects</option>
        ) : (
          projects.map((p) => (
            <option key={p.id} value={p.id}>
              {p.name}
            </option>
          ))
        )}
      </select>

      {isCreating && (
        <form onSubmit={handleCreate} className="mt-2 space-y-1.5 rounded-sm border border-light-border bg-light-surface p-2 dark:border-dark-border dark:bg-dark-surface">
          <input
            type="text"
            value={newName}
            onChange={(e) => setNewName(e.target.value)}
            placeholder="Project name"
            autoFocus
            className="w-full rounded-sm border border-light-border bg-transparent px-2 py-1 text-xs focus:border-light-primary focus:outline-none dark:border-dark-border dark:focus:border-dark-primary"
          />
          <input
            type="text"
            value={newDesc}
            onChange={(e) => setNewDesc(e.target.value)}
            placeholder="Description (optional)"
            className="w-full rounded-sm border border-light-border bg-transparent px-2 py-1 text-xs focus:border-light-primary focus:outline-none dark:border-dark-border dark:focus:border-dark-primary"
          />
          <div className="flex justify-end gap-1.5">
            <button
              type="button"
              onClick={() => setIsCreating(false)}
              className="rounded-sm px-2 py-0.5 text-[11px] text-light-secondary-text hover:bg-light-surface-panel dark:text-dark-secondary-text dark:hover:bg-dark-surface-elevated"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="inline-flex items-center gap-1 rounded-sm bg-light-primary px-2 py-0.5 text-[11px] font-medium text-light-on-primary dark:bg-dark-primary dark:text-dark-on-primary"
            >
              <FolderPlus className="h-3 w-3" />
              Create
            </button>
          </div>
        </form>
      )}
    </div>
  );
}
