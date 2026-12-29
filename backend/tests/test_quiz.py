"""Role skill quiz tests: generation, rotation, grading, fallback, and separate score storage."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.firestore_db import InMemoryStore, get_store  # noqa: E402
from app.main import app  # noqa: E402
from app.schemas import QuizQuestionWithAnswer  # noqa: E402
from app.services.llm import LLMError  # noqa: E402
from app.services.quiz import generate_quiz_questions, grade_quiz, strip_answers  # noqa: E402
from app.services.recommender import get_role  # noqa: E402


def _make_test_client():
    store = InMemoryStore()
    app.dependency_overrides[get_store] = lambda: store
    return TestClient(app), store


SAMPLE_QUESTIONS = [
    QuizQuestionWithAnswer(
        id=1, skill="React", difficulty="beginner",
        question="Which hook manages local component state in React?",
        options=["useState", "useSql", "useHtml", "useStyle"],
        correct_index=0, explanation="useState stores and updates state inside function components.",
    ),
    QuizQuestionWithAnswer(
        id=2, skill="Git", difficulty="beginner",
        question="Which command creates and switches to a new branch?",
        options=["git pull", "git checkout -b feat", "git init", "git push"],
        correct_index=1, explanation="git checkout -b creates a branch and checks it out.",
    ),
    QuizQuestionWithAnswer(
        id=3, skill="JavaScript", difficulty="intermediate",
        question="Which keyword handles a Promise cleanly inside an async function?",
        options=["defer", "await", "yield", "hold"],
        correct_index=1, explanation="await pauses execution inside an async function until the Promise resolves.",
    ),
]


def test_strip_answers_and_grade_quiz():
    public = strip_answers(SAMPLE_QUESTIONS)
    assert len(public) == 3
    assert "correct_index" not in public[0].model_dump()

    score, total, pct, weak, strong, results = grade_quiz(SAMPLE_QUESTIONS, [0, 0, 1])
    assert score == 2
    assert total == 3
    assert pct == 67
    assert weak == ["Git"]
    assert strong == ["React", "JavaScript"]
    assert results[1].is_correct is False
    assert results[1].correct_index == 1


def test_quiz_endpoints_keep_score_separate_from_resume():
    client, store = _make_test_client()
    try:
        student = store.create_student(
            user_id=None, name="Aarav", stream="Engineering", course="CSE", branch="CSE", year="3rd Year", target_role="Frontend Developer"
        )
        store.create_resume(
            student_id=student.id,
            extracted_json=json.dumps({
                "output": {
                    "target_role": "Frontend Developer", "resume_score": 68,
                    "matched_skills": ["HTML", "CSS", "JavaScript"], "missing_skills": ["React", "Git"],
                    "suggestions": [], "roadmap": [],
                }
            }),
            score=68,
        )

        with patch("app.routers.quiz.generate_quiz_questions", return_value=SAMPLE_QUESTIONS):
            gen = client.post(f"/api/quiz/generate/{student.id}?count=3")
        assert gen.status_code == 200
        gen_data = gen.json()
        assert len(gen_data["questions"]) == 3
        assert "correct_index" not in gen_data["questions"][0]

        sub = client.post("/api/quiz/submit", json={"attempt_id": gen_data["attempt_id"], "answers": [0, 1, 0]})
        assert sub.status_code == 200
        sub_data = sub.json()
        assert sub_data["quiz_score"] == 2
        assert sub_data["weak_skills"] == ["JavaScript"]
        assert "separately" in sub_data["note"].lower()

        assert store.get_latest_resume(student.id).score == 68

        hist = client.get(f"/api/quiz/history/{student.id}")
        assert hist.status_code == 200
        assert len(hist.json()["attempts"]) == 1
        assert hist.json()["attempts"][0]["quiz_score"] == 2
    finally:
        app.dependency_overrides.clear()


def test_quiz_falls_back_cleanly_on_gemini_503():
    role = get_role("Community/Hospital Pharmacist", stream="Pharmacy", course="B.Pharm")
    with patch("app.services.quiz.generate_json", side_effect=LLMError("Gemini temporarily busy", status_code=503)):
        qs1 = generate_quiz_questions(role=role, matched_skills=[], missing_skills=role["core_skills"], count=6, attempt_number=1)
        qs2 = generate_quiz_questions(
            role=role, matched_skills=[], missing_skills=role["core_skills"], count=6,
            exclude_questions=[q.question for q in qs1], attempt_number=2,
        )
    assert len(qs1) == 6 and len(qs2) == 6
    assert any(q.skill in role["core_skills"] for q in qs1)
    assert all(len(q.options) == 4 and 0 <= q.correct_index <= 3 for q in qs1 + qs2)
    assert {q.question for q in qs1}.isdisjoint({q.question for q in qs2})
