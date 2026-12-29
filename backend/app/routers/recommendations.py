"""Career recommendations endpoint grounded in verified resume & quiz data (Cloud Firestore)."""

import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException

from app.firestore_db import get_store
from app.schemas import CareerRecommendation, VerifiedSkill
from app.services.recommender import generate_career_recommendations

router = APIRouter(prefix="/api/recommendations", tags=["recommendations"])


@router.get("/{student_id}", response_model=list[CareerRecommendation])
def get_recommendations(
    student_id: int,
    store: Any = Depends(get_store),
) -> list[CareerRecommendation]:
    student = store.get_student(student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student not found.")

    latest_resume = store.get_latest_resume(student_id)
    if not latest_resume:
        raise HTTPException(
            status_code=404,
            detail="No analyzed resume found for this student yet. Upload a resume first.",
        )

    extracted = json.loads(latest_resume.extracted_json)
    verified_skills = [VerifiedSkill(**s) for s in extracted.get("verified_skills", [])]

    attempts = store.list_quiz_attempts(student_id, completed_only=True, descending=True)
    weak_skills = json.loads(attempts[0].weak_skills_json) if attempts else []

    return generate_career_recommendations(
        verified_skills=verified_skills,
        branch=student.branch,
        year=student.year,
        target_role=student.target_role,
        stream=student.stream,
        quiz_weak_skills=weak_skills,
    )
