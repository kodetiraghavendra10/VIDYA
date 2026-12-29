"""Resume parsing and multi-domain analysis endpoints (Cloud Firestore)."""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from app.config import get_settings
from app.firestore_db import Record, get_store
from app.schemas import (
    CareerOutput,
    ParsedResumeResponse,
    ResumeAnalysisResponse,
    RoadmapWeekBrief,
)
from app.services.auth import get_optional_user
from app.services.llm import LLMError, extract_resume_structured
from app.services.parser import ResumeParseError, parse_resume_bytes
from app.services.recommender import (
    build_follow_up_questions,
    build_grounded_suggestions,
    compare_with_target_role,
    generate_career_recommendations,
    get_license_requirements,
    get_role,
)
from app.services.scorer import score_resume
from app.services.verifier import verify_extraction, verify_resume_belongs_to_user

router = APIRouter(prefix="/api/resumes", tags=["resumes"])


@router.post("/parse", response_model=ParsedResumeResponse)
async def parse_resume(file: UploadFile = File(...)) -> ParsedResumeResponse:
    """Upload a PDF or DOCX resume and return cleaned lines for verification."""
    settings = get_settings()
    try:
        content = await file.read()
        parsed = parse_resume_bytes(
            filename=file.filename or "",
            content=content,
            max_bytes=settings.max_upload_bytes,
        )
    except ResumeParseError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=500, detail=f"Unexpected error while reading file: {exc}"
        ) from exc

    return ParsedResumeResponse(
        filename=parsed.filename,
        file_type=parsed.file_type,
        page_count=parsed.page_count,
        line_count=parsed.line_count,
        char_count=parsed.char_count,
        lines=parsed.lines,
        raw_text=parsed.raw_text,
        warnings=parsed.warnings,
    )


def _baseline_roadmap_brief(role: dict, missing_skills: list[str]) -> list[RoadmapWeekBrief]:
    """Provide initial week topics tied to missing skills before full roadmap save."""
    topics = role.get("default_topics", [])
    missing_low = {s.lower() for s in missing_skills}
    prioritized = [t for t in topics if t["skill"].lower() in missing_low]
    remaining = [t for t in topics if t["skill"].lower() not in missing_low]
    selected = (prioritized + remaining)[:6]
    return [
        RoadmapWeekBrief(week=idx + 1, topic=item["topic"])
        for idx, item in enumerate(selected)
    ]


