"""Phase 2 tests: deterministic 50/25/10/15 Python scorer and grounded suggestions."""

from __future__ import annotations

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.schemas import VerifiedEducation, VerifiedProject, VerifiedSkill  # noqa: E402
from app.services.recommender import (  # noqa: E402
    build_follow_up_questions,
    build_grounded_suggestions,
    compare_with_target_role,
    generate_career_recommendations,
    get_role,
)
from app.services.scorer import score_resume  # noqa: E402


def test_scorer_rubric_bounds_and_determinism():
    role = get_role("Frontend Developer")
    lines = [
        "Aarav Sharma",
        "Email: aarav@example.edu | GitHub: github.com/aarav",
        "EDUCATION",
        "B.Tech Computer Science, 2023-2027, CGPA 8.4",
        "SKILLS",
        "HTML, CSS, JavaScript, React, Git, Responsive Design, TypeScript",
        "PROJECTS",
        "Built a responsive dashboard reducing load time by 40% for 120 users.",
        "Developed a quiz app using React and TypeScript with 25 automated tests.",
    ]
    skills = [
        VerifiedSkill(skill=s, evidence_line=lines[5])
        for s in ["HTML", "CSS", "JavaScript", "React", "Git", "Responsive Design", "TypeScript"]
    ]
    projects = [
        VerifiedProject(
            title="Dashboard",
            description="Built a responsive dashboard reducing load time by 40% for 120 users.",
            technologies=["React", "CSS"],
            metrics="40%",
            evidence_line=lines[7],
        ),
        VerifiedProject(
            title="Quiz App",
            description="Developed a quiz app using React and TypeScript with 25 automated tests.",
            technologies=["React", "TypeScript"],
            metrics="25 automated tests",
            evidence_line=lines[8],
        ),
    ]
    education = [
        VerifiedEducation(
            degree="B.Tech Computer Science",
            year="2023-2027",
            score="8.4",
            evidence_line=lines[3],
        )
    ]

    first = score_resume(
        role=role,
        verified_skills=skills,
        projects=projects,
        education=education,
        resume_lines=lines,
        student_branch="CSE",
    )
    second = score_resume(
        role=role,
        verified_skills=skills,
        projects=projects,
        education=education,
        resume_lines=lines,
        student_branch="CSE",
    )
    assert first == second
    assert 0 <= first.role_skill_match <= 50
    assert 0 <= first.projects <= 25
    assert 0 <= first.education <= 10
    assert 0 <= first.results_and_clarity <= 15
    assert first.total == (
        first.role_skill_match
        + first.projects
        + first.education
        + first.results_and_clarity
    )
    assert first.role_skill_match >= 40
    assert first.projects == 25
    assert first.education == 10
    assert first.results_and_clarity >= 13


def test_role_comparison_and_grounded_suggestions():
    role = get_role("Frontend Developer")
    lines = [
        "Campus Event Portal",
        "Built a website using HTML and CSS.",
    ]
    skills = [
        VerifiedSkill(skill="HTML", evidence_line=lines[1]),
        VerifiedSkill(skill="CSS", evidence_line=lines[1]),
    ]
    matched, missing = compare_with_target_role(skills, role)
    assert matched == ["HTML", "CSS"]
    assert "React" in missing and "Git" in missing

    projects = [
        VerifiedProject(
            title="Campus Event Portal",
            description="Built a website using HTML and CSS.",
            technologies=["HTML", "CSS"],
            metrics=None,
            evidence_line=lines[1],
        )
    ]
    suggestions = build_grounded_suggestions(
        projects=projects,
        education=[],
        missing_skills=missing,
        role=role,
        resume_lines=lines,
    )
    assert len(suggestions) > 0
    for sug in suggestions:
        if sug.anchor_type == "resume_line":
            assert sug.anchor_value in lines
        else:
            assert sug.anchor_value in missing

    questions = build_follow_up_questions(
        projects=projects,
        missing_skills=missing,
        role=role,
        resume_lines=lines,
    )
    assert any("measurable" in q.lower() for q in questions)

    recs = generate_career_recommendations(
        verified_skills=skills, branch="CSE", year="3rd Year", target_role="Frontend Developer"
    )
    assert len(recs) == 4
    assert recs[0].role in {"Frontend Developer", "Full-Stack Developer"}
