from fastapi import HTTPException, status

from app.core.config import settings
from app.models.execution import (
    ExecutionStrategy,
    ResourceRequirements,
    RuntimeDefinition,
)


class RuntimeRegistry:
    """Centralized, extensible registry of supported execution runtimes."""

    def __init__(self) -> None:
        self._runtimes: dict[str, RuntimeDefinition] = {}
        self._register_defaults()

    def _register_defaults(self) -> None:
        defaults = [
            RuntimeDefinition(
                language_id="python",
                display_name="Python",
                extensions=[".py"],
                executable="python3",
                strategy=ExecutionStrategy.INTERPRETER,
                entry_point_rules=["main.py", "app.py", "*.py"],
                default_timeout_seconds=settings.execution_default_timeout_seconds,
                max_output_bytes=settings.execution_max_output_bytes,
                resources=ResourceRequirements(memory_mb=256, cpu_cores=0.5, network_enabled=False),
                available=False,
            ),
            RuntimeDefinition(
                language_id="javascript",
                display_name="JavaScript (Node.js)",
                extensions=[".js", ".mjs", ".cjs"],
                executable="node",
                strategy=ExecutionStrategy.NODE_SUBPROCESS,
                entry_point_rules=["index.js", "main.js", "*.js"],
                default_timeout_seconds=settings.execution_default_timeout_seconds,
                max_output_bytes=settings.execution_max_output_bytes,
                resources=ResourceRequirements(memory_mb=256, cpu_cores=0.5, network_enabled=False),
                available=False,
            ),
            RuntimeDefinition(
                language_id="typescript",
                display_name="TypeScript",
                extensions=[".ts"],
                executable="node",
                strategy=ExecutionStrategy.TS_NODE,
                entry_point_rules=["index.ts", "main.ts", "*.ts"],
                default_timeout_seconds=settings.execution_default_timeout_seconds,
                max_output_bytes=settings.execution_max_output_bytes,
                resources=ResourceRequirements(memory_mb=256, cpu_cores=0.5, network_enabled=False),
                available=False,
            ),
            RuntimeDefinition(
                language_id="html",
                display_name="HTML (Browser Preview)",
                extensions=[".html", ".htm"],
                executable=None,
                strategy=ExecutionStrategy.BROWSER_PREVIEW,
                entry_point_rules=["index.html", "*.html"],
                default_timeout_seconds=settings.execution_default_timeout_seconds,
                max_output_bytes=settings.execution_max_output_bytes,
                available=True,
            ),
            RuntimeDefinition(
                language_id="css",
                display_name="CSS (Browser Preview)",
                extensions=[".css"],
                executable=None,
                strategy=ExecutionStrategy.BROWSER_PREVIEW,
                entry_point_rules=["styles.css", "*.css"],
                default_timeout_seconds=settings.execution_default_timeout_seconds,
                max_output_bytes=settings.execution_max_output_bytes,
                available=True,
            ),
        ]
        for rt in defaults:
            self.register(rt)

    def register(self, runtime: RuntimeDefinition) -> None:
        self._runtimes[runtime.language_id.lower()] = runtime

    def list_runtimes(self) -> list[RuntimeDefinition]:
        return list(self._runtimes.values())

    def get_by_language(self, language_id: str) -> RuntimeDefinition:
        rt = self._runtimes.get(language_id.strip().lower())
        if not rt:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported execution language: '{language_id}'.",
            )
        return rt

    def resolve(self, file_path: str, language_id: str | None = None) -> RuntimeDefinition:
        if language_id:
            rt = self.get_by_language(language_id)
            if not any(file_path.lower().endswith(ext) for ext in rt.extensions):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"File '{file_path}' does not match extensions for '{rt.language_id}'.",
                )
            return rt

        lower = file_path.lower()
        for rt in self._runtimes.values():
            if any(lower.endswith(ext) for ext in rt.extensions):
                return rt

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"No execution runtime registered for file '{file_path}'.",
        )


runtime_registry = RuntimeRegistry()
