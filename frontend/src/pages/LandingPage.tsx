import {
  ArrowRight,
  Award,
  Bot,
  Code2,
  GitBranch,
  History,
  Play,
  Search,
  ShieldCheck,
  Sparkles,
  Terminal,
} from 'lucide-react';
import { Link } from 'react-router-dom';

const FEATURES = [
  {
    icon: Bot,
    color: 'text-dark-primary',
    title: 'Project-Aware Groq AI',
    desc: 'Python AST symbol indexing, token-aware context retrieval, and Beginner / Professional debugging modes.',
  },
  {
    icon: ShieldCheck,
    color: 'text-success',
    title: 'Safe Diff Approval & Rollback',
    desc: 'Every AI-proposed change opens in Monaco DiffEditor for explicit per-file approval with versioned rollback.',
  },
  {
    icon: Award,
    color: 'text-warning',
    title: '7-Dimension Code Score',
    desc: 'Deterministic Static Code Score (no AI) and AI-Assisted evaluation across quality, security, efficiency, and testing.',
  },
  {
    icon: Play,
    color: 'text-dark-primary',
    title: 'Isolated Docker & Web Preview',
    desc: 'Run Python and Node.js in network-disabled Docker containers, or preview HTML/CSS/JS in a sandboxed iframe.',
  },
  {
    icon: GitBranch,
    color: 'text-success',
    title: 'Search, Git & Version History',
    desc: 'Regex workspace search, per-project Git staging & commits, and manual/AI file version restoration.',
  },
  {
    icon: History,
    color: 'text-warning',
    title: 'Per-Account Workspace Restore',
    desc: 'Automatically restores your last opened project, editor tabs, and panel layout across refreshes and logins.',
  },
];

const WORKFLOW = [
  { step: '01', title: 'Investigate', desc: 'Submit a traceback or ask AI about any file or symbol.' },
  { step: '02', title: 'Propose', desc: 'Generate a structured multi-file patch with risk level.' },
  { step: '03', title: 'Review Diff', desc: 'Inspect side-by-side changes in Monaco DiffEditor.' },
  { step: '04', title: 'Apply & Rollback', desc: 'Approve explicitly, auto-save, and roll back anytime.' },
];

