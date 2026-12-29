"""Domain-accurate Mock Interview Mode endpoints (Cloud Firestore)."""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException

from app.firestore_db import get_store
from app.schemas import (
    InterviewEvaluateRequest,
    InterviewEvaluateResponse,
    InterviewQuestionRequest,
    InterviewQuestionResponse,
)
from app.services.interview import (
    evaluate_interview_answer,
    generate_interview_question,
)
from app.services.llm import LLMError
from app.services.recommender import get_role

router = APIRouter(prefix="/api/interview", tags=["interview"])


@router.post("/question", response_model=InterviewQuestionResponse)
def next_interview_question(
    payload: InterviewQuestionRequest,
    store: Any = Depends(get_store),
) -> InterviewQuestionResponse:
    student = store.get_student(payload.student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student not found.")

    latest_resume = store.get_latest_resume(student.id)
    matched: list[str] = []
    missing: list[str] = []
    if latest_resume:
        out = json.loads(latest_resume.extracted_json).get("output", {})
        matched = out.get("matched_skills", [])
        missing = out.get("missing_skills", [])

    role = get_role(student.target_role, stream=student.stream, course=student.course)
    try:
        return generate_interview_question(
            role=role,
            student_name=student.name,
            branch=f"{student.course or student.branch}",
            year=student.year,
            matched_skills=matched,
            missing_skills=missing,
            round_number=payload.round_number,
            previous_questions=payload.previous_questions,
        )
    except LLMError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.post("/evaluate", response_model=InterviewEvaluateResponse)
def evaluate_answer(
    payload: InterviewEvaluateRequest,
    store: Any = Depends(get_store),
) -> InterviewEvaluateResponse:
    student = store.get_student(payload.student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student not found.")

    role = get_role(student.target_role, stream=student.stream, course=student.course)
    try:
        return evaluate_interview_answer(
            role=role,
            question=payload.question,
            focus_skill=payload.focus_skill,
            answer=payload.answer,
        )
    except LLMError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
