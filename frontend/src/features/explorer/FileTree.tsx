import {
  ChevronDown,
  ChevronRight,
  FileCode2,
  FilePlus,
  Folder,
  FolderOpen,
  FolderPlus,
  Pencil,
  Trash2,
  Upload,
} from 'lucide-react';
import { useRef, useState } from 'react';
import { IconButton } from '@components/IconButton';
import type { FileTreeNode } from '@/types/workspace';
import { detectLanguageByFilename } from '@utils/languageRegistry';

interface FileTreeProps {
  nodes: FileTreeNode[];
  activeFileId: string | null;
  onSelectFile: (node: FileTreeNode) => void;
  onCreateNode: (parentId: string | null, isFolder: boolean) => void;
  onUploadFiles?: (files: FileList) => void;
  onUploadFolder?: (files: FileList) => void;
  onRenameNode: (node: FileTreeNode) => void;
  onDeleteNode: (node: FileTreeNode) => void;
}

export function FileTree({
  nodes,
  activeFileId,
  onSelectFile,
  onCreateNode,
  onUploadFiles,
  onUploadFolder,
  onRenameNode,
  onDeleteNode,
}: FileTreeProps) {
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const folderInputRef = useRef<HTMLInputElement | null>(null);

  return (
    <div className="flex flex-1 flex-col overflow-y-auto py-1">
      <div className="flex items-center justify-between px-2.5 py-1">
        <span className="text-[11px] font-semibold uppercase tracking-wider text-light-secondary-text dark:text-dark-secondary-text">
          Explorer
        </span>
        <div className="flex items-center gap-0.5">
          <input
            ref={fileInputRef}
            type="file"
            multiple
            className="hidden"
            onChange={(e) => {
              if (e.target.files && e.target.files.length > 0) {
                onUploadFiles?.(e.target.files);
                e.target.value = '';
              }
            }}
          />
          <input
            ref={folderInputRef}
            type="file"
            multiple
            webkitdirectory=""
            className="hidden"
            onChange={(e) => {
              if (e.target.files && e.target.files.length > 0) {
                onUploadFolder?.(e.target.files);
                e.target.value = '';
              }
            }}
          />
          <IconButton
            label="Upload Files from PC"
            onClick={() => fileInputRef.current?.click()}
          >
            <Upload className="h-3.5 w-3.5" />
          </IconButton>
          <IconButton
            label="Upload Project Folder from PC"
            onClick={() => folderInputRef.current?.click()}
          >
            <FolderOpen className="h-3.5 w-3.5" />
          </IconButton>
          <IconButton label="New File" onClick={() => onCreateNode(null, false)}>
            <FilePlus className="h-3.5 w-3.5" />
          </IconButton>
          <IconButton label="New Folder" onClick={() => onCreateNode(null, true)}>
            <FolderPlus className="h-3.5 w-3.5" />
          </IconButton>
        </div>
      </div>

      {nodes.length === 0 ? (
        <p className="px-3 py-4 text-xs text-light-muted-text dark:text-dark-muted-text">
          No files yet. Create a file or folder to begin.
        </p>
      ) : (
        <div className="space-y-0.5 px-1">
          {nodes.map((node) => (
            <TreeItem
              key={node.id}
              node={node}
              depth={0}
              activeFileId={activeFileId}
              onSelectFile={onSelectFile}
              onCreateNode={onCreateNode}
              onRenameNode={onRenameNode}
              onDeleteNode={onDeleteNode}
            />
          ))}
        </div>
      )}
    </div>
  );
}

function TreeItem({
  node,
  depth,
  activeFileId,
  onSelectFile,
  onCreateNode,
  onRenameNode,
  onDeleteNode,
}: {
  node: FileTreeNode;
  depth: number;
  activeFileId: string | null;
  onSelectFile: (node: FileTreeNode) => void;
  onCreateNode: (parentId: string | null, isFolder: boolean) => void;
  onRenameNode: (node: FileTreeNode) => void;
  onDeleteNode: (node: FileTreeNode) => void;
}) {
  const [expanded, setExpanded] = useState(true);
  const isActive = node.id === activeFileId;
  const lang = node.is_folder ? null : detectLanguageByFilename(node.name);

  return (
    <div>
      <div
        style={{ paddingLeft: `${depth * 12 + 6}px` }}
        onClick={() => {
          if (node.is_folder) {
            setExpanded((e) => !e);
          } else {
            onSelectFile(node);
          }
        }}
        className={[
          'group flex cursor-pointer items-center justify-between rounded-sm py-1 pr-1 text-xs transition-colors',
          isActive
            ? 'bg-light-primary/15 text-light-primary dark:bg-dark-primary/15 dark:text-dark-primary'
            : 'text-light-on-surface hover:bg-light-surface-panel dark:text-dark-on-surface dark:hover:bg-dark-surface-elevated',
        ].join(' ')}
      >
        <div className="flex min-w-0 items-center gap-1.5">
          {node.is_folder ? (
            <>
              {expanded ? (
                <ChevronDown className="h-3.5 w-3.5 shrink-0 text-light-muted-text dark:text-dark-muted-text" />
              ) : (
                <ChevronRight className="h-3.5 w-3.5 shrink-0 text-light-muted-text dark:text-dark-muted-text" />
              )}
              {expanded ? (
                <FolderOpen className="h-3.5 w-3.5 shrink-0 text-light-primary dark:text-dark-primary" />
              ) : (
                <Folder className="h-3.5 w-3.5 shrink-0 text-light-primary dark:text-dark-primary" />
              )}
            </>
          ) : (
            <>
              <span className="w-3.5 shrink-0" />
              <FileCode2
                className={[
                  'h-3.5 w-3.5 shrink-0',
                  lang?.iconColorClass ?? 'text-light-secondary-text dark:text-dark-secondary-text',
                ].join(' ')}
              />
            </>
          )}
          <span className="truncate">{node.name}</span>
          {!node.is_folder && !lang?.enabled && (
            <span
              title="This file type is an upcoming service"
              className="ml-1 shrink-0 rounded-xs bg-light-surface-panel px-1 py-0.5 text-[9px] font-medium text-light-muted-text dark:bg-dark-surface-elevated dark:text-dark-muted-text"
            >
              Upcoming
            </span>
          )}
        </div>

        <div
          className="hidden items-center gap-0.5 group-hover:flex"
          onClick={(e) => e.stopPropagation()}
        >
          {node.is_folder && (
            <>
              <IconButton label="New File Inside" onClick={() => onCreateNode(node.id, false)}>
                <FilePlus className="h-3 w-3" />
              </IconButton>
              <IconButton label="New Folder Inside" onClick={() => onCreateNode(node.id, true)}>
                <FolderPlus className="h-3 w-3" />
              </IconButton>
            </>
          )}
          <IconButton label="Rename" onClick={() => onRenameNode(node)}>
            <Pencil className="h-3 w-3" />
          </IconButton>
          <IconButton label="Delete" onClick={() => onDeleteNode(node)}>
            <Trash2 className="h-3 w-3" />
          </IconButton>
        </div>
      </div>

      {node.is_folder && expanded && node.children.length > 0 && (
        <div className="space-y-0.5">
          {node.children.map((child) => (
            <TreeItem
              key={child.id}
              node={child}
              depth={depth + 1}
              activeFileId={activeFileId}
              onSelectFile={onSelectFile}
              onCreateNode={onCreateNode}
              onRenameNode={onRenameNode}
              onDeleteNode={onDeleteNode}
            />
          ))}
        </div>
      )}
    </div>
  );
}
