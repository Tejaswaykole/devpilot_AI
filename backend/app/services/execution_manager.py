from abc import ABC, abstractmethod
import asyncio
from datetime import datetime, timezone
import shutil
import subprocess
import uuid
from fastapi import HTTPException, status

from app.core.config import settings
from app.core.security import validate_relative_path
from app.models.execution import (
    ExecutionOutput,
    ExecutionRequest,
    ExecutionSession,
    ExecutionStatus,
    RuntimeDefinition,
    StreamType,
)
from app.services.runtime_registry import runtime_registry
from app.services.sandbox_manager import sandbox_manager


def _now() -> datetime:
    return datetime.now(timezone.utc)


class BaseExecutionRunner(ABC):
    """Abstract sandbox runner interface (Docker, microVM, etc.)."""

    @abstractmethod
    def is_available(self) -> bool:
        raise NotImplementedError

    @abstractmethod
    async def start(self, session: ExecutionSession, runtime: RuntimeDefinition) -> None:
        raise NotImplementedError

    @abstractmethod
    async def stop(self, session_id: str) -> None:
        raise NotImplementedError


class UnavailableSandboxRunner(BaseExecutionRunner):
    """Safe default runner when no isolated sandbox (e.g. Docker) is available."""

    def is_available(self) -> bool:
        return False

    async def start(self, session: ExecutionSession, runtime: RuntimeDefinition) -> None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                f"Secure execution sandbox ('{settings.execution_sandbox_backend}') is unavailable. "
                "Host execution is disabled."
            ),
        )

    async def stop(self, session_id: str) -> None:
        return None


class DockerExecutionRunner(BaseExecutionRunner):
    """Isolated Docker container runner with network disabled and resource limits."""

    def _docker_bin(self) -> str | None:
        found = shutil.which("docker")
        if found:
            return found
        for candidate in (
            r"C:\Users\tejas\AppData\Local\Programs\DockerDesktop\resources\bin\docker.exe",
            r"C:\Program Files\Docker\Docker\resources\bin\docker.exe",
        ):
            if shutil.os.path.exists(candidate):
                return candidate
        return None

    def is_available(self) -> bool:
        return self._docker_bin() is not None

    async def start(
        self,
        session: ExecutionSession,
        runtime: RuntimeDefinition,
        files: dict[str, str] | None = None,
    ) -> None:
        workspace = sandbox_manager.create_workspace(session.session_id, files or {})
        image = "python:3.12-slim" if runtime.language_id == "python" else "node:22-alpine"
        cmd_exec = "python3" if runtime.language_id == "python" else "node"
        container_name = f"devpilot-{session.session_id[:12]}"
        docker_exe = self._docker_bin() or "docker"
        docker_cmd = [
            docker_exe,
            "run",
            "--rm",
            "--name",
            container_name,
            "--network=none",
            "--read-only",
            "--memory=256m",
            "--cpus=0.5",
            "--pids-limit=64",
            "-v",
            f"{workspace}:/workspace:ro",
            "-w",
            "/workspace",
            image,
            cmd_exec,
            session.file_path,
        ]
        try:
            proc = await asyncio.to_thread(
                subprocess.run,
                docker_cmd,
                capture_output=True,
                text=True,
                timeout=session.timeout_seconds,
            )
            session.exit_code = proc.returncode
            session.status = (
                ExecutionStatus.COMPLETED if proc.returncode == 0 else ExecutionStatus.FAILED
            )
            if proc.stdout:
                execution_manager._append_output(session.session_id, StreamType.STDOUT, proc.stdout)
            if proc.stderr:
                execution_manager._append_output(session.session_id, StreamType.STDERR, proc.stderr)
        except subprocess.TimeoutExpired:
            await self.stop(session.session_id)
            session.status = ExecutionStatus.TIMEOUT
            execution_manager._append_output(
                session.session_id, StreamType.STDERR, "Execution timed out."
            )
        finally:
            session.completed_at = _now()
            sandbox_manager.cleanup_workspace(workspace)

    async def stop(self, session_id: str) -> None:
        container_name = f"devpilot-{session_id[:12]}"
        await asyncio.to_thread(
            subprocess.run, ["docker", "rm", "-f", container_name], capture_output=True
        )


class ExecutionManager:
    """Manages execution sessions, ownership, timeouts, output buffers, and runner lifecycle."""

    def __init__(self, runner: BaseExecutionRunner | None = None) -> None:
        if runner is not None:
            self._runner = runner
        elif settings.execution_enabled and settings.execution_sandbox_backend == "docker":
            self._runner = DockerExecutionRunner()
        else:
            self._runner = UnavailableSandboxRunner()
        self._sessions: dict[str, ExecutionSession] = {}
        self._outputs: dict[str, list[ExecutionOutput]] = {}

    def reset(self) -> None:
        self._sessions.clear()
        self._outputs.clear()

    def _clamp_timeout(self, requested: int | None) -> int:
        if requested is None:
            return settings.execution_default_timeout_seconds
        return max(1, min(requested, settings.execution_max_timeout_seconds))

    async def create_and_start_session(
        self,
        user_id: str,
        request: ExecutionRequest,
        files: dict[str, str] | None = None,
    ) -> ExecutionSession:
        clean_path = validate_relative_path(request.file_path)
        runtime = runtime_registry.resolve(clean_path, request.language)
        timeout_seconds = self._clamp_timeout(request.timeout)

        session = ExecutionSession(
            session_id=str(uuid.uuid4()),
            user_id=user_id,
            project_id=request.project_id,
            file_path=clean_path,
            runtime=runtime.language_id,
            status=ExecutionStatus.PENDING,
            timeout_seconds=timeout_seconds,
            started_at=_now(),
        )
        self._sessions[session.session_id] = session
        self._outputs[session.session_id] = []

        if not settings.execution_enabled or not self._runner.is_available():
            session.status = ExecutionStatus.UNAVAILABLE
            session.completed_at = _now()
            self._append_output(
                session.session_id,
                StreamType.SYSTEM,
                "Secure execution sandbox is unavailable.",
            )
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Secure execution sandbox is unavailable or disabled.",
            )

        session.status = ExecutionStatus.RUNNING
        if isinstance(self._runner, DockerExecutionRunner):
            await self._runner.start(session, runtime, files=files)
        else:
            await self._runner.start(session, runtime)
        return session

    def get_session(self, user_id: str, session_id: str) -> ExecutionSession:
        session = self._sessions.get(session_id)
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Execution session not found.",
            )
        if session.user_id != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have access to this execution session.",
            )
        return session

    def get_outputs(self, user_id: str, session_id: str) -> list[ExecutionOutput]:
        self.get_session(user_id, session_id)
        return list(self._outputs.get(session_id, []))

    async def stop_session(self, user_id: str, session_id: str) -> ExecutionSession:
        session = self.get_session(user_id, session_id)
        await self._runner.stop(session_id)
        session.status = ExecutionStatus.STOPPED
        session.completed_at = _now()
        return session

    def _append_output(self, session_id: str, stream_type: StreamType, content: str) -> None:
        self._outputs.setdefault(session_id, []).append(
            ExecutionOutput(
                session_id=session_id,
                stream_type=stream_type,
                content=content,
                timestamp=_now(),
            )
        )


execution_manager = ExecutionManager()
