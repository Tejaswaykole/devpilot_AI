import Editor from '@monaco-editor/react';
import { useEffect } from 'react';
import { useTheme } from '@hooks/useTheme';
import type { EditorTab } from '@/types/workspace';

interface CodeEditorProps {
  tab: EditorTab;
  onChange: (value: string) => void;
  onSave: () => void;
}

export function CodeEditor({ tab, onChange, onSave }: CodeEditorProps) {
  const { theme } = useTheme();

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 's') {
        e.preventDefault();
        onSave();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [onSave]);

  return (
    <div className="min-h-0 flex-1">
      <Editor
        height="100%"
        path={tab.path}
        language={tab.language}
        value={tab.content}
        theme={theme === 'dark' ? 'vs-dark' : 'light'}
        onChange={(value) => onChange(value ?? '')}
        options={{
          fontFamily: '"JetBrains Mono", monospace',
          fontSize: 13,
          lineHeight: 20,
          minimap: { enabled: false },
          scrollBeyondLastLine: false,
          automaticLayout: true,
          tabSize: 2,
          wordWrap: 'on',
        }}
      />
    </div>
  );
}
