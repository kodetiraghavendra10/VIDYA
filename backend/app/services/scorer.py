"""Deterministic Python resume scorer (0-100).

Rubric strictly enforced in code (never delegated to the LLM):
- Role skill match: 50 pts (core skills: 38 pts, nice-to-have skills: 12 pts)
- Projects: 25 pts (count: 10 pts, target-role relevance: 9 pts, detail/tech: 6 pts)
- Education: 10 pts (degree: 4 pts, branch alignment: 3 pts, year/score/details: 3 pts)
- Measurable results & clarity: 15 pts (metrics: 7 pts, action verbs: 4 pts, structure: 4 pts)
"""

from __future__ import annotations

import re
from typing import Any

from app.schemas import ScoreBreakdown, VerifiedEducation, VerifiedProject, VerifiedSkill

ACTION_VERBS = {
    "built",
    "created",
    "developed",
    "designed",
    "deployed",
    "implemented",
    "optimized",
    "automated",
    "analyzed",
    "engineered",
    "launched",
    "integrated",
    "refactored",
    "reduced",
    "improved",
    "achieved",
    "led",
    "published",
}

METRIC_PATTERNS = [
    r"\b\d+(?:\.\d+)?\s*%",
    r"\b\d+\s*(?:\+|x)\b",
    r"\b\d+\s+(?:[a-z]+\s+)?(?:users?|classmates?|students?|patients?|prescriptions?|samples?|batches?|reports?|audits?|clients?|leads?|articles?|customers?|visitors?|requests?|queries|ms|seconds?|mins?|minutes?|days?|weeks?|months?|hours?|projects?|commits?|tests?|apis?|endpoints?|pages?|downloads?|stars?|units?|hours?)\b",
    r"(?:used by|serving|reduced by|improved by|increased by|saved|cut|completed|audited|processed|handled|dispensed|tested)\s+[^.\n]{0,20}\d+",
]


