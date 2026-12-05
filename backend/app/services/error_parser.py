from datetime import datetime, timezone
import re
from app.models.execution import RuntimeErrorEvent

_PY_TRACEBACK_RE = re.compile(r'File "([^"]+)", line (\d+)')
_PY_EXC_RE = re.compile(r'^([A-Za-z_][A-Za-z0-9_]*(?:Error|Exception)):\s*(.+)$', re.MULTILINE)
_NODE_STACK_RE = re.compile(r'at\s+(?:.+?\s+\()?([^():\n]+):(\d+):(\d+)\)?')


def parse_runtime_errors(
    session_id: str,
    runtime: str,
    stderr: str,
    default_file: str,
) -> list[RuntimeErrorEvent]:
    if not stderr.strip():
        return []

    now = datetime.now(timezone.utc)
    if runtime == "python":
        matches = _PY_TRACEBACK_RE.findall(stderr)
        file_path, line_str = matches[-1] if matches else (default_file, "1")
        exc_match = _PY_EXC_RE.search(stderr)
        error_type = exc_match.group(1) if exc_match else "RuntimeError"
        message = exc_match.group(2).strip() if exc_match else stderr.strip().splitlines()[-1]
        return [
            RuntimeErrorEvent(
                session_id=session_id,
                runtime=runtime,
                error_type=error_type,
                message=message,
                file_path=file_path,
                line=int(line_str),
                column=1,
                stack_trace=stderr.strip(),
                timestamp=now,
            )
        ]

    if runtime in ("javascript", "typescript"):
        stack_match = _NODE_STACK_RE.search(stderr)
        file_path = stack_match.group(1) if stack_match else default_file
        line = int(stack_match.group(2)) if stack_match else 1
        col = int(stack_match.group(3)) if stack_match else 1
        first_line = stderr.strip().splitlines()[0]
        return [
            RuntimeErrorEvent(
                session_id=session_id,
                runtime=runtime,
                error_type="RuntimeError",
                message=first_line,
                file_path=file_path,
                line=line,
                column=col,
                stack_trace=stderr.strip(),
                timestamp=now,
            )
        ]

    return []
