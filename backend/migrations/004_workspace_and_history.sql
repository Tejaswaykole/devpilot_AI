-- =============================================================================
-- DevPilot AI — Project File History & Workspace State Schema (A14.1)
-- =============================================================================

CREATE TABLE IF NOT EXISTS public.project_file_history (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
    owner_id UUID NOT NULL,
    file_id UUID NULL,
    file_path TEXT NOT NULL,
    version INTEGER NOT NULL DEFAULT 1,
    change_type VARCHAR(32) NOT NULL CHECK (change_type IN ('create', 'modify', 'delete', 'rename', 'restore')),
    change_source VARCHAR(32) NOT NULL CHECK (change_source IN ('manual', 'ai', 'restore')),
    previous_content TEXT NOT NULL DEFAULT '',
    new_content TEXT NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_project_file_history_project ON public.project_file_history(project_id, created_at DESC);

ALTER TABLE public.project_file_history ENABLE ROW LEVEL SECURITY;

CREATE POLICY "project_file_history_select_own"
    ON public.project_file_history FOR SELECT
    USING (auth.uid() = owner_id);

CREATE POLICY "project_file_history_insert_own"
    ON public.project_file_history FOR INSERT
    WITH CHECK (auth.uid() = owner_id);

CREATE TABLE IF NOT EXISTS public.workspace_states (
    owner_id UUID PRIMARY KEY,
    last_project_id UUID NULL REFERENCES public.projects(id) ON DELETE SET NULL,
    state JSONB NOT NULL DEFAULT '{}'::jsonb,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

ALTER TABLE public.workspace_states ENABLE ROW LEVEL SECURITY;

CREATE POLICY "workspace_states_all_own"
    ON public.workspace_states FOR ALL
    USING (auth.uid() = owner_id)
    WITH CHECK (auth.uid() = owner_id);
