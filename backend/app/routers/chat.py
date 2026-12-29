"""Interactive mentor chat endpoints (Cloud Firestore)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException

from app.firestore_db import get_store
from app.schemas import ChatMessageResponse, ChatSendRequest
from app.services.chat import (
    build_starter_prompts,
    build_student_context,
    generate_mentor_reply,
)
from app.services.llm import LLMError

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.get("/{student_id}")
def get_chat_history(student_id: int, store: Any = Depends(get_store)) -> dict:
    student = store.get_student(student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student not found.")

    messages = store.list_chat_messages(student_id)
    latest_resume = store.get_latest_resume(student_id)
    roadmap_rows = store.list_roadmaps(student_id)

    return {
        "student_id": student_id,
        "starter_prompts": build_starter_prompts(student, latest_resume, roadmap_rows),
        "messages": [
            ChatMessageResponse.model_validate(m).model_dump(mode="json")
            for m in messages
        ],
    }


@router.post("/send", response_model=ChatMessageResponse)
def send_chat_message(
    payload: ChatSendRequest,
    store: Any = Depends(get_store),
) -> ChatMessageResponse:
    student = store.get_student(payload.student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student not found.")

    latest_resume = store.get_latest_resume(student.id)
    attempts = store.list_quiz_attempts(student.id, completed_only=True, descending=True)
    latest_quiz = attempts[0] if attempts else None
    roadmap_rows = store.list_roadmaps(student.id)
    history = store.list_chat_messages(student.id)

    context = build_student_context(
        student=student,
        latest_resume=latest_resume,
        latest_quiz=latest_quiz,
        roadmap_rows=roadmap_rows,
    )

    user_msg = store.create_chat_message(
        student_id=student.id,
        role="user",
        content=payload.message.strip(),
    )

    try:
        reply_text = generate_mentor_reply(
            context=context,
            history=history,
            user_message=payload.message.strip(),
        )
    except LLMError as exc:
        store.delete_chat_message(user_msg.id)
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    assistant_msg = store.create_chat_message(
        student_id=student.id,
        role="assistant",
        content=reply_text,
    )
    return ChatMessageResponse.model_validate(assistant_msg)
