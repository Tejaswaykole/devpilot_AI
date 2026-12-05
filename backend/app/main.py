from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.ai import router as ai_router
from app.api.auth import router as auth_router
from app.api.code_score import router as code_score_router
from app.api.debugging import router as debugging_router
from app.api.execution import router as execution_router
from app.api.files import router as files_router
from app.api.projects import router as projects_router
from app.api.workspace import router as workspace_router
from app.core.config import settings

app = FastAPI(
    title="DevPilot AI Backend",
    version="0.2.0",
    description="Project Management & Multi-Language Workspace API",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url, "http://localhost:5173", "http://localhost:5174"],
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(projects_router)
app.include_router(files_router)
app.include_router(ai_router)
app.include_router(execution_router)
app.include_router(debugging_router)
app.include_router(workspace_router)
app.include_router(code_score_router)


@app.get("/health")
def health_check() -> dict[str, object]:
    return {
        "status": "ok",
        "version": "0.6.0",
        "execution_enabled": settings.execution_enabled,
    }
