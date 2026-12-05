import json
from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.core.rate_limit import ai_rate_limiter
from app.core.security import AuthenticatedUser, get_current_owner_id, get_current_user
from app.services.ai_orchestrator import ai_orchestrator
from app.services.context_engine import build_context_package, scan_project
from app.services.groq_client import groq_client

router = APIRouter(prefix="/api/v1/ai", tags=["ai"])


class AiChatRequest(BaseModel):
    project_id: str
    prompt: str = Field(..., min_length=1, max_length=8000)
    conversation_id: Optional[str] = None
    active_file_id: Optional[str] = None
    selected_code: Optional[str] = Field(default=None, max_length=12000)
    model: Optional[str] = None
    stream: bool = False


class AiCodeRequest(BaseModel):
    project_id: str
    active_file_id: Optional[str] = None
    selected_code: str = Field(..., min_length=1, max_length=12000)
    prompt: Optional[str] = None
    model: Optional[str] = None


class AiContextRequest(BaseModel):
    project_id: str
    query: str = Field(..., min_length=1, max_length=2000)
    active_file_id: Optional[str] = None
    model: Optional[str] = None


@router.post("/chat")
async def ai_chat(
    payload: AiChatRequest,
    user: AuthenticatedUser = Depends(get_current_user),
):
    ai_rate_limiter.check(user.user_id)
    if payload.stream:
        ctx = build_context_package(
            owner_id=user.user_id,
            project_id=payload.project_id,
            query=payload.prompt,
            active_file_id=payload.active_file_id,
            selected_code=payload.selected_code,
            model=payload.model,
            access_token=user.access_token,
        )
        conv = ai_orchestrator._ensure_conversation(
            user.user_id,
            payload.project_id,
            payload.conversation_id,
            payload.prompt,
            payload.model or "default",
            access_token=user.access_token,
        )
        ai_orchestrator._append_message(
            conv["id"], "user", payload.prompt, access_token=user.access_token
        )
        messages = [
            {
                "role": "system",
                "content": (
                    "You are DevPilot AI, a concise coding assistant. "
                    "Be direct and brief: answer only what was asked using 2-5 short bullet points or a minimal code snippet. "
                    "Only give a detailed breakdown if the user explicitly asks for 'detail' or 'step-by-step'.\n\n"
                    f"{ctx.context_text}"
                ),
            },
            {"role": "user", "content": payload.prompt},
        ]

        async def _sse():
            chunks: list[str] = []
            async for chunk in groq_client.stream_chat_completion(messages=messages, model=payload.model):
                chunks.append(chunk)
                yield f"data: {json.dumps(chunk)}\n\n"
            ai_orchestrator._append_message(
                conv["id"],
                "assistant",
                "".join(chunks),
                model=payload.model,
                referenced_files=ctx.referenced_files,
                access_token=user.access_token,
            )
            yield "data: [DONE]\n\n"

        return StreamingResponse(_sse(), media_type="text/event-stream")

    return await ai_orchestrator.run_operation(
        owner_id=user.user_id,
        project_id=payload.project_id,
        prompt=payload.prompt,
        conversation_id=payload.conversation_id,
        active_file_id=payload.active_file_id,
        selected_code=payload.selected_code,
        model=payload.model,
        access_token=user.access_token,
    )


@router.post("/explain")
async def ai_explain(
    payload: AiCodeRequest,
    owner_id: str = Depends(get_current_owner_id),
):
    ai_rate_limiter.check(owner_id)
    prompt = payload.prompt or "Explain the selected code clearly, noting verified facts vs assumptions."
    return await ai_orchestrator.run_operation(
        owner_id=owner_id,
        project_id=payload.project_id,
        prompt=prompt,
        operation="explain",
        active_file_id=payload.active_file_id,
        selected_code=payload.selected_code,
        model=payload.model,
    )


@router.post("/review")
async def ai_review(
    payload: AiCodeRequest,
    owner_id: str = Depends(get_current_owner_id),
):
    ai_rate_limiter.check(owner_id)
    prompt = payload.prompt or "Review the selected code for bugs, edge cases, and improvements."
    return await ai_orchestrator.run_operation(
        owner_id=owner_id,
        project_id=payload.project_id,
        prompt=prompt,
        operation="review",
        active_file_id=payload.active_file_id,
        selected_code=payload.selected_code,
        model=payload.model,
    )


@router.post("/project-summary")
async def ai_project_summary(
    project_id: str = Query(...),
    owner_id: str = Depends(get_current_owner_id),
):
    summary = scan_project(owner_id=owner_id, project_id=project_id)
    return {
        "project_name": summary.project_name,
        "total_files": summary.total_files,
        "total_folders": summary.total_folders,
        "extensions": summary.extensions,
        "config_files": summary.config_files,
        "entry_points": summary.entry_points,
        "frameworks": summary.frameworks,
    }


@router.post("/context")
async def ai_context(
    payload: AiContextRequest,
    owner_id: str = Depends(get_current_owner_id),
):
    ctx = build_context_package(
        owner_id=owner_id,
        project_id=payload.project_id,
        query=payload.query,
        active_file_id=payload.active_file_id,
        model=payload.model,
    )
    return {
        "referenced_files": ctx.referenced_files,
        "estimated_tokens": ctx.estimated_tokens,
    }


@router.get("/conversations")
def list_conversations(
    project_id: Optional[str] = Query(default=None),
    user: AuthenticatedUser = Depends(get_current_user),
):
    return ai_orchestrator.list_conversations(
        owner_id=user.user_id, project_id=project_id, access_token=user.access_token
    )


@router.get("/conversations/{conversation_id}")
def get_conversation(
    conversation_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
):
    return ai_orchestrator.get_conversation(
        owner_id=user.user_id, conversation_id=conversation_id, access_token=user.access_token
    )


@router.delete("/conversations/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_conversation(
    conversation_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
):
    ai_orchestrator.delete_conversation(
        owner_id=user.user_id, conversation_id=conversation_id, access_token=user.access_token
    )
