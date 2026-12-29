"""Multi-domain role comparison, career recommendations, grounded suggestions & follow-ups."""

from __future__ import annotations

import re
from typing import Any

from app.schemas import (
    CareerRecommendation,
    LicenseRequirement,
    SuggestionDetail,
    VerifiedEducation,
    VerifiedProject,
    VerifiedSkill,
)
from app.services.verifier import load_catalog, load_roles_catalog


def list_role_names() -> list[str]:
    return [r["name"] for r in load_roles_catalog()]


def get_catalog_streams() -> list[dict[str, Any]]:
    """Return full Stream -> Course -> Years -> Roles hierarchy for dependent dropdowns."""
    return load_catalog().get("streams", [])


def list_roles_summary() -> list[dict[str, Any]]:
    return [
        {
            "name": r["name"],
            "domain": r.get("domain", "general"),
            "requires_coding": bool(r.get("requires_coding", False)),
            "description": r["description"],
            "core_skills": r["core_skills"],
            "nice_to_have_skills": r.get("nice_to_have_skills", []),
            "license_requirements": r.get("license_requirements", []),
        }
        for r in load_roles_catalog()
    ]


def _build_custom_role(custom_name: str, stream: str = "", course: str = "") -> dict[str, Any]:
    """Build a clean domain-neutral rubric for free-text 'Other role' inputs."""
    stream_low = (stream or "").lower()
    if "pharmacy" in stream_low:
        core = ["Domain Knowledge", "Documentation", "Regulatory Compliance", "Communication", "Practical Training", "Attention to Detail"]
        nice = ["MS Excel", "Presentation Skills", "Quality Standards", "Teamwork"]
        domain = "pharmacy"
        coding = False
        keywords = ["pharmacy", "hospital", "clinical", "lab", "training", "internship", "drug", "patient", "project"]
    elif "degree" in stream_low:
        core = ["Domain Knowledge", "Communication", "MS Excel", "Documentation", "Problem Solving", "Teamwork"]
        nice = ["Presentation Skills", "Research", "Time Management", "Reporting"]
        domain = "degree"
        coding = False
        keywords = ["internship", "training", "project", "report", "event", "volunteer", "research", "lab", "analysis"]
    else:
        core = ["Domain Fundamentals", "Problem Solving", "Documentation", "Tools & Lab Skills", "Communication", "Project Execution"]
        nice = ["MS Excel", "Teamwork", "Safety / Quality Standards", "Presentation Skills"]
        domain = "engineering" if "engineering" in stream_low else "general"
        coding = False
        keywords = ["project", "internship", "training", "lab", "design", "analysis", "workshop", "system"]

    return {
        "name": custom_name.strip(),
        "domain": domain,
        "requires_coding": coding,
        "description": f"Custom target role ({custom_name.strip()}) tailored to {course or stream or 'your background'}.",
        "core_skills": core,
        "nice_to_have_skills": nice,
        "project_keywords": keywords,
        "branches": [b.lower() for b in [course, stream] if b],
        "aliases": {"excel": "MS Excel"},
        "license_requirements": [
            {
                "name": "Check role-specific license or exam criteria",
                "required": False,
                "note": "Custom role — please verify any required licenses, registrations, or exams with the official body.",
            }
        ],
        "default_topics": [
            {"skill": core[0], "topic": f"Core fundamentals of {custom_name.strip()}", "milestone": f"Summarize the top 5 day-to-day responsibilities and entry-level expectations for {custom_name.strip()}."},
            {"skill": core[1], "topic": f"Practical skills & tools for {custom_name.strip()}", "milestone": "Complete 1 small practical assignment or case study relevant to this role."},
            {"skill": core[2], "topic": "Documentation, quality & accuracy habits", "milestone": "Prepare 1 clean work sample or report following industry format."},
            {"skill": core[3], "topic": "Portfolio / training evidence & resume polish", "milestone": "Rewrite 2 resume bullets with measurable outcomes and tool names."},
        ],
    }