export function LandingPage() {
  return (
    <div className="relative min-h-screen overflow-x-hidden bg-dark-surface text-dark-on-surface">
      {/* Subtle Ambient Background */}
      <div className="pointer-events-none fixed inset-0 bg-[radial-gradient(ellipse_at_top,_rgba(0,122,204,0.14),_transparent_55%)]" />

      {/* Navbar */}
      <header className="sticky top-0 z-30 flex h-14 items-center justify-between border-b border-dark-border/80 bg-dark-surface/80 px-6 backdrop-blur-md">
        <div className="flex items-center gap-2 text-sm font-semibold tracking-tight">
          <Terminal className="h-4 w-4 text-dark-primary" />
          <span>DevPilot AI</span>
        </div>
        <nav className="hidden items-center gap-6 text-xs text-dark-secondary-text sm:flex">
          <a href="#features" className="transition-colors hover:text-dark-on-surface">
            Features
          </a>
          <a href="#workflow" className="transition-colors hover:text-dark-on-surface">
            Safe Workflow
          </a>
        </nav>
        <div className="flex items-center gap-2">
          <Link
            to="/login"
            className="rounded-sm border border-dark-border px-3 py-1.5 text-xs font-medium transition-colors hover:bg-dark-hover"
          >
            Sign In
          </Link>
          <Link
            to="/ide"
            className="inline-flex items-center gap-1 rounded-sm bg-dark-primary px-3 py-1.5 text-xs font-medium text-dark-on-primary transition-all hover:opacity-90 active:scale-95"
          >
            Open IDE
            <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>
      </header>

      {/* Hero */}
      <main className="relative mx-auto max-w-5xl px-6 pb-20 pt-16">
        <div className="dp-fade-in text-center">
          <span className="inline-flex items-center gap-1.5 rounded-full border border-dark-border bg-dark-surface-elevated px-3 py-1 text-[11px] text-dark-secondary-text">
            <Sparkles className="h-3 w-3 text-dark-primary" />
            VS Code-Inspired AI Developer Workspace
          </span>
          <h1 className="mx-auto mt-5 max-w-3xl text-4xl font-bold tracking-tight sm:text-5xl">
            Code, Debug, and Ship Safely with{' '}
            <span className="text-dark-primary">Project-Aware AI</span>
          </h1>
          <p className="mx-auto mt-4 max-w-2xl text-sm leading-relaxed text-dark-secondary-text">
            DevPilot AI unifies a Monaco multi-file editor, isolated Docker execution,
            7-dimension Code Score, and explicit diff-approval patching with one-click rollback.
          </p>

          <div className="mt-7 flex flex-wrap items-center justify-center gap-3">
            <Link
              to="/ide"
              className="inline-flex items-center gap-1.5 rounded-sm bg-dark-primary px-5 py-2.5 text-xs font-semibold text-dark-on-primary shadow-lg transition-all hover:opacity-90 active:scale-95"
            >
              Launch IDE Workspace
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
            <Link
              to="/login"
              className="inline-flex items-center gap-1.5 rounded-sm border border-dark-border bg-dark-surface-elevated px-5 py-2.5 text-xs font-semibold transition-colors hover:bg-dark-hover"
            >
              Sign In / Demo Mode
            </Link>
          </div>
        </div>

        {/* Interactive IDE Preview Card */}
        <div className="dp-scale-in mt-12 overflow-hidden rounded-md border border-dark-border bg-dark-surface-editor shadow-2xl">
          <div className="flex h-8 items-center justify-between border-b border-dark-border bg-dark-surface px-3 text-[11px] text-dark-secondary-text">
            <div className="flex items-center gap-1.5">
              <span className="h-2.5 w-2.5 rounded-full bg-error/80" />
              <span className="h-2.5 w-2.5 rounded-full bg-warning/80" />
              <span className="h-2.5 w-2.5 rounded-full bg-success/80" />
              <span className="ml-2 font-code">taskflow_demo / main.py</span>
            </div>
            <span className="rounded-xs bg-dark-primary/20 px-1.5 py-0.5 text-[10px] text-dark-primary">
              Docker Sandbox Ready
            </span>
          </div>
          <div className="grid divide-y divide-dark-border sm:grid-cols-3 sm:divide-x sm:divide-y-0">
            <div className="p-4 font-code text-xs text-dark-secondary-text">
              <div className="mb-2 flex items-center gap-1.5 font-sans text-[11px] font-semibold uppercase text-dark-muted-text">
                <Search className="h-3 w-3" /> Explorer &amp; Search
              </div>
              <div>📁 taskflow_demo</div>
              <div className="pl-3 text-dark-on-surface">📄 main.py</div>
              <div className="pl-3">📄 task_manager.py</div>
              <div className="pl-3">📄 models.py</div>
            </div>
            <div className="p-4 font-code text-xs">
              <div className="mb-2 font-sans text-[11px] font-semibold uppercase text-dark-muted-text">
                Monaco Editor
              </div>
              <div className="text-dark-secondary-text">
                <span className="text-dark-primary">def</span> run_demo():
              </div>
              <div className="pl-3 text-success">manager.complete_task(t1.id)</div>
              <div className="pl-3 text-dark-secondary-text">print(&quot;Completed&quot;)</div>
            </div>
            <div className="p-4 text-xs">
              <div className="mb-2 flex items-center gap-1.5 text-[11px] font-semibold uppercase text-dark-muted-text">
                <Bot className="h-3 w-3 text-dark-primary" /> DevPilot AI
              </div>
              <p className="text-dark-secondary-text">
                Root cause identified. Patch ready for explicit review in Monaco DiffEditor.
              </p>
            </div>
          </div>
        </div>

        {/* Features Grid */}
        <section id="features" className="mt-20">
          <h2 className="text-center text-xl font-semibold tracking-tight">
            Built for Real Engineering Workflows
          </h2>
          <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {FEATURES.map((f) => {
              const Icon = f.icon;
              return (
                <div
                  key={f.title}
                  className="rounded-sm border border-dark-border bg-dark-surface-elevated p-5 transition-all duration-200 hover:-translate-y-0.5 hover:border-dark-primary/60"
                >
                  <Icon className={`h-5 w-5 ${f.color}`} />
                  <h3 className="mt-3 text-sm font-semibold">{f.title}</h3>
                  <p className="mt-1.5 text-xs leading-relaxed text-dark-secondary-text">
                    {f.desc}
                  </p>
                </div>
              );
            })}
          </div>
        </section>

        {/* Safe Workflow */}
        <section id="workflow" className="mt-20">
          <h2 className="text-center text-xl font-semibold tracking-tight">
            Human-in-the-Loop Safe AI Workflow
          </h2>
          <div className="mt-8 grid gap-3 sm:grid-cols-4">
            {WORKFLOW.map((w) => (
              <div
                key={w.step}
                className="rounded-sm border border-dark-border bg-dark-surface-elevated p-4"
              >
                <span className="font-code text-xs font-bold text-dark-primary">{w.step}</span>
                <h3 className="mt-1 text-sm font-semibold">{w.title}</h3>
                <p className="mt-1 text-xs text-dark-secondary-text">{w.desc}</p>
              </div>
            ))}
          </div>
        </section>
      </main>

      <footer className="flex h-12 items-center justify-between border-t border-dark-border px-6 text-xs text-dark-muted-text">
        <span className="inline-flex items-center gap-1.5">
          <Code2 className="h-3.5 w-3.5 text-dark-primary" /> DevPilot AI
        </span>
        <span>React 19 · FastAPI · Supabase · Groq · Docker</span>
      </footer>
    </div>
  );
}
