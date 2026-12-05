import { Award, Cpu, Loader2, ShieldCheck, Wrench } from 'lucide-react';
import { useState } from 'react';
import { api } from '@services/api';

interface CodeScoreViewProps {
  projectId: string | null;
  onFixFinding?: (prompt: string, filePath: string) => void;
}

export function CodeScoreView({ projectId, onFixFinding }: CodeScoreViewProps) {
  const [mode, setMode] = useState<'static' | 'ai_assisted'>('static');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [report, setReport] = useState<Awaited<ReturnType<typeof api.evaluateCodeScore>> | null>(null);
  const [history, setHistory] = useState<Awaited<ReturnType<typeof api.getCodeScoreHistory>>>([]);

  const runEvaluation = async () => {
    if (!projectId) return;
    setLoading(true);
    setError(null);
    try {
      const res = await api.evaluateCodeScore({ project_id: projectId, mode });
      setReport(res);
      setHistory(await api.getCodeScoreHistory(projectId));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Evaluation failed.');
    } finally {
      setLoading(false);
    }
  };

  if (!projectId) {
    return <div className="p-3 text-xs text-light-muted-text">Select a project to evaluate.</div>;
  }

  return (
    <div className="flex flex-1 flex-col overflow-y-auto p-2.5 text-xs">
      <div className="flex items-center justify-between">
        <span className="inline-flex items-center gap-1 text-[11px] font-semibold uppercase tracking-wider text-light-secondary-text dark:text-dark-secondary-text">
          <Award className="h-3.5 w-3.5 text-light-primary dark:text-dark-primary" />
          Code Score
        </span>
      </div>

      {/* Mode Selector */}
      <div className="mt-2 grid grid-cols-2 gap-1">
        <button
          type="button"
          onClick={() => setMode('static')}
          className={`inline-flex items-center justify-center gap-1 rounded-sm border px-2 py-1 text-[11px] ${mode === 'static' ? 'border-light-primary bg-light-primary/10 text-light-primary dark:border-dark-primary dark:text-dark-primary' : 'border-light-border dark:border-dark-border'}`}
        >
          <ShieldCheck className="h-3 w-3" />
          Static (No AI)
        </button>
        <button
          type="button"
          onClick={() => setMode('ai_assisted')}
          className={`inline-flex items-center justify-center gap-1 rounded-sm border px-2 py-1 text-[11px] ${mode === 'ai_assisted' ? 'border-light-primary bg-light-primary/10 text-light-primary dark:border-dark-primary dark:text-dark-primary' : 'border-light-border dark:border-dark-border'}`}
        >
          <Cpu className="h-3 w-3" />
          AI-Assisted
        </button>
      </div>

      <button
        type="button"
        disabled={loading}
        onClick={() => void runEvaluation()}
        className="mt-2 inline-flex w-full items-center justify-center gap-1 rounded-sm bg-light-primary py-1.5 text-xs font-medium text-light-on-primary disabled:opacity-50 dark:bg-dark-primary dark:text-dark-on-primary"
      >
        {loading && <Loader2 className="h-3 w-3 animate-spin" />}
        {loading ? 'Evaluating...' : 'Calculate Code Score'}
      </button>

      {error && <p className="mt-2 text-[11px] text-error">{error}</p>}

      {report && (
        <div className="mt-3 space-y-3">
          {/* Overall Score */}
          <div className="rounded-sm border border-light-border bg-light-surface p-2.5 text-center dark:border-dark-border dark:bg-dark-surface">
            <div className="text-2xl font-bold text-light-primary dark:text-dark-primary">
              {report.overall_score}
              <span className="text-xs font-normal text-light-muted-text"> / 100</span>
            </div>
            <div className="text-[10px] uppercase text-light-muted-text">
              {report.mode === 'static' ? 'Static Analysis (No AI)' : `AI (${report.model_name})`} · v{report.ruleset_version}
            </div>
          </div>

          {/* 7 Dimensions */}
          <div className="space-y-1">
            {report.dimensions.map((d) => (
              <div key={d.id} className="flex items-center justify-between rounded-xs border border-light-border px-2 py-1 dark:border-dark-border">
                <span className="truncate">{d.name}</span>
                <span className="font-code text-[11px]">
                  {d.status === 'evaluated' ? `${d.score}/${d.max_score}` : d.status.replace('_', ' ')}
                </span>
              </div>
            ))}
          </div>

          {/* Findings */}
          <div className="space-y-1.5">
            <div className="text-[10px] font-semibold uppercase text-light-muted-text">
              Findings ({report.findings.length})
            </div>
            {report.findings.map((f, idx) => (
              <div key={idx} className="rounded-xs border border-light-border p-1.5 dark:border-dark-border">
                <div className="flex items-center justify-between">
                  <span className="text-[10px] font-semibold uppercase text-error">{f.severity}</span>
                  <span className="font-code text-[10px] text-light-muted-text">
                    {f.file_path}{f.line ? `:${f.line}` : ''}
                  </span>
                </div>
                <p className="mt-0.5 text-[11px]">{f.message}</p>
                {onFixFinding && (
                  <button
                    type="button"
                    onClick={() => onFixFinding(`Fix ${f.rule_id}: ${f.message}`, f.file_path)}
                    className="mt-1 inline-flex items-center gap-1 text-[10px] text-light-primary hover:underline dark:text-dark-primary"
                  >
                    <Wrench className="h-2.5 w-2.5" />
                    Propose Fix
                  </button>
                )}
              </div>
            ))}
          </div>

          {/* History */}
          {history.length > 0 && (
            <div className="space-y-1 border-t border-light-border pt-2 dark:border-dark-border">
              <div className="text-[10px] font-semibold uppercase text-light-muted-text">
                History ({history.length})
              </div>
              {history.slice(0, 5).map((h) => (
                <div key={h.evaluation_id} className="flex justify-between text-[11px]">
                  <span>{h.mode}</span>
                  <span className="font-code">{h.overall_score}/100</span>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
