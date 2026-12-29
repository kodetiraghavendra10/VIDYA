"""Phase 2 tests: evidence-line verification and anti-hallucination guardrails."""

from __future__ import annotations

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.recommender import get_role  # noqa: E402
from app.services.verifier import verify_extraction, verify_resume_belongs_to_user  # noqa: E402


def test_drops_fabricated_skills_and_bad_evidence():
    lines = [
        "Aarav Sharma",
        "B.Tech in Computer Science, 2023 - 2027, CGPA 8.4",
        "Skills: HTML, CSS, JavaScript, Python",
        "Built a campus event portal using HTML and CSS.",
    ]
    role = get_role("Frontend Developer")
    raw_extraction = {
        "skills": [
            {"skill": "HTML", "evidence_line": "Skills: HTML, CSS, JavaScript, Python"},
            # Fabricated evidence line
            {"skill": "React", "evidence_line": "Worked on React dashboards at Google"},
            # Real line, but skill is NOT present on that line
            {"skill": "Kubernetes", "evidence_line": "B.Tech in Computer Science, 2023 - 2027, CGPA 8.4"},
        ],
        "projects": [
            {
                "title": "Campus Event Portal",
                "description": "Built a campus event portal using HTML and CSS.",
                "technologies": ["HTML", "CSS", "React"],
                "metrics": "500 users",  # fabricated metric
                "evidence_line": "Built a campus event portal using HTML and CSS.",
            },
            {
                "title": "Fake AI Engine",
                "description": "Does not exist",
                "technologies": ["PyTorch"],
                "evidence_line": "Trained a transformer on 1M samples",
            },
        ],
        "education": [
            {
                "degree": "B.Tech in Computer Science",
                "year": "2023 - 2027",
                "score": "8.4",
                "evidence_line": "B.Tech in Computer Science, 2023 - 2027, CGPA 8.4",
            }
        ],
    }

    skills, projects, education, unverified = verify_extraction(
        raw_extraction, lines, role.get("aliases")
    )
    skill_names = {s.skill for s in skills}
    assert "HTML" in skill_names
    assert "CSS" in skill_names
    assert "JavaScript" in skill_names
    assert "React" not in skill_names
    assert "Kubernetes" not in skill_names

    assert len(projects) == 1
    assert projects[0].title == "Campus Event Portal"
    assert "React" not in projects[0].technologies
    assert projects[0].metrics is None

    assert len(education) == 1
    assert len(unverified) == 3  # React, Kubernetes, Fake AI Engine


def test_github_url_alone_does_not_claim_git_skill():
    lines = [
        "Priya Nair",
        "Email: priya@example.edu | GitHub: github.com/priya-nair",
        "Skills: HTML, CSS",
    ]
    role = get_role("Frontend Developer")
    skills, _, _, _ = verify_extraction({"skills": []}, lines, role.get("aliases"))
    skill_names = {s.skill for s in skills}
    assert "HTML" in skill_names
    assert "CSS" in skill_names
    assert "Git" not in skill_names


def test_js_alias_canonicalizes_and_does_not_match_json():
    lines = [
        "Skills: JS, React.js, JSON",
    ]
    role = get_role("Frontend Developer")
    skills, _, _, _ = verify_extraction({"skills": []}, lines, role.get("aliases"))
    skill_names = {s.skill for s in skills}
    assert "JavaScript" in skill_names
    assert "React" in skill_names

    lines_json_only = ["Worked with JSON payloads and digital tools"]
    skills_only_json, _, _, _ = verify_extraction({"skills": []}, lines_json_only, role.get("aliases"))
    assert "JavaScript" not in {s.skill for s in skills_only_json}
    assert "Git" not in {s.skill for s in skills_only_json}


def test_verify_resume_belongs_to_user():
    cv_lines = [
        "RAGHAVENDRA VENKATA SAI",
        "Email: rvs@example.edu | Hyderabad, India",
        "EDUCATION",
        "B.Tech CSE, 2023 - 2027",
    ]
    # Same person (case/initials/partial single name) -> True
    assert verify_resume_belongs_to_user("Raghavendra Venkata Sai", cv_lines) is True
    assert verify_resume_belongs_to_user("Raghavendra V. Sai", cv_lines) is True
    assert verify_resume_belongs_to_user("Raghavendra", cv_lines) is True

    # Different person's CV -> False
    assert verify_resume_belongs_to_user("Priya Nair", cv_lines) is False
    assert verify_resume_belongs_to_user("Aarav Sharma", cv_lines) is False


def test_analyze_rejects_mismatched_person_cv_with_cv_not_found():
    import io
    from fastapi.testclient import TestClient
    from reportlab.pdfgen import canvas
    from app.firestore_db import InMemoryStore, get_store
    from app.main import app

    store = InMemoryStore()
    app.dependency_overrides[get_store] = lambda: store
    client = TestClient(app)
    try:
        # Register as Priya Nair
        reg = client.post(
            "/api/auth/register",
            json={"name": "Priya Nair", "email": "priya@example.edu", "password": "password123"},
        )
        token = reg.json()["token"]

        # Create a PDF belonging to Aarav Sharma (different person!)
        buf = io.BytesIO()
        c = canvas.Canvas(buf)
        c.drawString(50, 750, "Aarav Sharma")
        c.drawString(50, 730, "B.Tech CSE 2027, Skills: HTML, CSS, JavaScript")
        c.save()

        resp = client.post(
            "/api/resumes/analyze",
            files={"file": ("aarav.pdf", buf.getvalue(), "application/pdf")},
            data={
                "name": "Aarav Sharma",  # even if someone types the other name in form!
                "stream": "Engineering",
                "course": "CSE",
                "branch": "CSE",
                "year": "3rd Year",
                "target_role": "Frontend Developer",
            },
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 400
        assert "CV not found" in resp.json()["detail"]
    finally:
        app.dependency_overrides.clear()
