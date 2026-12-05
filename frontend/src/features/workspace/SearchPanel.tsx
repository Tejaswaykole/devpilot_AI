import { Search, X } from 'lucide-react';
import { useState } from 'react';
import { api } from '@services/api';

interface SearchPanelProps {
  projectId: string | null;
  onOpenMatch: (fileId: string, line: number) => void;
}

export function SearchPanel({ projectId, onOpenMatch }: SearchPanelProps) {
  const [query, setQuery] = useState('');
  const [caseSensitive, setCaseSensitive] = useState(false);
  const [wholeWord, setWholeWord] = useState(false);
  const [useRegex, setUseRegex] = useState(false);
  const [results, setResults] = useState<
    Array<{
      file_id: string;
      file_path: string;
      matches: Array<{ line: number; column: number; preview: string; match: string }>;
    }>
  >([]);
  const [totalMatches, setTotalMatches] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const runSearch = async (e?: React.FormEvent) => {
    e?.preventDefault();
    if (!projectId || !query.trim()) return;
    setLoading(true);
    setError(null);
    try {
      const res = await api.searchProject({
        project_id: projectId,
        query: query.trim(),
        case_sensitive: caseSensitive,
        whole_word: wholeWord,
        use_regex: useRegex,
      });
      setResults(res.files);
      setTotalMatches(res.total_matches);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Search failed.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex flex-1 flex-col overflow-hidden p-2.5 text-xs">
      <div className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-light-secondary-text dark:text-dark-secondary-text">
        Search
      </div>
      <form onSubmit={runSearch} className="space-y-1.5">
        <div className="relative">
          <Search className="pointer-events-none absolute left-2 top-1/2 h-3 w-3 -translate-y-1/2 text-light-muted-text" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search in project..."
            className="w-full rounded-sm border border-light-border bg-light-surface py-1 pl-6 pr-6 text-xs focus:border-light-primary focus:outline-none dark:border-dark-border dark:bg-dark-surface dark:focus:border-dark-primary"
          />
          {query && (
            <button
              type="button"
              onClick={() => {
                setQuery('');
                setResults([]);
                setTotalMatches(0);
              }}
              className="absolute right-1.5 top-1/2 -translate-y-1/2 text-light-muted-text"
            >
              <X className="h-3 w-3" />
            </button>
          )}
        </div>
        <div className="flex gap-1">
          <button
            type="button"
            onClick={() => setCaseSensitive((v) => !v)}
            className={`rounded-xs border px-1.5 py-0.5 text-[10px] ${caseSensitive ? 'border-light-primary text-light-primary dark:border-dark-primary dark:text-dark-primary' : 'border-light-border dark:border-dark-border'}`}
          >
            Aa
          </button>
          <button
            type="button"
            onClick={() => setWholeWord((v) => !v)}
            className={`rounded-xs border px-1.5 py-0.5 text-[10px] ${wholeWord ? 'border-light-primary text-light-primary dark:border-dark-primary dark:text-dark-primary' : 'border-light-border dark:border-dark-border'}`}
          >
            W
          </button>
          <button
            type="button"
            onClick={() => setUseRegex((v) => !v)}
            className={`rounded-xs border px-1.5 py-0.5 text-[10px] ${useRegex ? 'border-light-primary text-light-primary dark:border-dark-primary dark:text-dark-primary' : 'border-light-border dark:border-dark-border'}`}
          >
            .*
          </button>
          <button
            type="submit"
            disabled={!projectId || loading}
            className="ml-auto rounded-xs bg-light-primary px-2 py-0.5 text-[10px] font-medium text-light-on-primary dark:bg-dark-primary dark:text-dark-on-primary"
          >
            {loading ? '...' : 'Find'}
          </button>
        </div>
      </form>

      {error && <p className="mt-2 text-[11px] text-error">{error}</p>}

      <div className="mt-2 flex-1 overflow-y-auto space-y-2">
        {totalMatches > 0 && (
          <div className="text-[11px] text-light-muted-text dark:text-dark-muted-text">
            {totalMatches} match(es) in {results.length} file(s)
          </div>
        )}
        {results.map((file) => (
          <div key={file.file_id} className="space-y-0.5">
            <div className="truncate font-medium">{file.file_path}</div>
            {file.matches.map((m, idx) => (
              <button
                key={idx}
                type="button"
                onClick={() => onOpenMatch(file.file_id, m.line)}
                className="block w-full truncate rounded-xs px-1.5 py-0.5 text-left font-code text-[11px] text-light-secondary-text hover:bg-light-surface-panel dark:text-dark-secondary-text dark:hover:bg-dark-surface-elevated"
              >
                <span className="text-light-primary dark:text-dark-primary">{m.line}:</span> {m.preview}
              </button>
            ))}
          </div>
        ))}
      </div>
    </div>
  );
}
