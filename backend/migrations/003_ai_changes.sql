-- =============================================================================
-- DevPilot AI — AI Change History & Rollback Schema (A5)
-- Target: Supabase PostgreSQL (extends 001_initial_schema.sql & 002_ai_conversations.sql)
-- =============================================================================

CREATE TABLE IF NOT EXISTS public.ai_change_history (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
    owner_id UUID NOT NULL,
    conversation_id UUID NULL REFERENCES public.ai_conversations(id) ON DELETE SET NULL,
    patch_id VARCHAR(120) NOT NULL,
    explanation TEXT NOT NULL,
    risk_level VARCHAR(20) NOT NULL DEFAULT 'medium' CHECK (risk_level IN ('low', 'medium', 'high')),
    status VARCHAR(20) NOT NULL DEFAULT 'applied' CHECK (status IN ('pending', 'applied', 'rejected', 'rolled_back')),
    file_changes JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_ai_change_history_project_id ON public.ai_change_history(project_id);
CREATE INDEX IF NOT EXISTS idx_ai_change_history_owner_id ON public.ai_change_history(owner_id);

ALTER TABLE public.ai_change_history ENABLE ROW LEVEL SECURITY;

CREATE POLICY "ai_change_history_select_own"
    ON public.ai_change_history FOR SELECT
    USING (auth.uid() = owner_id);

CREATE POLICY "ai_change_history_insert_own"
    ON public.ai_change_history FOR INSERT
    WITH CHECK (auth.uid() = owner_id);

CREATE POLICY "ai_change_history_update_own"
    ON public.ai_change_history FOR UPDATE
    USING (auth.uid() = owner_id)
    WITH CHECK (auth.uid() = owner_id);