def score_resume(
    *,
    role: dict[str, Any],
    verified_skills: list[VerifiedSkill],
    projects: list[VerifiedProject],
    education: list[VerifiedEducation],
    resume_lines: list[str],
    student_branch: str = "",
) -> ScoreBreakdown:
    """Compute a transparent 50/25/10/15 score breakdown strictly in Python."""
    notes: list[str] = []
    skill_set = {s.skill.lower() for s in verified_skills}

    # ------------------------------------------------------------------
    # 1. Role skill match (50 pts: 38 core + 12 nice-to-have)
    # ------------------------------------------------------------------
    core_skills: list[str] = role["core_skills"]
    nice_skills: list[str] = role.get("nice_to_have_skills", [])

    matched_core = [s for s in core_skills if s.lower() in skill_set]
    matched_nice = [s for s in nice_skills if s.lower() in skill_set]

    core_pts = round(38 * (len(matched_core) / len(core_skills))) if core_skills else 0
    nice_pts = round(12 * (len(matched_nice) / len(nice_skills))) if nice_skills else 0
    role_skill_match = min(50, core_pts + nice_pts)
    notes.append(
        f"Skills: {len(matched_core)}/{len(core_skills)} core ({core_pts}/38) "
        f"+ {len(matched_nice)}/{len(nice_skills)} nice-to-have ({nice_pts}/12)."
    )

    # ------------------------------------------------------------------
    # 2. Projects / Internships / Training / Lab Work (25 pts)
    # ------------------------------------------------------------------
    num_projects = len(projects)
    if num_projects == 0:
        proj_count_pts = 0
    elif num_projects == 1:
        proj_count_pts = 6
    else:
        proj_count_pts = 10

    general_exp_keywords = {
        "internship",
        "intern",
        "training",
        "industrial training",
        "hospital",
        "clinical",
        "rotation",
        "clerkship",
        "lab",
        "laboratory",
        "experiment",
        "workshop",
        "project",
        "survey",
        "dissertation",
        "thesis",
    }
    proj_keywords = [k.lower() for k in role.get("project_keywords", [])] + list(general_exp_keywords)
    role_skill_terms = [s.lower() for s in core_skills + nice_skills]
    relevant_projects = 0
    detailed_projects = 0
    for proj in projects:
        blob = " ".join(
            [proj.title, proj.description, proj.evidence_line, " ".join(proj.technologies)]
        ).lower()
        if any(kw in blob for kw in proj_keywords) or any(sk in blob for sk in role_skill_terms):
            relevant_projects += 1
        if proj.technologies or len(proj.description.split()) >= 10:
            detailed_projects += 1

    if num_projects == 0:
        proj_rel_pts = 0
        proj_detail_pts = 0
    else:
        proj_rel_pts = round(9 * min(1.0, relevant_projects / num_projects))
        proj_detail_pts = round(6 * min(1.0, detailed_projects / num_projects))

    projects_score = min(25, proj_count_pts + proj_rel_pts + proj_detail_pts)
    notes.append(
        f"Projects/Internships/Lab: {num_projects} verified ({proj_count_pts}/10), "
        f"{relevant_projects} relevant ({proj_rel_pts}/9), "
        f"{detailed_projects} detailed ({proj_detail_pts}/6)."
    )

    # ------------------------------------------------------------------
    # 3. Education (10 pts: 4 degree + 3 branch alignment + 3 details)
    # ------------------------------------------------------------------
    full_text_low = "\n".join(resume_lines).lower()
    if education:
        edu_degree_pts = 4
        edu_blob = " ".join(
            [
                f"{e.degree} {e.institution or ''} {e.evidence_line}"
                for e in education
            ]
        ).lower()
        branch_blob = f"{student_branch} {edu_blob}".lower()
        target_branches = [b.lower() for b in role.get("branches", [])]
        if any(tb in branch_blob for tb in target_branches):
            edu_branch_pts = 3
        elif student_branch.strip():
            edu_branch_pts = 2
        else:
            edu_branch_pts = 1

        has_year = any(e.year for e in education) or bool(re.search(r"\b20\d{2}\b", full_text_low))
        has_score = any(e.score for e in education) or any(
            tok in full_text_low for tok in ["cgpa", "gpa", "percentage", "%", "coursework"]
        )
        edu_detail_pts = (2 if has_year else 0) + (1 if has_score else 0)
    else:
        edu_degree_pts = 0
        edu_branch_pts = 0
        edu_detail_pts = 0
    education_score = min(10, edu_degree_pts + edu_branch_pts + edu_detail_pts)
    notes.append(
        f"Education: {len(education)} entry/entries verified ({education_score}/10)."
    )

    # ------------------------------------------------------------------
    # 4. Measurable results & clarity (15 pts: 7 metrics + 4 verbs + 4 structure)
    # ------------------------------------------------------------------
    metric_hits = 0
    for line in resume_lines:
        if any(re.search(pat, line, flags=re.IGNORECASE) for pat in METRIC_PATTERNS):
            metric_hits += 1
    if metric_hits == 0:
        metrics_pts = 0
    elif metric_hits == 1:
        metrics_pts = 4
    else:
        metrics_pts = 7

    words = set(re.findall(r"[a-z]+", full_text_low))
    verb_hits = len(words & ACTION_VERBS)
    if verb_hits == 0:
        verb_pts = 0
    elif verb_hits < 3:
        verb_pts = 2
    else:
        verb_pts = 4

    has_email = bool(re.search(r"\S+@\S+\.\S+", full_text_low))
    has_link = any(tok in full_text_low for tok in ["github.com", "linkedin.com", "portfolio", "http"])
    has_sections = sum(
        1
        for sec in ["education", "skills", "projects", "internship", "training", "experience", "lab"]
        if sec in full_text_low
    ) >= 2
    clarity_concise = 6 <= len(resume_lines) <= 90
    structure_pts = (1 if has_email else 0) + (1 if has_link else 0) + (1 if has_sections else 0) + (1 if clarity_concise else 0)

    results_and_clarity = min(15, metrics_pts + verb_pts + structure_pts)
    notes.append(
        f"Results & clarity: {metric_hits} metric line(s) ({metrics_pts}/7), "
        f"{verb_hits} action verbs ({verb_pts}/4), structure ({structure_pts}/4)."
    )

    total = role_skill_match + projects_score + education_score + results_and_clarity
    return ScoreBreakdown(
        role_skill_match=role_skill_match,
        projects=projects_score,
        education=education_score,
        results_and_clarity=results_and_clarity,
        total=min(100, total),
        notes=notes,
    )
