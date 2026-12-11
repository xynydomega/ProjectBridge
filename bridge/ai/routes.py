from pathlib import Path
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from bridge.project_loader import (
    get_active_project,
    resolve_active_project_path,
    select_active_project_file,
)

from bridge.file_reader import (
    is_secret_file,
    validate_readable_file,
    read_text_file,
)

from bridge.scanner import discover_files
from bridge.api.responses import success_response
from bridge.ai.provider import generate_reply

router = APIRouter(prefix="/api/v1/ai", tags=["AI"])


class ChatTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=6000)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=6000)
    history: list[ChatTurn] = Field(default_factory=list, max_length=8)
    files: list[str] = Field(default_factory=list, max_length=4)


@router.post("/chat")
def chat(request: ChatRequest):

    project = get_active_project()
    context = []
    selected_files = []

    if project:
        allowed, root, message = resolve_active_project_path(".")

        if not allowed:
            raise HTTPException(status_code=403, detail=message)

        context.append(
            f"ACTIVE PROJECT: {project['project_name']}"
        )

        available_files = []

        for relative_path in discover_files(root):
            if is_secret_file(root / relative_path):
                continue

            available_files.append(relative_path)

        context.append(
            "PROJECT FILES (first 120):\n"
            + "\n".join(available_files[:120])
        )

        for relative_path in request.files:
            allowed, file_path, message = (
                select_active_project_file(relative_path)
            )

            if not allowed:
                raise HTTPException(status_code=403, detail=message)

            permitted, message = validate_readable_file(file_path)

            if not permitted:
                raise HTTPException(status_code=403, detail=message)

            result = read_text_file(file_path)

            if not result["success"]:
                raise HTTPException(status_code=422, detail=result["error"])

            content = result["content"][:14000]

            context.append(
                f"\nFILE: {relative_path}\n"
                f"CONTENT:\n{content}"
            )

            selected_files.append(relative_path)

    history = []

    for turn in request.history:
        history.append(
            f"{turn.role.upper()}: {turn.content}"
        )

    prompt = f"""
PROJECT CONTEXT:
{chr(10).join(context) if context else "No project is currently loaded."}

CONVERSATION HISTORY:
{chr(10).join(history)}

USER MESSAGE:
{request.message}
"""

    try:
        reply, model = generate_reply(prompt)

    except RuntimeError as error:
        status = 503 if "not configured" in str(error) else 502
        raise HTTPException(status_code=status, detail=str(error))

    except Exception:
        raise HTTPException(
            status_code=502,
            detail="Gemini request failed. Check the API key, model and provider availability."
        )

    return success_response(
        {
            "reply": reply,
            "model": model,
            "project": project["project_name"] if project else None,
            "context_files": selected_files,
        },
        "AI response generated."
    )
