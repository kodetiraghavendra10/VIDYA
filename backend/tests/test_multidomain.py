"""Multi-domain tests: one student each from Pharmacy, Engineering, and Degree + Other role."""

from __future__ import annotations

import io
import sys
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from reportlab.pdfgen import canvas

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.firestore_db import InMemoryStore, get_store  # noqa: E402
from app.main import app  # noqa: E402
from app.services.llm import LLMError  # noqa: E402


def _make_client():
    store = InMemoryStore()
    app.dependency_overrides[get_store] = lambda: store
    return TestClient(app), store


def _pdf(lines: list[str]) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    y = 760
    for line in lines:
        c.drawString(45, y, line)
        y -= 18
    c.save()
    return buf.getvalue()


CODING_WORDS = {"javascript", "react", "html", "css", "python", "git checkout", "fastapi", "useState"}


def test_catalog_dependent_dropdowns_match_course_lengths():
    client, _ = _make_client()
    try:
        resp = client.get("/api/catalog")
        assert resp.status_code == 200
        streams = {s["name"]: s for s in resp.json()["streams"]}
        assert set(streams.keys()) == {"Pharmacy", "Engineering", "Diploma", "Degree", "MBA", "MCA"}

        pharm_courses = {c["name"]: c for c in streams["Pharmacy"]["courses"]}
        assert pharm_courses["D.Pharm"]["duration_years"] == 2
        assert pharm_courses["B.Pharm"]["duration_years"] == 4
        assert pharm_courses["Pharm.D"]["duration_years"] == 6
        assert "Clinical Pharmacist" in pharm_courses["Pharm.D"]["roles"]
        assert "Medical Coding" in pharm_courses["B.Pharm"]["roles"]

        eng_courses = {c["name"]: c for c in streams["Engineering"]["courses"]}
        assert "Embedded Systems Engineer" in eng_courses["ECE"]["roles"]
        assert "PLC / SCADA Engineer" in eng_courses["EEE"]["roles"]
        assert "CAD Design Engineer" in eng_courses["Mechanical"]["roles"]
        assert "Quantity Surveyor" in eng_courses["Civil"]["roles"]

        deg_courses = {c["name"]: c for c in streams["Degree"]["courses"]}
        assert deg_courses["B.Com"]["duration_years"] == 3
        assert "Accountant" in deg_courses["B.Com"]["roles"]
        assert "Journalism" in deg_courses["BA"]["roles"]
    finally:
        app.dependency_overrides.clear()


def test_pharmacy_student_flow_scores_training_and_no_coding_quiz():
    client, store = _make_client()
    try:
        lines = [
            "Kavya Reddy",
            "Email: kavya.reddy@example.edu",
            "EDUCATION",
            "B.Pharm, Osmania University, 2022 - 2026, CGPA 8.6",
            "SKILLS",
            "Prescription Dispensing, Pharmacology, Patient Counseling, Inventory Management",
            "INTERNSHIP & TRAINING",
            "Hospital Pharmacy Internship at Apollo Care Hospital (45 days, 120 prescriptions assisted daily)",
        ]
        fake_extract = {
            "skills": [
                {"skill": "Prescription Dispensing", "evidence_line": lines[5]},
                {"skill": "Pharmacology", "evidence_line": lines[5]},
                {"skill": "Patient Counseling", "evidence_line": lines[5]},
                {"skill": "Inventory Management", "evidence_line": lines[5]},
            ],
            "projects": [
                {
                    "title": "Hospital Pharmacy Internship",
                    "description": "Assisted with dispensing and counseling during 45 days hospital training.",
                    "technologies": ["Prescription Dispensing"],
                    "metrics": "120 prescriptions",
                    "evidence_line": lines[7],
                }
            ],
            "education": [
                {
                    "degree": "B.Pharm",
                    "institution": "Osmania University",
                    "year": "2022 - 2026",
                    "score": "CGPA 8.6",
                    "evidence_line": lines[3],
                }
            ],
        }
        with patch("app.routers.resumes.extract_resume_structured", return_value=fake_extract):
            res = client.post(
                "/api/resumes/analyze",
                files={"file": ("kavya.pdf", _pdf(lines), "application/pdf")},
                data={
                    "name": "Kavya Reddy",
                    "stream": "Pharmacy",
                    "course": "B.Pharm",
                    "branch": "B.Pharm",
                    "year": "4th Year",
                    "target_role": "Community/Hospital Pharmacist",
                },
            )
        assert res.status_code == 200
        data = res.json()
        assert data["stream"] == "Pharmacy"
        assert data["course"] == "B.Pharm"
        assert data["requires_coding"] is False
        # Hospital internship scored like a project!
        assert data["score_breakdown"]["projects"] >= 18
        # Pharmacist license note includes "verify with the official body"
        assert any("verify with the official body" in lr["note"].lower() for lr in data["license_requirements"])
        assert any("pharmacy council" in lr["name"].lower() for lr in data["license_requirements"])

        # Verify stream & course persisted in Firestore store
        st = store.get_student(data["student_id"])
        assert st.stream == "Pharmacy" and st.course == "B.Pharm"

        # Quiz (using fallback on 503) must have NO coding questions
        with patch("app.services.quiz.generate_json", side_effect=LLMError("busy", 503)):
            q_resp = client.post(f"/api/quiz/generate/{data['student_id']}?count=6")
        assert q_resp.status_code == 200
        q_blob = " ".join(q["question"].lower() for q in q_resp.json()["questions"])
        for cw in CODING_WORDS:
            assert cw.lower() not in q_blob

        # Mock interview also stays non-coding
        with patch("app.services.interview.generate_json", side_effect=LLMError("busy", 503)):
            iv = client.post("/api/interview/question", json={"student_id": data["student_id"], "round_number": 1})
        assert iv.status_code == 200
        assert iv.json()["requires_coding"] is False
        assert iv.json()["domain"] == "pharmacy"
    finally:
        app.dependency_overrides.clear()


