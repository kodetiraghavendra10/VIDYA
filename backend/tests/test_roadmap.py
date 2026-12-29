"""Roadmap tests: generation, Firestore persistence, and status tracking."""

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
from app.schemas import CareerOutput  # noqa: E402
from app.services.roadmap import GeneratedWeek  # noqa: E402


def _make_test_client():
    store = InMemoryStore()
    app.dependency_overrides[get_store] = lambda: store
    return TestClient(app), store


MOCK_WEEKS = [
    GeneratedWeek(week=1, topic="Git & GitHub workflow", milestone="Push Campus Event Portal with 5 meaningful commits.", resources=["Git official handbook", "GitHub Skills"]),
    GeneratedWeek(week=2, topic="React components & hooks", milestone="Rebuild event filter cards using reusable React components.", resources=["React.dev Learn Guide", "freeCodeCamp React"]),
]


def test_roadmap_generate_syncs_output_and_tracks_status():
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
                    "matched_skills": ["HTML", "CSS"], "missing_skills": ["React", "Git"],
                    "suggestions": ["Add measurable results"], "roadmap": [],
                }
            }),
            score=68,
        )

        with patch("app.routers.roadmap.generate_roadmap_weeks", return_value=MOCK_WEEKS):
            gen = client.post(f"/api/roadmap/generate/{student.id}?weeks=4")
        assert gen.status_code == 200
        rows = gen.json()
        assert len(rows) == 2
        assert rows[0]["status"] == "todo"
        assert rows[1]["topic"] == "React components & hooks"

        upd = client.patch(f"/api/roadmap/{rows[0]['id']}/status", json={"status": "done"})
        assert upd.status_code == 200
        assert upd.json()["status"] == "done"

        fetched = client.get(f"/api/roadmap/{student.id}")
        assert fetched.status_code == 200
        assert fetched.json()[0]["status"] == "done"

        output = CareerOutput(**json.loads(store.get_latest_resume(student.id).extracted_json)["output"])
        assert len(output.roadmap) == 2
        assert output.roadmap[0].topic == "Git & GitHub workflow"
    finally:
        app.dependency_overrides.clear()
