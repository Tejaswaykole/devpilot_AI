# DevPilot AI

**DevPilot AI** is an AI-powered developer workspace designed to streamline coding, project exploration, and intelligent assistance in a unified environment.

---

## Problem Statement

Modern software development often requires switching between editors, terminals, documentation, and external AI chat tools. This context switching slows down iteration, fragments project understanding, and makes AI assistance less aware of the active workspace.

## Objectives

- Provide a fast, modern, and extensible developer workspace.
- Integrate AI-assisted coding and reasoning directly into the development workflow.
- Maintain a clean separation between frontend UI, backend API orchestration, and data persistence.
- Support future desktop packaging without compromising web-first development speed.

## Planned Features

- **Workspace & Code Editor**: Project file exploration and code editing powered by Monaco Editor (planned).
- **AI Developer Assistant**: Context-aware code generation, explanation, and debugging via Groq API (planned).
- **Authentication & Persistence**: User accounts and workspace state backed by Supabase Auth and PostgreSQL (planned).
- **Desktop Application**: Cross-platform desktop distribution via Tauri in a later phase.

## Technology Stack

| Layer | Technology |
| :--- | :--- |
| **Frontend** | React, TypeScript, Vite, Tailwind CSS |
| **Editor** | Monaco Editor *(planned)* |
| **Backend** | Python, FastAPI |
| **Database & Auth** | Supabase PostgreSQL, Supabase Auth *(planned)* |
| **AI** | Groq API *(planned)* |
| **Desktop** | Tauri *(planned for A6)* |

## Architecture Overview

```text
devpilot_AI/
├── frontend/       # React + TypeScript + Vite + Tailwind CSS client
├── backend/        # Python + FastAPI service & AI orchestration
├── docs/           # Project documentation & architecture notes
├── .env.example    # Environment variable template (no real secrets)
├── .gitignore      # Git ignore rules for Node, Python, IDEs, and secrets
└── README.md       # Project overview and setup guide
```

## Git Workflow

- `main`: Stable production-ready branch.
- `develop`: Ongoing integration and development branch.
- `feature/<feature-name>`: Short-lived feature branches created from `develop`.

## Setup Instructions

### Prerequisites

- **Node.js** (v20+ recommended) and **npm**
- **Python** (3.11+ recommended) and **pip**
- **Git**

### 1. Clone the Repository

```bash
git clone https://github.com/Tejaswaykole/devpilot_AI.git
cd devpilot_AI
```

### 2. Configure Environment Variables

Copy `.env.example` to `.env` and populate the required keys:

```bash
cp .env.example .env
```

> **Note:** Never commit `.env` or expose service-role/API keys.

### 3. Frontend & Backend Scaffolds

Frontend (`frontend/`) and backend (`backend/`) scaffolds will be initialized in the next phase (`A1`).
