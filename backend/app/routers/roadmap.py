"""Week-by-week roadmap endpoints with status tracking (Cloud Firestore)."""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException

from app.firestore_db import Record, get_store
from app.schemas import (
    CareerOutput,
    RoadmapItemResponse,
    RoadmapStatusUpdate,
    RoadmapWeekBrief,
)
from app.services.llm import LLMError
from app.services.recommender import get_role
from app.services.roadmap import generate_roadmap_weeks

router = APIRouter(prefix="/api/roadmap", tags=["roadmap"])


def _to_response(row: Record) -> RoadmapItemResponse:
    return RoadmapItemResponse(
        id=row.id,
        student_id=row.student_id,
        week=row.week,
        topic=row.topic,
        status=row.status,  # type: ignore[arg-type]
        milestone=row.milestone or "",
        resources=json.loads(row.resources_json or "[]"),
    )


@router.post("/generate/{student_id}", response_model=list[RoadmapItemResponse])
def generate_roadmap(
    student_id: int,
    weeks: int = 6,
    store: Any = Depends(get_store),
) -> list[RoadmapItemResponse]:
    student = store.get_student(student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student not found.")

    latest_resume = store.get_latest_resume(student_id)
    matched_skills: list[str] = []
    missing_skills: list[str] = []
    extracted: dict | None = None
    if latest_resume:
        extracted = json.loads(latest_resume.extracted_json)
        out = extracted.get("output", {})
        matched_skills = out.get("matched_skills", [])
        missing_skills = out.get("missing_skills", [])

    attempts = store.list_quiz_attempts(student_id, completed_only=True, descending=True)
    weak_skills = json.loads(attempts[0].weak_skills_json) if attempts else []

    role = get_role(student.target_role, stream=student.stream, course=student.course)
    safe_weeks = max(4, min(12, weeks))
    try:
        generated = generate_roadmap_weeks(
            student_name=student.name,
            branch=student.branch,
            year=student.year,
            role=role,
            matched_skills=matched_skills,
            missing_skills=missing_skills,
            quiz_weak_skills=weak_skills,
            weeks=safe_weeks,
        )
    except LLMError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    rows = store.replace_roadmaps(
        student.id,
        [
            {
                "week": item.week,
                "topic": item.topic,
                "status": "todo",
                "milestone": item.milestone,
                "resources_json": json.dumps(item.resources),
            }
            for item in generated
        ],
    )

    # Keep the latest resume's validated CareerOutput roadmap snapshot in sync
    if latest_resume and extracted and "output" in extracted:
        updated_out = CareerOutput(
            **{
                **extracted["output"],
                "roadmap": [
                    RoadmapWeekBrief(week=r.week, topic=r.topic).model_dump()
                    for r in rows
                ],
            }
        )
        extracted["output"] = updated_out.model_dump()
        store.update_resume_extracted_json(latest_resume.id, json.dumps(extracted))

    return [_to_response(r) for r in rows]


@router.get("/{student_id}", response_model=list[RoadmapItemResponse])
def get_roadmap(
    student_id: int,
    store: Any = Depends(get_store),
) -> list[RoadmapItemResponse]:
    student = store.get_student(student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student not found.")

    rows = store.list_roadmaps(student_id)
    return [_to_response(r) for r in rows]


@router.patch("/{roadmap_id}/status", response_model=RoadmapItemResponse)
def update_roadmap_status(
    roadmap_id: int,
    payload: RoadmapStatusUpdate,
    store: Any = Depends(get_store),
) -> RoadmapItemResponse:
    row = store.get_roadmap(roadmap_id)
    if not row:
        raise HTTPException(status_code=404, detail="Roadmap week not found.")
    updated = store.update_roadmap_status(roadmap_id, payload.status)
    return _to_response(updated)