def get_role(
    target_role: str,
    stream: str = "",
    course: str = "",
) -> dict[str, Any]:
    """Resolve a target role by exact/fuzzy match, or build a clean custom rubric for 'Other role'."""
    roles = load_roles_catalog()
    query = (target_role or "").strip()
    q_low = query.lower()
    if not q_low:
        return roles[0]

    for role in roles:
        if role["name"].lower() == q_low:
            return role
    for role in roles:
        rn = role["name"].lower()
        if q_low in rn or rn in q_low:
            return role
    # Common short-hand matches
    shorthand = {
        "qa": "Quality Assurance (QA)",
        "qc": "Quality Control (QC)",
        "production": "Pharmaceutical Production" if "pharm" in (stream or "").lower() else "Production Engineer",
        "full stack": "Full-Stack Developer",
        "frontend": "Frontend Developer",
        "backend": "Backend Developer",
        "ml": "Machine Learning Engineer",
        "devops": "DevOps Engineer",
        "cybersecurity": "Cybersecurity Analyst",
        "embedded": "Embedded Systems Engineer",
        "vlsi": "VLSI Engineer",
        "iot": "IoT Engineer",
        "plc": "PLC / SCADA Engineer",
        "scada": "PLC / SCADA Engineer",
        "cad": "CAD Design Engineer",
        "structural": "Structural Design Engineer",
        "hr": "HR Executive",
        "marketing": "Marketing Executive",
        "sales": "Sales Executive",
        "operations": "Operations Executive",
        "banking": "Banking Associate",
    }
    if q_low in shorthand:
        target = shorthand[q_low].lower()
        for role in roles:
            if role["name"].lower() == target:
                return role

    # Truly custom "Other role": do NOT silently swap to Frontend Developer!
    return _build_custom_role(query, stream=stream, course=course)


def get_license_requirements(role: dict[str, Any]) -> list[LicenseRequirement]:
    raw_items = role.get("license_requirements") or []
    result: list[LicenseRequirement] = []
    for item in raw_items:
        note = str(item.get("note", "")).strip()
        if "official body" not in note.lower():
            note = f"{note} Verify with the official body.".strip()
        result.append(
            LicenseRequirement(
                name=str(item.get("name", "")).strip(),
                required=bool(item.get("required", False)),
                note=note,
            )
        )
    return result


def compare_with_target_role(
    verified_skills: list[VerifiedSkill],
    role: dict[str, Any],
) -> tuple[list[str], list[str]]:
    """Return (matched_skills, missing_skills) specific to the target role."""
    skill_set = {s.skill.lower() for s in verified_skills}
    expected = list(dict.fromkeys(role["core_skills"] + role.get("nice_to_have_skills", [])))
    matched = [s for s in expected if s.lower() in skill_set]
    missing = [s for s in expected if s.lower() not in skill_set]
    return matched, missing


def _project_has_metrics(project: VerifiedProject) -> bool:
    if project.metrics:
        return True
    blob = f"{project.description} {project.evidence_line}"
    return bool(
        re.search(
            r"\b\d+(?:\.\d+)?\s*(?:%|users?|students?|patients?|prescriptions?|samples?|batches?|clients?|classmates?|ms|seconds?|days?|weeks?|months?|hours?|x\b|\+)",
            blob,
            re.IGNORECASE,
        )
    )


def build_grounded_suggestions(
    *,
    projects: list[VerifiedProject],
    education: list[VerifiedEducation],
    missing_skills: list[str],
    role: dict[str, Any],
    resume_lines: list[str],
) -> list[SuggestionDetail]:
    """Generate suggestions where EVERY item points to a resume line or missing skill."""
    suggestions: list[SuggestionDetail] = []
    core_missing = [s for s in role["core_skills"] if s in missing_skills]
    nice_missing = [s for s in role.get("nice_to_have_skills", []) if s in missing_skills]

    # 1. Anchor project / internship / training / lab suggestions directly to verified resume lines
    for proj in projects:
        if not _project_has_metrics(proj):
            suggestions.append(
                SuggestionDetail(
                    text=(
                        f"Add a measurable outcome to '{proj.title}' "
                        "(e.g., duration, samples/patients/users handled, accuracy, or key deliverable)."
                    ),
                    anchor_type="resume_line",
                    anchor_value=proj.evidence_line,
                )
            )
        if not proj.technologies:
            suggestions.append(
                SuggestionDetail(
                    text=f"List the exact tools, instruments, software, or methods used in '{proj.title}'.",
                    anchor_type="resume_line",
                    anchor_value=proj.evidence_line,
                )
            )

    if not projects and resume_lines:
        suggestions.append(
            SuggestionDetail(
                text=(
                    f"Add 1–2 relevant {role['name']} internships, trainings, lab practicals, "
                    "or academic projects with tools used and measurable results."
                ),
                anchor_type="resume_line",
                anchor_value=resume_lines[0],
            )
        )

    # 2. Anchor skill suggestions directly to missing role skills
    for skill in core_missing[:4]:
        suggestions.append(
            SuggestionDetail(
                text=f"Add evidence for core skill '{skill}' through training, lab work, coursework, or a practical sample.",
                anchor_type="missing_skill",
                anchor_value=skill,
            )
        )
    for skill in nice_missing[:2]:
        suggestions.append(
            SuggestionDetail(
                text=f"Consider building '{skill}' to strengthen your profile for {role['name']} roles.",
                anchor_type="missing_skill",
                anchor_value=skill,
            )
        )

    # 3. Education clarity if missing year/CGPA
    for edu in education:
        if not edu.year and not edu.score:
            suggestions.append(
                SuggestionDetail(
                    text="Add graduation year and percentage/CGPA to complete your education section.",
                    anchor_type="resume_line",
                    anchor_value=edu.evidence_line,
                )
            )
            break

    return suggestions[:8]


