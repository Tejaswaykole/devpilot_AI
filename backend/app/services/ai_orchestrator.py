from datetime import datetime, timezone
import uuid
from fastapi import HTTPException, status

from app.core.config import settings
from app.services.context_engine import build_context_package
from app.services.groq_client import groq_client
from app.services.supabase_rest import supabase_rest

_SYSTEM_PROMPT = (
    "You are DevPilot AI, a concise project-aware coding assistant. "
    "Be direct and brief: answer only what was asked in 2-5 short bullet points unless the user explicitly asks for detail. "
    "Distinguish verified facts from assumptions. Never claim to have executed code or modified files."
)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def classify_intent(operation: str | None, prompt: str) -> str:
    if operation:
        return operation
    lower = prompt.lower()
    if "explain" in lower:
        return "explain"
    if "review" in lower or "bug" in lower:
        return "review"
    if "summary" in lower or "structure" in lower:
        return "project_summary"
    if "suggest" in lower or "implement" in lower:
        return "suggest"
    return "chat"


class AiOrchestrator:
    def __init__(self) -> None:
        self._conversations: dict[str, dict] = {}
        self._messages: dict[str, list[dict]] = {}

    def reset(self) -> None:
        self._conversations.clear()
        self._messages.clear()

    def _use_supabase(self, access_token: str | None) -> bool:
        if settings.app_env == "test":
            return False
        if not access_token:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authenticated Supabase access token is required.",
            )
        if settings.demo_auth_enabled:
            import jwt as _jwt
            try:
                if _jwt.decode(access_token, options={"verify_signature": False}).get("iss") == "devpilot-demo":
                    return False
            except Exception:
                pass
        return True

    def list_conversations(
        self,
        owner_id: str,
        project_id: str | None = None,
        access_token: str | None = None,
    ) -> list[dict]:
        if self._use_supabase(access_token):
            assert access_token is not None
            params: dict[str, str] = {"select": "*", "order": "updated_at.desc"}
            if project_id:
                params["project_id"] = f"eq.{project_id}"
            return supabase_rest.select("ai_conversations", access_token, params=params)

        items = [
            c
            for c in self._conversations.values()
            if c["owner_id"] == owner_id and (not project_id or c["project_id"] == project_id)
        ]
        items.sort(key=lambda c: c["updated_at"], reverse=True)
        return items

    def get_conversation(
        self,
        owner_id: str,
        conversation_id: str,
        access_token: str | None = None,
    ) -> dict:
        if self._use_supabase(access_token):
            assert access_token is not None
            convs = supabase_rest.select(
                "ai_conversations",
                access_token,
                params={"id": f"eq.{conversation_id}", "select": "*"},
            )
            if not convs:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")
            msgs = supabase_rest.select(
                "ai_messages",
                access_token,
                params={
                    "conversation_id": f"eq.{conversation_id}",
                    "select": "*",
                    "order": "created_at.asc",
                },
            )
            return {**convs[0], "messages": msgs}

        conv = self._conversations.get(conversation_id)
        if not conv:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")
        if conv["owner_id"] != owner_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")
        return {**conv, "messages": self._messages.get(conversation_id, [])}

    def delete_conversation(
        self,
        owner_id: str,
        conversation_id: str,
        access_token: str | None = None,
    ) -> None:
        if self._use_supabase(access_token):
            assert access_token is not None
            self.get_conversation(owner_id, conversation_id, access_token=access_token)
            supabase_rest.delete(
                "ai_conversations", access_token, params={"id": f"eq.{conversation_id}"}
            )
            return

        self.get_conversation(owner_id, conversation_id)
        del self._conversations[conversation_id]
        self._messages.pop(conversation_id, None)

    def _ensure_conversation(
        self,
        owner_id: str,
        project_id: str,
        conversation_id: str | None,
        title: str,
        model: str,
        access_token: str | None = None,
    ) -> dict:
        if self._use_supabase(access_token):
            assert access_token is not None
            if conversation_id:
                convs = supabase_rest.select(
                    "ai_conversations",
                    access_token,
                    params={"id": f"eq.{conversation_id}", "select": "*"},
                )
                if not convs:
                    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")
                return convs[0]
            return supabase_rest.insert(
                "ai_conversations",
                access_token,
                {
                    "project_id": project_id,
                    "owner_id": owner_id,
                    "title": title[:80] or "New Conversation",
                    "model": model,
                },
            )

        if conversation_id:
            conv = self._conversations.get(conversation_id)
            if not conv or conv["owner_id"] != owner_id:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")
            return conv
        now = _now()
        conv = {
            "id": str(uuid.uuid4()),
            "project_id": project_id,
            "owner_id": owner_id,
            "title": title[:80] or "New Conversation",
            "model": model,
            "created_at": now,
            "updated_at": now,
        }
        self._conversations[conv["id"]] = conv
        self._messages[conv["id"]] = []
        return conv

    def _append_message(
        self,
        conversation_id: str,
        role: str,
        content: str,
        model: str | None = None,
        usage: dict | None = None,
        referenced_files: list[dict] | None = None,
        access_token: str | None = None,
    ) -> dict:
        if self._use_supabase(access_token):
            assert access_token is not None
            return supabase_rest.insert(
                "ai_messages",
                access_token,
                {
                    "conversation_id": conversation_id,
                    "role": role,
                    "content": content,
                    "model": model,
                    "prompt_tokens": (usage or {}).get("prompt_tokens", 0),
                    "completion_tokens": (usage or {}).get("completion_tokens", 0),
                    "total_tokens": (usage or {}).get("total_tokens", 0),
                    "status": "completed",
                    "referenced_files": referenced_files or [],
                },
            )

        msg = {
            "id": str(uuid.uuid4()),
            "conversation_id": conversation_id,
            "role": role,
            "content": content,
            "model": model,
            "prompt_tokens": (usage or {}).get("prompt_tokens", 0),
            "completion_tokens": (usage or {}).get("completion_tokens", 0),
            "total_tokens": (usage or {}).get("total_tokens", 0),
            "status": "completed",
            "referenced_files": referenced_files or [],
            "created_at": _now(),
        }
        self._messages.setdefault(conversation_id, []).append(msg)
        self._conversations[conversation_id]["updated_at"] = _now()
        return msg

    async def run_operation(
        self,
        owner_id: str,
        project_id: str,
        prompt: str,
        operation: str | None = None,
        conversation_id: str | None = None,
        active_file_id: str | None = None,
        selected_code: str | None = None,
        model: str | None = None,
        access_token: str | None = None,
    ) -> dict:
        target_model = model or settings.groq_default_model
        intent = classify_intent(operation, prompt)
        ctx = build_context_package(
            owner_id=owner_id,
            project_id=project_id,
            query=prompt,
            active_file_id=active_file_id,
            selected_code=selected_code,
            model=target_model,
            access_token=access_token,
        )
        conv = self._ensure_conversation(
            owner_id, project_id, conversation_id, prompt, target_model, access_token=access_token
        )
        self._append_message(conv["id"], "user", prompt, access_token=access_token)

        messages = [
            {"role": "system", "content": f"{_SYSTEM_PROMPT}\nOperation: {intent}\n\n{ctx.context_text}"},
            {"role": "user", "content": prompt},
        ]
        result = await groq_client.chat_completion(messages=messages, model=target_model)
        assistant_msg = self._append_message(
            conv["id"],
            "assistant",
            result["content"],
            model=result["model"],
            usage=result["usage"],
            referenced_files=ctx.referenced_files,
            access_token=access_token,
        )
        return {
            "conversation_id": conv["id"],
            "intent": intent,
            "message": assistant_msg,
            "referenced_files": ctx.referenced_files,
            "estimated_context_tokens": ctx.estimated_tokens,
        }


ai_orchestrator = AiOrchestrator()