@router.post("/analyze", response_model=ResumeAnalysisResponse)
async def analyze_resume(
    file: UploadFile = File(...),
    name: str = Form(...),
    branch: str = Form(...),
    year: str = Form(...),
    target_role: str = Form(...),
    stream: str = Form(""),
    course: str = Form(""),
    student_id: int | None = Form(None),
    store: Any = Depends(get_store),
    current_user: Record | None = Depends(get_optional_user),
) -> ResumeAnalysisResponse:
    """Full pipeline: parse -> LLM extract -> Python verify -> score -> recommend -> Firestore."""
    settings = get_settings()
    clean_stream = stream.strip()
    clean_course = course.strip() or branch.strip()
    role = get_role(target_role, stream=clean_stream, course=clean_course)

    try:
        content = await file.read()
        parsed = parse_resume_bytes(
            filename=file.filename or "",
            content=content,
            max_bytes=settings.max_upload_bytes,
        )
    except ResumeParseError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    # Verify the uploaded CV belongs to the same person (logged-in user if authenticated,
    # otherwise the submitted form name) before calling Gemini or saving any record.
    expected_name = current_user.name if current_user else name.strip()
    if not verify_resume_belongs_to_user(expected_name, parsed.lines):
        raise HTTPException(
            status_code=400,
            detail="CV not found — uploaded resume does not match your account name.",
        )

    # Create or update student record in Cloud Firestore
    student = store.get_student(student_id) if student_id else None
    if (
        student is not None
        and current_user is not None
        and student.user_id is not None
        and student.user_id != current_user.id
    ):
        raise HTTPException(
            status_code=403,
            detail="You do not have permission to update another user's profile.",
        )
    if student is None:
        student = store.create_student(
            user_id=current_user.id if current_user else None,
            name=name.strip(),
            stream=clean_stream,
            course=clean_course,
            branch=branch.strip(),
            year=year.strip(),
            target_role=role["name"],
        )
    else:
        student = store.update_student(
            student.id,
            name=name.strip(),
            stream=clean_stream,
            course=clean_course,
            branch=branch.strip(),
            year=year.strip(),
            target_role=role["name"],
        )

    warnings = list(parsed.warnings)
    llm_used = True
    try:
        raw_extraction = extract_resume_structured(parsed.lines, role["name"])
    except LLMError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    verified_skills, verified_projects, verified_education, unverified_claims = (
        verify_extraction(raw_extraction, parsed.lines, role.get("aliases"))
    )
    matched_skills, missing_skills = compare_with_target_role(verified_skills, role)
    breakdown = score_resume(
        role=role,
        verified_skills=verified_skills,
        projects=verified_projects,
        education=verified_education,
        resume_lines=parsed.lines,
        student_branch=f"{student.stream} {student.course} {student.branch}",
    )
    suggestion_details = build_grounded_suggestions(
        projects=verified_projects,
        education=verified_education,
        missing_skills=missing_skills,
        role=role,
        resume_lines=parsed.lines,
    )
    follow_up_questions = build_follow_up_questions(
        projects=verified_projects,
        missing_skills=missing_skills,
        role=role,
        llm_questions=raw_extraction.get("follow_up_questions"),
        resume_lines=parsed.lines,
    )
    recommendations = generate_career_recommendations(
        verified_skills=verified_skills,
        branch=student.branch,
        year=student.year,
        target_role=role["name"],
        stream=student.stream,
    )
    license_reqs = get_license_requirements(role)

    output = CareerOutput(
        target_role=role["name"],
        resume_score=breakdown.total,
        matched_skills=matched_skills,
        missing_skills=missing_skills,
        suggestions=[s.text for s in suggestion_details],
        roadmap=_baseline_roadmap_brief(role, missing_skills),
    )

    extracted_payload = {
        "filename": parsed.filename,
        "stream": student.stream,
        "course": student.course,
        "role_domain": role.get("domain", ""),
        "requires_coding": bool(role.get("requires_coding", False)),
        "raw_lines": parsed.lines,
        "output": output.model_dump(),
        "score_breakdown": breakdown.model_dump(),
        "verified_skills": [s.model_dump() for s in verified_skills],
        "projects": [p.model_dump() for p in verified_projects],
        "education": [e.model_dump() for e in verified_education],
        "unverified_claims": unverified_claims,
        "suggestion_details": [s.model_dump() for s in suggestion_details],
        "follow_up_questions": follow_up_questions,
        "career_recommendations": [r.model_dump() for r in recommendations],
        "license_requirements": [lr.model_dump() for lr in license_reqs],
        "warnings": warnings,
        "llm_used": llm_used,
    }

    resume_row = store.create_resume(
        student_id=student.id,
        extracted_json=json.dumps(extracted_payload),
        score=breakdown.total,
    )

    return ResumeAnalysisResponse(
        resume_id=resume_row.id,
        student_id=student.id,
        stream=student.stream,
        course=student.course,
        role_domain=role.get("domain", ""),
        requires_coding=bool(role.get("requires_coding", False)),
        output=output,
        score_breakdown=breakdown,
        verified_skills=verified_skills,
        projects=verified_projects,
        education=verified_education,
        unverified_claims=unverified_claims,
        suggestion_details=suggestion_details,
        follow_up_questions=follow_up_questions,
        career_recommendations=recommendations,
        license_requirements=license_reqs,
        raw_lines_count=len(parsed.lines),
        warnings=warnings,
        llm_used=llm_used,
    )


@router.get("/latest/{student_id}", response_model=ResumeAnalysisResponse)
def get_latest_analysis(
    student_id: int,
    store: Any = Depends(get_store),
) -> ResumeAnalysisResponse:
    row = store.get_latest_resume(student_id)
    if not row:
        raise HTTPException(status_code=404, detail="No resume analysis found for this student.")
    data = json.loads(row.extracted_json)
    return ResumeAnalysisResponse(
        resume_id=row.id,
        student_id=row.student_id,
        stream=data.get("stream", ""),
        course=data.get("course", ""),
        role_domain=data.get("role_domain", ""),
        requires_coding=bool(data.get("requires_coding", False)),
        output=data["output"],
        score_breakdown=data["score_breakdown"],
        verified_skills=data.get("verified_skills", []),
        projects=data.get("projects", []),
        education=data.get("education", []),
        unverified_claims=data.get("unverified_claims", []),
        suggestion_details=data.get("suggestion_details", []),
        follow_up_questions=data.get("follow_up_questions", []),
        career_recommendations=data.get("career_recommendations", []),
        license_requirements=data.get("license_requirements", []),
        raw_lines_count=len(data.get("raw_lines", [])),
        warnings=data.get("warnings", []),
        llm_used=data.get("llm_used", True),
    )
