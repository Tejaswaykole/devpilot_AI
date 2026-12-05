import { AlertCircle, Code2, Loader2 } from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { AiAssistantPanel } from '@features/ai/AiAssistantPanel';
import { CodeScoreView } from '@features/codeScore/CodeScoreView';
import { PatchDiffModal } from '@features/debugging/PatchDiffModal';
import { CodeEditor } from '@features/editor/CodeEditor';
import { EditorTabs } from '@features/editor/EditorTabs';
import { BottomPanel } from '@features/execution/BottomPanel';
import { FileTree } from '@features/explorer/FileTree';
import { ProjectSidebarHeader } from '@features/projects/ProjectSidebarHeader';
import { ProjectHistoryPanel } from '@features/workspace/ProjectHistoryPanel';
import { SearchPanel } from '@features/workspace/SearchPanel';
import { SourceControlPanel } from '@features/workspace/SourceControlPanel';
import { api } from '@services/api';
import type { PatchProposal } from '@/types/debugging';
import type { BottomPanelTab, ExecutionOutput, RuntimeErrorEvent } from '@/types/execution';
import type { EditorTab, FileTreeNode, Project } from '@/types/workspace';
import { getMonacoLanguage } from '@utils/languageRegistry';

export function WorkspacePage() {
  const [searchParams] = useSearchParams();
  const sidebarView = searchParams.get('view') || 'explorer';
  const [projects, setProjects] = useState<Project[]>([]);
  const [activeProject, setActiveProject] = useState<Project | null>(null);
  const [search, setSearch] = useState('');
  const [tree, setTree] = useState<FileTreeNode[]>([]);
  const [tabs, setTabs] = useState<EditorTab[]>([]);
  const [activeFileId, setActiveFileId] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [bottomOpen, setBottomOpen] = useState(false);
  const [bottomTab, setBottomTab] = useState<BottomPanelTab>('output');
  const [execOutputs, setExecOutputs] = useState<ExecutionOutput[]>([]);
  const [execErrors, setExecErrors] = useState<RuntimeErrorEvent[]>([]);
  const [activeSessionId, setActiveSessionId] = useState<string | null>(null);
  const [isRunning, setIsRunning] = useState(false);
  const [pendingPatch, setPendingPatch] = useState<PatchProposal | null>(null);

  const loadProjects = useCallback(async (query: string) => {
    try {
      setError(null);
      const list = await api.listProjects({ search: query });
      setProjects(list);
      setActiveProject((prev) => {
        if (prev && list.some((p) => p.id === prev.id)) return prev;
        return list[0] ?? null;
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load projects.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadProjects(search);
  }, [loadProjects, search]);

  // Restore last workspace state on mount (backend + per-user localStorage fallback)
  useEffect(() => {
    if (loading || projects.length === 0) return;
    let cancelled = false;
    const userEmail = localStorage.getItem('devpilot-user-email') || 'default';
    const localKey = `devpilot-workspace-state-${userEmail}`;
    void (async () => {
      try {
        let st = await api.getWorkspaceState();
        if (!st.last_project_id) {
          const raw = localStorage.getItem(localKey);
          if (raw) st = JSON.parse(raw);
        }
        if (cancelled) return;
        const proj = projects.find((p) => p.id === st.last_project_id);
        if (proj) {
          setActiveProject(proj);
          setBottomOpen(st.bottom_open);
          setBottomTab((st.bottom_tab as BottomPanelTab) || 'output');
          const restoredTabs: EditorTab[] = [];
          for (const fid of st.open_tabs) {
            try {
              const f = await api.getFile(proj.id, fid);
              restoredTabs.push({
                fileId: f.id,
                projectId: f.project_id,
                name: f.name,
                path: f.path,
                language: getMonacoLanguage(f.name),
                content: f.content,
                savedContent: f.content,
                version: f.version,
                isDirty: false,
              });
            } catch {
              // skip deleted files
            }
          }
          if (!cancelled && restoredTabs.length > 0) {
            setTabs(restoredTabs);
            setActiveFileId(
              restoredTabs.some((t) => t.fileId === st.active_file_id)
                ? st.active_file_id
                : restoredTabs[0].fileId,
            );
          }
        }
      } catch {
        // ignore if no saved state
      }
    })();
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [loading]);

  // Persist workspace state on changes (backend + per-user localStorage)
  useEffect(() => {
    if (loading || !activeProject) return;
    const payload = {
      last_project_id: activeProject.id,
      open_tabs: tabs.map((t) => t.fileId),
      active_file_id: activeFileId,
      bottom_open: bottomOpen,
      bottom_tab: bottomTab,
      sidebar_view: sidebarView,
    };
    const userEmail = localStorage.getItem('devpilot-user-email') || 'default';
    localStorage.setItem(`devpilot-workspace-state-${userEmail}`, JSON.stringify(payload));
    void api.saveWorkspaceState(payload);
  }, [loading, activeProject, tabs, activeFileId, bottomOpen, bottomTab, sidebarView]);

  const loadTree = useCallback(async (projectId: string) => {
    try {
      setError(null);
      const nodes = await api.getProjectTree(projectId);
      setTree(nodes);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load project files.');
    }
  }, []);

  useEffect(() => {
    if (activeProject) {
      void loadTree(activeProject.id);
    } else {
      setTree([]);
    }
  }, [activeProject, loadTree]);

  const handleCreateProject = async (name: string, description: string) => {
    try {
      setError(null);
      const created = await api.createProject({ name, description });
      setProjects((prev) => [created, ...prev]);
      setActiveProject(created);
      setTabs([]);
      setActiveFileId(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create project.');
    }
  };

  const handleRenameProject = async (projectId: string, name: string) => {
    try {
      setError(null);
      const updated = await api.updateProject(projectId, { name });
      setProjects((prev) => prev.map((p) => (p.id === projectId ? updated : p)));
      setActiveProject((prev) => (prev?.id === projectId ? updated : prev));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to rename project.');
    }
  };

  const handleDeleteProject = async (projectId: string) => {
    try {
      setError(null);
      await api.deleteProject(projectId);
      const remaining = projects.filter((p) => p.id !== projectId);
      setProjects(remaining);
      setActiveProject(remaining[0] ?? null);
      setTabs((prev) => prev.filter((t) => t.projectId !== projectId));
      setActiveFileId(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to delete project.');
    }
  };

  const handleSelectFile = async (node: FileTreeNode) => {
    if (node.is_folder || !activeProject) return;
    const existing = tabs.find((t) => t.fileId === node.id);
    if (existing) {
      setActiveFileId(existing.fileId);
      return;
    }

    try {
      setError(null);
      const file = await api.getFile(activeProject.id, node.id);
      const newTab: EditorTab = {
        fileId: file.id,
        projectId: file.project_id,
        name: file.name,
        path: file.path,
        language: getMonacoLanguage(file.name),
        content: file.content,
        savedContent: file.content,
        version: file.version,
        isDirty: false,
      };
      setTabs((prev) => [...prev, newTab]);
      setActiveFileId(file.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to open file.');
    }
  };

  const handleCreateNode = async (parentId: string | null, isFolder: boolean) => {
    if (!activeProject) return;
    const name = window.prompt(isFolder ? 'New folder name:' : 'New file name (e.g. main.py):');
    if (!name || !name.trim()) return;

    try {
      setError(null);
      const created = await api.createFile(activeProject.id, {
        name: name.trim(),
        parent_id: parentId,
        is_folder: isFolder,
        language: isFolder ? null : getMonacoLanguage(name.trim()),
        content: '',
      });
      await loadTree(activeProject.id);
      if (!created.is_folder) {
        const newTab: EditorTab = {
          fileId: created.id,
          projectId: created.project_id,
          name: created.name,
          path: created.path,
          language: getMonacoLanguage(created.name),
          content: created.content,
          savedContent: created.content,
          version: created.version,
          isDirty: false,
        };
        setTabs((prev) => [...prev, newTab]);
        setActiveFileId(created.id);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create item.');
    }
  };

  const handleUploadFiles = async (fileList: FileList) => {
    if (!activeProject) return;
    try {
      setError(null);
      for (const file of Array.from(fileList)) {
        const content = await file.text();
        await api.createFile(activeProject.id, {
          name: file.name,
          parent_id: null,
          is_folder: false,
          language: getMonacoLanguage(file.name),
          content,
        });
      }
      await loadTree(activeProject.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to upload file(s).');
    }
  };

  const handleUploadFolder = async (fileList: FileList) => {
    if (!activeProject) return;
    try {
      setError(null);
      const folderCache = new Map<string, string>();
      const skip = new Set(['node_modules', '.git', '__pycache__', 'dist', '.venv', 'venv']);

      for (const file of Array.from(fileList)) {
        const relPath = file.webkitRelativePath || file.name;
        const parts = relPath.split('/').filter(Boolean);
        if (parts.some((p) => skip.has(p))) continue;

        let parentId: string | null = null;
        for (let i = 0; i < parts.length - 1; i++) {
          const folderKey = parts.slice(0, i + 1).join('/');
          if (folderCache.has(folderKey)) {
            parentId = folderCache.get(folderKey)!;
          } else {
            const created = await api.createFile(activeProject.id, {
              name: parts[i],
              parent_id: parentId,
              is_folder: true,
            });
            folderCache.set(folderKey, created.id);
            parentId = created.id;
          }
        }

        const fileName = parts[parts.length - 1];
        const content = await file.text();
        await api.createFile(activeProject.id, {
          name: fileName,
          parent_id: parentId,
          is_folder: false,
          language: getMonacoLanguage(fileName),
          content,
        });
      }
      await loadTree(activeProject.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to upload folder.');
    }
  };

  const handleRenameNode = async (node: FileTreeNode) => {
    if (!activeProject) return;
    const nextName = window.prompt('Rename to:', node.name);
    if (!nextName || !nextName.trim() || nextName.trim() === node.name) return;

    try {
      setError(null);
      const updated = await api.renameFile(activeProject.id, node.id, nextName.trim());
      await loadTree(activeProject.id);
      setTabs((prev) =>
        prev.map((t) =>
          t.fileId === updated.id
            ? {
                ...t,
                name: updated.name,
                path: updated.path,
                language: getMonacoLanguage(updated.name),
              }
            : t,
        ),
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to rename item.');
    }
  };

  const handleDeleteNode = async (node: FileTreeNode) => {
    if (!activeProject) return;
    if (!window.confirm(`Delete "${node.name}"?`)) return;

    try {
      setError(null);
      await api.deleteFile(activeProject.id, node.id);
      await loadTree(activeProject.id);
      setTabs((prev) => prev.filter((t) => t.fileId !== node.id));
      if (activeFileId === node.id) {
        setActiveFileId(null);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to delete item.');
    }
  };

  const handleEditorChange = (value: string) => {
    if (!activeFileId) return;
    setTabs((prev) =>
      prev.map((t) =>
        t.fileId === activeFileId
          ? { ...t, content: value, isDirty: value !== t.savedContent }
          : t,
      ),
    );
  };

  const handleSaveActive = useCallback(async () => {
    const activeTab = tabs.find((t) => t.fileId === activeFileId);
    if (!activeTab || !activeTab.isDirty) return;

    try {
      setIsSaving(true);
      setError(null);
      const saved = await api.saveFileContent(
        activeTab.projectId,
        activeTab.fileId,
        activeTab.content,
        activeTab.version,
      );
      setTabs((prev) =>
        prev.map((t) =>
          t.fileId === saved.id
            ? {
                ...t,
                savedContent: saved.content,
                version: saved.version,
                isDirty: t.content !== saved.content,
              }
            : t,
        ),
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to save file.');
    } finally {
      setIsSaving(false);
    }
  }, [activeFileId, tabs]);

  const handleCloseTab = (fileId: string) => {
    const target = tabs.find((t) => t.fileId === fileId);
    if (target?.isDirty && !window.confirm(`Discard unsaved changes in "${target.name}"?`)) {
      return;
    }
    const nextTabs = tabs.filter((t) => t.fileId !== fileId);
    setTabs(nextTabs);
    if (activeFileId === fileId) {
      setActiveFileId(nextTabs[nextTabs.length - 1]?.fileId ?? null);
    }
  };

  const activeTab = tabs.find((t) => t.fileId === activeFileId) ?? null;

  const handleRunActive = async () => {
    if (!activeProject || !activeTab || isRunning) return;
    setBottomOpen(true);

    if (activeTab.language === 'html' || activeTab.language === 'css') {
      setBottomTab('preview');
      return;
    }

    setBottomTab('output');
    setIsRunning(true);
    try {
      const session = await api.startExecution({
        project_id: activeProject.id,
        file_path: activeTab.path,
        language: activeTab.language,
      });
      setActiveSessionId(session.session_id);
      const outputs = await api.getExecutionOutputs(session.session_id);
      setExecOutputs((prev) => [
        ...prev,
        {
          session_id: session.session_id,
          stream_type: 'system',
          content: `Started ${session.runtime} session (${session.status})`,
          timestamp: new Date().toISOString(),
        },
        ...outputs,
      ]);
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Execution failed.';
      setExecOutputs((prev) => [
        ...prev,
        {
          session_id: 'local',
          stream_type: 'stderr',
          content: msg,
          timestamp: new Date().toISOString(),
        },
      ]);
    } finally {
      setIsRunning(false);
    }
  };

  const handleStopActive = async () => {
    if (!activeSessionId) {
      setIsRunning(false);
      return;
    }
    try {
      await api.stopExecution(activeSessionId);
    } finally {
      setIsRunning(false);
    }
  };

  return (
    <div className="flex min-h-0 flex-1">
      {/* Left Sidebar: Projects & Explorer */}
      <aside className="flex w-72 shrink-0 flex-col border-r border-light-border bg-light-surface-sidebar transition-all duration-150 dark:border-dark-border dark:bg-dark-surface-sidebar">
        <ProjectSidebarHeader
          projects={projects}
          activeProject={activeProject}
          search={search}
          onSearchChange={setSearch}
          onSelectProject={(p) => {
            setActiveProject(p);
            setTabs([]);
            setActiveFileId(null);
          }}
          onCreateProject={handleCreateProject}
          onOpenLocalFolder={async (fileList) => {
            const firstRel = fileList[0]?.webkitRelativePath || 'Local Project';
            const rootName = firstRel.split('/')[0] || 'Local Project';
            const created = await api.createProject({ name: rootName, description: 'Opened from PC' });
            setProjects((prev) => [created, ...prev]);
            setActiveProject(created);
            setTabs([]);
            setActiveFileId(null);
            const skip = new Set(['node_modules', '.git', '__pycache__', 'dist', '.venv', 'venv']);
            const folderCache = new Map<string, string>();
            for (const file of Array.from(fileList)) {
              const parts = (file.webkitRelativePath || file.name).split('/').filter(Boolean);
              if (parts.some((p) => skip.has(p))) continue;
              let parentId: string | null = null;
              for (let i = 1; i < parts.length - 1; i++) {
                const key = parts.slice(0, i + 1).join('/');
                if (folderCache.has(key)) {
                  parentId = folderCache.get(key)!;
                } else {
                  const f = await api.createFile(created.id, { name: parts[i], parent_id: parentId, is_folder: true });
                  folderCache.set(key, f.id);
                  parentId = f.id;
                }
              }
              const fileName = parts[parts.length - 1];
              await api.createFile(created.id, {
                name: fileName,
                parent_id: parentId,
                is_folder: false,
                language: getMonacoLanguage(fileName),
                content: await file.text(),
              });
            }
            await loadTree(created.id);
          }}
          onRenameProject={handleRenameProject}
          onDeleteProject={handleDeleteProject}
        />

        {loading ? (
          <div className="flex flex-1 items-center justify-center">
            <Loader2 className="h-4 w-4 animate-spin text-light-muted-text dark:text-dark-muted-text" />
          </div>
        ) : sidebarView === 'search' ? (
          <SearchPanel
            projectId={activeProject?.id ?? null}
            onOpenMatch={async (fileId) => {
              if (!activeProject) return;
              const file = await api.getFile(activeProject.id, fileId);
              setTabs((prev) =>
                prev.some((t) => t.fileId === file.id)
                  ? prev
                  : [
                      ...prev,
                      {
                        fileId: file.id,
                        projectId: file.project_id,
                        name: file.name,
                        path: file.path,
                        language: getMonacoLanguage(file.name),
                        content: file.content,
                        savedContent: file.content,
                        version: file.version,
                        isDirty: false,
                      },
                    ],
              );
              setActiveFileId(file.id);
            }}
          />
        ) : sidebarView === 'git' ? (
          <SourceControlPanel projectId={activeProject?.id ?? null} />
        ) : sidebarView === 'history' ? (
          <ProjectHistoryPanel
            projectId={activeProject?.id ?? null}
            onRestored={() => {
              if (activeProject) void loadTree(activeProject.id);
            }}
          />
        ) : sidebarView === 'score' ? (
          <CodeScoreView
            projectId={activeProject?.id ?? null}
            onFixFinding={async (prompt, filePath) => {
              if (!activeProject) return;
              const patch = await api.generatePatch({
                project_id: activeProject.id,
                prompt,
                active_file_path: filePath,
              });
              setPendingPatch(patch);
            }}
          />
        ) : activeProject ? (
          <FileTree
            nodes={tree}
            activeFileId={activeFileId}
            onSelectFile={handleSelectFile}
            onCreateNode={handleCreateNode}
            onUploadFiles={handleUploadFiles}
            onUploadFolder={handleUploadFolder}
            onRenameNode={handleRenameNode}
            onDeleteNode={handleDeleteNode}
          />
        ) : (
          <div className="p-3 text-xs text-light-muted-text dark:text-dark-muted-text">
            Create a project above to start organizing files.
          </div>
        )}
      </aside>

      {/* Main Editor Area */}
      <section className="flex min-w-0 flex-1 flex-col bg-light-surface-editor dark:bg-dark-surface-editor">
        {error && (
          <div className="flex items-center justify-between border-b border-error/30 bg-error/10 px-3 py-1.5 text-xs text-error">
            <span className="inline-flex items-center gap-1.5">
              <AlertCircle className="h-3.5 w-3.5 shrink-0" />
              {error}
            </span>
            <button
              type="button"
              onClick={() => setError(null)}
              className="text-[11px] underline"
            >
              Dismiss
            </button>
          </div>
        )}

        <EditorTabs
          tabs={tabs}
          activeFileId={activeFileId}
          onSelectTab={setActiveFileId}
          onCloseTab={handleCloseTab}
          onSaveActive={handleSaveActive}
          isSaving={isSaving}
          isRunning={isRunning}
          onRunActive={handleRunActive}
          onStopActive={handleStopActive}
          onStaticReview={async () => {
            if (!activeTab) return;
            setBottomOpen(true);
            setBottomTab('problems');
            try {
              const res = await api.staticReview({
                file_path: activeTab.path,
                content: activeTab.content,
                language: activeTab.language,
              });
              setExecErrors(
                res.issues.map((iss) => ({
                  session_id: 'static-review',
                  runtime: res.language,
                  error_type: iss.severity,
                  message: iss.message,
                  file_path: res.file_path,
                  line: iss.line,
                  column: 1,
                  stack_trace: null,
                  timestamp: new Date().toISOString(),
                })),
              );
              setExecOutputs((prev) => [
                ...prev,
                {
                  session_id: 'static-review',
                  stream_type: 'system',
                  content: `Static Review (${res.file_path}): ${res.symbols_count} symbols, ${res.imports_count} imports, ${res.issues.length} issue(s).`,
                  timestamp: new Date().toISOString(),
                },
              ]);
            } catch (err) {
              setError(err instanceof Error ? err.message : 'Static review failed.');
            }
          }}
        />

        {activeTab ? (
          <CodeEditor
            tab={activeTab}
            onChange={handleEditorChange}
            onSave={handleSaveActive}
          />
        ) : (
          <div className="flex flex-1 flex-col items-center justify-center px-6 text-center">
            <div className="flex h-10 w-10 items-center justify-center rounded-md border border-light-border bg-light-surface-panel dark:border-dark-border dark:bg-dark-surface-panel">
              <Code2 className="h-5 w-5 text-light-primary dark:text-dark-primary" />
            </div>
            <h1 className="mt-4 text-sm font-semibold text-light-on-surface dark:text-dark-on-surface">
              DevPilot AI Workspace
            </h1>
            <p className="mt-1 max-w-sm text-xs text-light-secondary-text dark:text-dark-secondary-text">
              Select or create a file in the Explorer to open it in Monaco Editor.
            </p>
          </div>
        )}

        <BottomPanel
          isOpen={bottomOpen}
          onToggle={() => setBottomOpen((o) => !o)}
          activeTab={bottomTab}
          onSelectTab={setBottomTab}
          outputs={execOutputs}
          errors={execErrors}
          onClearOutputs={() => {
            setExecOutputs([]);
            setExecErrors([]);
          }}
          onNavigateError={(filePath) => {
            const match = tabs.find((t) => t.path === filePath);
            if (match) setActiveFileId(match.fileId);
          }}
          previewHtml={activeTab?.language === 'html' ? activeTab.content : null}
          onPreviewError={(msg) =>
            setExecErrors((prev) => [
              ...prev,
              {
                session_id: 'preview',
                runtime: 'html',
                error_type: 'PreviewError',
                message: msg,
                file_path: activeTab?.path ?? 'index.html',
                line: null,
                column: null,
                stack_trace: null,
                timestamp: new Date().toISOString(),
              },
            ])
          }
        />
      </section>

      <AiAssistantPanel
        projectId={activeProject?.id ?? null}
        activeFileId={activeTab?.fileId ?? null}
        activeFileName={activeTab?.name ?? null}
        onPatchGenerated={setPendingPatch}
        onRollbackApplied={() => {
          if (activeProject) void loadTree(activeProject.id);
        }}
        onRunSuggestedCommand={() => {
          void handleRunActive();
        }}
      />

      {pendingPatch && (
        <PatchDiffModal
          patch={pendingPatch}
          onApprove={async (approvedFiles) => {
            const record = await api.applyPatch({
              patch: pendingPatch,
              approved_files: approvedFiles,
              explicit_approval: true,
            });
            setTabs((prev) =>
              prev.map((t) => {
                const snap = record.file_changes.find((fc) => fc.file_id === t.fileId);
                return snap
                  ? {
                      ...t,
                      content: snap.new_content,
                      savedContent: snap.new_content,
                      version: snap.new_version,
                      isDirty: false,
                    }
                  : t;
              }),
            );
            setPendingPatch(null);
          }}
          onReject={async () => {
            await api.rejectPatch(pendingPatch.patch_id);
            setPendingPatch(null);
          }}
          onCancel={() => setPendingPatch(null)}
        />
      )}
    </div>
  );
}