def build_follow_up_questions(
    *,
    projects: list[VerifiedProject],
    missing_skills: list[str],
    role: dict[str, Any],
    llm_questions: list[str] | None = None,
    resume_lines: list[str] | None = None,
) -> list[str]:
    """Identify gaps where the resume does not say enough and ask clarifying questions."""
    questions: list[str] = []
    seen: set[str] = set()

    def _add(q: str) -> None:
        cleaned = (q or "").strip()
        if cleaned and cleaned.lower() not in seen:
            seen.add(cleaned.lower())
            questions.append(cleaned)

    for q in (llm_questions or []):
        _add(q)

    for proj in projects:
        if not _project_has_metrics(proj):
            _add(
                f"For '{proj.title}', what measurable outcome or scope did you achieve (duration, volume handled, or result)?"
            )
        if any(tok in proj.description.lower() for tok in ["team", "group", "college", "department"]):
            _add(f"In '{proj.title}', which specific tasks did you handle personally?")

    full_text_low = "\n".join(resume_lines or []).lower()
    if role.get("requires_coding") and "Git" in missing_skills and "github.com" in full_text_low:
        _add(
            "You linked a GitHub profile, but Git isn't listed as a skill — are you comfortable with branches, PRs, and commits?"
        )

    core_missing = [s for s in role["core_skills"] if s in missing_skills]
    if core_missing:
        _add(
            f"Have you practiced {core_missing[0]} during labs, training, or coursework even if it isn't listed on your resume yet?"
        )

    return questions[:5]


def generate_career_recommendations(
    *,
    verified_skills: list[VerifiedSkill],
    branch: str = "",
    year: str = "",
    target_role: str = "",
    stream: str = "",
    quiz_weak_skills: list[str] | None = None,
    quiz_strong_skills: list[str] | None = None,
) -> list[CareerRecommendation]:
    """Rank careers grounded strictly in verified skills, stream/branch, year, and optional quiz data."""
    skill_set = {s.skill.lower() for s in verified_skills}
    strong_set = {s.lower() for s in (quiz_strong_skills or [])}
    weak_set = {s.lower() for s in (quiz_weak_skills or [])}
    branch_low = f"{stream} {branch}".lower()
    stream_low = (stream or "").lower()

    recs: list[CareerRecommendation] = []
    for role in load_roles_catalog():
        role_domain = role.get("domain", "").lower()
        # Keep recommendations relevant to the student's domain when a stream is selected.
        if stream_low == "pharmacy" and role_domain != "pharmacy":
            continue
        if stream_low == "engineering" and role_domain != "engineering":
            continue

        core = role["core_skills"]
        nice = role.get("nice_to_have_skills", [])
        all_skills = list(dict.fromkeys(core + nice))
        matched = [s for s in all_skills if s.lower() in skill_set]
        missing = [s for s in all_skills if s.lower() not in skill_set]

        matched_core = [s for s in core if s.lower() in skill_set]
        matched_nice = [s for s in nice if s.lower() in skill_set]
        branch_bonus = 10 if any(b in branch_low for b in role.get("branches", [])) else 0
        score = round(
            70 * (len(matched_core) / len(core) if core else 0)
            + 20 * (len(matched_nice) / len(nice) if nice else 0)
            + branch_bonus
        )
        if role["name"].lower() == target_role.lower():
            score = min(100, score + len(strong_set & {s.lower() for s in all_skills}) * 2)
            score = max(0, score - len(weak_set & {s.lower() for s in core}) * 2)

        reason_parts: list[str] = []
        if matched:
            reason_parts.append(f"Verified resume skills match: {', '.join(matched[:4])}.")
        else:
            reason_parts.append("Good entry-level path matching your academic stream.")
        if branch and branch_bonus > 0:
            reason_parts.append(f"Strong fit for {branch}.")
        if role["name"].lower() == target_role.lower():
            reason_parts.append("Matches your selected target role.")
        if missing:
            reason_parts.append(f"Build next: {', '.join(missing[:2])}.")
        if year:
            reason_parts.append(f"Suitable goal for {year}.")

        recs.append(
            CareerRecommendation(
                role=role["name"],
                fit_score=min(100, max(0, score)),
                matched_skills=matched,
                missing_skills=missing,
                reason=" ".join(reason_parts),
            )
        )

    recs.sort(key=lambda r: (r.fit_score, len(r.matched_skills)), reverse=True)
    return recs[:4]
