"""Skill assessment quiz endpoints (Cloud Firestore; score separate from resume score)."""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException

from app.firestore_db import get_store
from app.schemas import (
    QuizGenerateResponse,
    QuizQuestionWithAnswer,
    QuizSubmitRequest,
    QuizSubmitResponse,
)
from app.services.llm import LLMError
from app.services.quiz import generate_quiz_questions, grade_quiz, strip_answers
from app.services.recommender import get_role

router = APIRouter(prefix="/api/quiz", tags=["quiz"])


@router.post("/generate/{student_id}", response_model=QuizGenerateResponse)
def generate_quiz(
    student_id: int,
    count: int = 6,
    store: Any = Depends(get_store),
) -> QuizGenerateResponse:
    student = store.get_student(student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student not found.")

    latest_resume = store.get_latest_resume(student_id)
    matched_skills: list[str] = []
    missing_skills: list[str] = []
    if latest_resume:
        extracted = json.loads(latest_resume.extracted_json)
        matched_skills = extracted.get("output", {}).get("matched_skills", [])
        missing_skills = extracted.get("output", {}).get("missing_skills", [])

    past_attempts = store.list_quiz_attempts(student_id, completed_only=False, descending=False)
    previous_questions: list[str] = []
    for pa in past_attempts:
        try:
            for item in json.loads(pa.questions_json or "[]"):
                q_text = str(item.get("question", "")).strip()
                if q_text:
                    previous_questions.append(q_text)
        except Exception:
            continue

    role = get_role(student.target_role, stream=student.stream, course=student.course)
    safe_count = max(3, min(10, count))
    try:
        questions = generate_quiz_questions(
            role=role,
            matched_skills=matched_skills,
            missing_skills=missing_skills,
            count=safe_count,
            exclude_questions=previous_questions,
            attempt_number=len(past_attempts) + 1,
        )
    except LLMError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    attempt = store.create_quiz_attempt(
        student_id=student.id,
        target_role=role["name"],
        questions_json=json.dumps([q.model_dump() for q in questions]),
    )

    return QuizGenerateResponse(
        attempt_id=attempt.id,
        student_id=student.id,
        target_role=role["name"],
        questions=strip_answers(questions),
    )


@router.post("/submit", response_model=QuizSubmitResponse)
def submit_quiz(
    payload: QuizSubmitRequest,
    store: Any = Depends(get_store),
) -> QuizSubmitResponse:
    attempt = store.get_quiz_attempt(payload.attempt_id)
    if not attempt:
        raise HTTPException(status_code=404, detail="Quiz attempt not found.")

    questions = [
        QuizQuestionWithAnswer(**q) for q in json.loads(attempt.questions_json)
    ]
    if len(payload.answers) != len(questions):
        raise HTTPException(
            status_code=400,
            detail=f"Expected {len(questions)} answers, received {len(payload.answers)}.",
        )

    score, total, pct, weak_skills, strong_skills, results = grade_quiz(
        questions, payload.answers
    )
    store.update_quiz_attempt(
        attempt.id,
        answers_json=json.dumps(payload.answers),
        score=score,
        total=total,
        weak_skills_json=json.dumps(weak_skills),
    )

    return QuizSubmitResponse(
        attempt_id=attempt.id,
        student_id=attempt.student_id,
        target_role=attempt.target_role,
        quiz_score=score,
        total_questions=total,
        percentage=pct,
        weak_skills=weak_skills,
        strong_skills=strong_skills,
        results=results,
    )


@router.get("/history/{student_id}")
def quiz_history(student_id: int, store: Any = Depends(get_store)) -> dict:
    student = store.get_student(student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student not found.")

    rows = store.list_quiz_attempts(student_id, completed_only=True, descending=True)
    return {
        "student_id": student_id,
        "note": "Quiz scores are stored and shown separately from your resume score.",
        "attempts": [
            {
                "attempt_id": r.id,
                "target_role": r.target_role,
                "quiz_score": r.score,
                "total_questions": r.total,
                "percentage": round((r.score / r.total) * 100) if r.total else 0,
                "weak_skills": json.loads(r.weak_skills_json),
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rows
        ],
    }
