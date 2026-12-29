"""Student profile and multi-domain catalog endpoints (Cloud Firestore)."""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException

from app.firestore_db import Record, get_store
from app.schemas import StudentCreate, StudentResponse
from app.services.auth import get_current_user, get_optional_user
from app.services.recommender import (
    get_catalog_streams,
    get_role,
    list_roles_summary,
)

router = APIRouter(prefix="/api", tags=["students"])


@router.get("/catalog")
def get_catalog() -> dict:
    """Return full Stream > Course > Year > Role catalog plus detailed roles."""
    return {
        "streams": get_catalog_streams(),
        "roles": list_roles_summary(),
    }


@router.get("/roles")
def get_roles() -> dict:
    """Return curated target roles, skill rubrics, and stream hierarchy."""
    return {
        "streams": get_catalog_streams(),
        "roles": list_roles_summary(),
    }


@router.post("/students", response_model=StudentResponse)
def create_student(
    payload: StudentCreate,
    store: Any = Depends(get_store),
    current_user: Record | None = Depends(get_optional_user),
) -> StudentResponse:
    role = get_role(payload.target_role, stream=payload.stream, course=payload.course)
    student = store.create_student(
        user_id=current_user.id if current_user else None,
        name=payload.name.strip(),
        stream=payload.stream.strip(),
        course=payload.course.strip(),
        branch=payload.branch.strip(),
        year=payload.year.strip(),
        target_role=role["name"],
    )
    return StudentResponse.model_validate(student)


@router.get("/students", response_model=list[StudentResponse])
def list_students(
    store: Any = Depends(get_store),
    current_user: Record = Depends(get_current_user),
) -> list[StudentResponse]:
    rows = store.list_students(user_id=current_user.id)
    return [StudentResponse.model_validate(r) for r in rows]


@router.get("/students/{student_id}", response_model=StudentResponse)
def get_student(
    student_id: int,
    store: Any = Depends(get_store),
) -> StudentResponse:
    student = store.get_student(student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student not found.")
    return StudentResponse.model_validate(student)