def test_engineering_ece_student_flow():
    client, _ = _make_client()
    try:
        lines = [
            "Rohan Kulkarni",
            "Email: rohan@example.edu",
            "EDUCATION",
            "B.Tech ECE, 2023 - 2027, CGPA 8.1",
            "SKILLS",
            "Embedded C, Microcontrollers, UART, SPI, I2C, Digital Electronics",
            "LAB WORK & PROJECTS",
            "STM32 Temperature Monitoring Lab using I2C sensor and UART logging",
        ]
        fake_extract = {
            "skills": [
                {"skill": "Embedded C", "evidence_line": lines[5]},
                {"skill": "Microcontrollers", "evidence_line": lines[5]},
                {"skill": "Digital Electronics", "evidence_line": lines[5]},
            ],
            "projects": [
                {
                    "title": "STM32 Temperature Monitoring Lab",
                    "description": "Interfaced I2C sensor with UART logging on STM32 board.",
                    "technologies": ["I2C", "UART", "STM32"],
                    "metrics": None,
                    "evidence_line": lines[7],
                }
            ],
            "education": [{"degree": "B.Tech ECE", "year": "2023 - 2027", "score": "CGPA 8.1", "evidence_line": lines[3]}],
        }
        with patch("app.routers.resumes.extract_resume_structured", return_value=fake_extract):
            res = client.post(
                "/api/resumes/analyze",
                files={"file": ("rohan.pdf", _pdf(lines), "application/pdf")},
                data={
                    "name": "Rohan Kulkarni",
                    "stream": "Engineering",
                    "course": "ECE",
                    "branch": "ECE",
                    "year": "3rd Year",
                    "target_role": "Embedded Systems Engineer",
                },
            )
        assert res.status_code == 200
        data = res.json()
        assert data["output"]["target_role"] == "Embedded Systems Engineer"
        assert "Embedded C" in data["output"]["matched_skills"]
        assert "RTOS" in data["output"]["missing_skills"]
        assert data["score_breakdown"]["projects"] >= 18
    finally:
        app.dependency_overrides.clear()


def test_degree_bcom_student_and_custom_other_role():
    client, _ = _make_client()
    try:
        lines = [
            "Sneha Iyer",
            "Email: sneha@example.edu",
            "EDUCATION",
            "B.Com, Christ University, 2023 - 2026, 82%",
            "SKILLS",
            "Tally Prime, MS Excel, Journal Entries, Bank Reconciliation, GST",
            "TRAINING",
            "Articleship Training at Rao Associates: reconciled 40 monthly bank statements",
        ]
        fake_extract = {
            "skills": [
                {"skill": "Tally Prime", "evidence_line": lines[5]},
                {"skill": "MS Excel", "evidence_line": lines[5]},
                {"skill": "Journal Entries", "evidence_line": lines[5]},
                {"skill": "Bank Reconciliation", "evidence_line": lines[5]},
            ],
            "projects": [
                {
                    "title": "Articleship Training",
                    "description": "Reconciled 40 monthly bank statements and verified vouchers.",
                    "technologies": ["Tally Prime"],
                    "metrics": "40 monthly bank statements",
                    "evidence_line": lines[7],
                }
            ],
            "education": [{"degree": "B.Com", "institution": "Christ University", "year": "2023 - 2026", "score": "82%", "evidence_line": lines[3]}],
        }
        with patch("app.routers.resumes.extract_resume_structured", return_value=fake_extract):
            res = client.post(
                "/api/resumes/analyze",
                files={"file": ("sneha.pdf", _pdf(lines), "application/pdf")},
                data={
                    "name": "Sneha Iyer",
                    "stream": "Degree",
                    "course": "B.Com",
                    "branch": "B.Com",
                    "year": "3rd Year",
                    "target_role": "Accountant",
                },
            )
        assert res.status_code == 200
        data = res.json()
        assert data["stream"] == "Degree"
        assert data["requires_coding"] is False
        assert "Tally Prime" in data["output"]["matched_skills"]
        assert data["score_breakdown"]["projects"] >= 18

        # Quiz must have NO coding questions
        with patch("app.services.quiz.generate_json", side_effect=LLMError("busy", 503)):
            q_resp = client.post(f"/api/quiz/generate/{data['student_id']}?count=5")
        assert q_resp.status_code == 200
        q_blob = " ".join(q["question"].lower() for q in q_resp.json()["questions"])
        for cw in CODING_WORDS:
            assert cw.lower() not in q_blob

        # Free-text "Other role" should NOT fall back to Frontend Developer
        with patch("app.routers.resumes.extract_resume_structured", return_value=fake_extract):
            custom = client.post(
                "/api/resumes/analyze",
                files={"file": ("sneha_custom.pdf", _pdf(lines), "application/pdf")},
                data={
                    "name": "Sneha Iyer",
                    "stream": "Degree",
                    "course": "B.Com",
                    "branch": "B.Com",
                    "year": "3rd Year",
                    "target_role": "Forensic Auditor",
                },
            )
        assert custom.status_code == 200
        assert custom.json()["output"]["target_role"] == "Forensic Auditor"
        assert custom.json()["requires_coding"] is False
        assert any("official body" in lr["note"].lower() for lr in custom.json()["license_requirements"])
    finally:
        app.dependency_overrides.clear()
