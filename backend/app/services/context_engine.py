from dataclasses import dataclass, field
import re

from app.services.code_intelligence import analyze_source_file
from app.services.groq_client import get_model_spec
from app.services.storage import storage_service

_EXCLUDED_SEGMENTS = {
    ".git",
    "node_modules",
    ".venv",
    "venv",
    "__pycache__",
    "dist",
    "build",
    ".pytest_cache",
}

_SECRET_PATTERNS = (".env", ".pem", ".key", "secrets.", "credentials.")
_CONFIG_FILES = {
    "package.json",
    "tsconfig.json",
    "pyproject.toml",
    "requirements.txt",
    "vite.config.ts",
    "tailwind.config.js",
}
_ENTRY_POINTS = {"main.py", "app.py", "index.ts", "index.tsx", "main.tsx", "index.html"}


def is_excluded_path(path: str) -> bool:
    lower = path.lower().replace("\\", "/")
    parts = lower.split("/")
    if any(p in _EXCLUDED_SEGMENTS for p in parts):
        return True
    filename = parts[-1]
    if filename == ".env" or filename.startswith(".env.") and filename != ".env.example":
        return True
    return any(filename.endswith(pat) or filename.startswith(pat) for pat in _SECRET_PATTERNS if pat != ".env")


@dataclass
class ProjectSummary:
    project_name: str
    total_files: int
    total_folders: int
    extensions: dict[str, int] = field(default_factory=dict)
    config_files: list[str] = field(default_factory=list)
    entry_points: list[str] = field(default_factory=list)
    frameworks: list[str] = field(default_factory=list)
    directory_paths: list[str] = field(default_factory=list)


@dataclass
class ContextPackage:
    summary: ProjectSummary
    referenced_files: list[dict]
    context_text: str
    estimated_tokens: int


def scan_project(owner_id: str, project_id: str, access_token: str | None = None) -> ProjectSummary:
    project = storage_service.get_project(owner_id, project_id, access_token=access_token)
    raw_files = [
        f
        for f in storage_service._files.values()
        if f["project_id"] == project_id and not is_excluded_path(f["path"])
    ]

    summary = ProjectSummary(
        project_name=project.name,
        total_files=sum(1 for f in raw_files if not f["is_folder"]),
        total_folders=sum(1 for f in raw_files if f["is_folder"]),
    )

    frameworks: set[str] = set()
    for f in raw_files:
        if f["is_folder"]:
            summary.directory_paths.append(f["path"])
            continue
        name_lower = f["name"].lower()
        if "." in name_lower:
            ext = "." + name_lower.rsplit(".", 1)[1]
            summary.extensions[ext] = summary.extensions.get(ext, 0) + 1
        if name_lower in _CONFIG_FILES:
            summary.config_files.append(f["path"])
        if name_lower in _ENTRY_POINTS:
            summary.entry_points.append(f["path"])
        if name_lower == "package.json" and "react" in f["content"].lower():
            frameworks.add("React")
        if name_lower == "requirements.txt" and "fastapi" in f["content"].lower():
            frameworks.add("FastAPI")

    summary.frameworks = sorted(frameworks)
    return summary


def build_context_package(
    owner_id: str,
    project_id: str,
    query: str,
    active_file_id: str | None = None,
    selected_code: str | None = None,
    model: str | None = None,
    access_token: str | None = None,
) -> ContextPackage:
    summary = scan_project(owner_id, project_id, access_token=access_token)
    spec = get_model_spec(model)
    # Reserve half of context window for system prompt, user query, and model output
    char_budget = max(2000, (spec.context_window // 2) * 3)

    query_terms = {t for t in re.findall(r"[a-zA-Z0-9_]{2,}", query.lower())}
    candidates = [
        f
        for f in storage_service._files.values()
        if f["project_id"] == project_id
        and not f["is_folder"]
        and not is_excluded_path(f["path"])
    ]

    def _score(file_node: dict) -> int:
        score = 0
        if active_file_id and file_node["id"] == active_file_id:
            score += 100
        path_lower = file_node["path"].lower()
        content_lower = file_node["content"].lower()
        for term in query_terms:
            if term in path_lower:
                score += 15
            if term in content_lower:
                score += 5
        return score

    candidates.sort(key=_score, reverse=True)

    sections: list[str] = [
        f"Project: {summary.project_name} | Files: {summary.total_files} | "
        f"Frameworks: {', '.join(summary.frameworks) or 'None detected'}"
    ]
    if selected_code:
        sections.append(f"Selected Code:\n```\n{selected_code[:2000]}\n```")

    referenced: list[dict] = []
    used_chars = sum(len(s) for s in sections)

    for f in candidates:
        analysis = analyze_source_file(f["path"], f["content"], f.get("language"))
        symbol_str = ", ".join(f"{s.kind}:{s.name}({s.start_line}-{s.end_line})" for s in analysis.symbols[:15])
        snippet = f["content"][:2500]
        block = f"\n--- File: {f['path']} ---\n"
        if symbol_str:
            block += f"Symbols: {symbol_str}\n"
        block += snippet

        if used_chars + len(block) > char_budget:
            break
        sections.append(block)
        used_chars += len(block)
        referenced.append(
            {
                "file_id": f["id"],
                "path": f["path"],
                "symbols": [s.name for s in analysis.symbols[:10]],
            }
        )

    context_text = "\n".join(sections)
    return ContextPackage(
        summary=summary,
        referenced_files=referenced,
        context_text=context_text,
        estimated_tokens=max(1, len(context_text) // 4),
    )
