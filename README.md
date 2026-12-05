# DevPilot AI

**DevPilot AI** is an AI-powered developer workspace inspired by VS Code, featuring project/file management, Monaco Editor, Groq-powered project intelligence & debugging, safe multi-file diff review with rollback, and isolated execution/preview foundations.

---

## Features

- **Project & File Management**: Create, rename, search, and delete projects and nested files/folders backed by Supabase PostgreSQL & Row Level Security (RLS).
- **Monaco Editor**: Multi-tab editing, unsaved indicators, `Ctrl+S` / `Cmd+S` save, and centralized language detection (Python, HTML, CSS, JavaScript, TypeScript).
- **Groq AI Assistant & Debugging**: Project-aware chat with SSE streaming, Python AST symbol indexing, Beginner/Professional explanation modes, and root-cause investigation.
- **Safe AI Code Changes**: Explicit-approval Monaco `DiffEditor` review, stale-patch detection, atomic multi-file application, change history, and version-checked rollback.
- **Execution & Live Preview**: Sandboxed HTML/CSS/JS `iframe` preview with responsive viewports, `RuntimeRegistry`, and Docker-ready `ExecutionManager` (safe `HTTP 503` when Docker is unavailable).
- **Authentication**: Supabase Auth (Sign Up, Sign In, Password Reset, JWT `ES256`/`RS256` JWKS & `HS256` verification).

---

## Tech Stack

| Layer | Technology |
| :--- | :--- |
| **Frontend** | React 19, TypeScript, Vite 6, Tailwind CSS 3, Monaco Editor, Lucide React |
| **Backend** | Python 3.14, FastAPI, Pydantic v2, HTTPX, PyJWT |
| **Database & Auth** | Supabase PostgreSQL (RLS) + Supabase Auth |
| **AI** | Groq API (`openai/gpt-oss-120b`) |

---

## Setup & Deployment

### 1. Prerequisites
- Node.js 20+ & npm
- Python 3.11+ & pip
- Supabase project (with SQL Editor access)
- Groq API key
- Docker Desktop (optional, required for live containerized Python/Node execution)

### 2. Environment Configuration
Copy `.env.example` to `backend/.env` and populate `SUPABASE_URL`, `SUPABASE_ANON_KEY`, and `GROQ_API_KEY`. Never commit `.env`.

### 3. Database Migrations
Run in order in the Supabase SQL Editor:
1. `backend/migrations/001_initial_schema.sql`
2. `backend/migrations/002_ai_conversations.sql`
3. `backend/migrations/003_ai_changes.sql`

### 4. Backend Startup
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### 5. Frontend Startup & Production Build
```bash
cd frontend
npm install
npm run dev       # Development
npm run build     # Production bundle -> frontend/dist/
```
