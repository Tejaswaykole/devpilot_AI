from pathlib import Path
import shutil
import tempfile

from app.core.security import validate_relative_path


class SandboxManager:
    """Manages isolated temporary workspaces for sandboxed execution."""

    def create_workspace(self, session_id: str, files: dict[str, str]) -> Path:
        root = Path(tempfile.mkdtemp(prefix=f"devpilot_exec_{session_id[:8]}_"))
        for rel_path, content in files.items():
            clean = validate_relative_path(rel_path)
            target = (root / clean).resolve()
            if not str(target).startswith(str(root.resolve())):
                raise ValueError(f"Unsafe path escaped workspace: {rel_path}")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
        return root

    def cleanup_workspace(self, root: Path) -> None:
        if root.exists():
            shutil.rmtree(root, ignore_errors=True)


sandbox_manager = SandboxManager()
