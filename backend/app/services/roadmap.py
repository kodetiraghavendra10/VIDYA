"""Week-by-week learning roadmap generation and validation."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from app.services.llm import LLMError, generate_json


class GeneratedWeek(BaseModel):
    week: int = Field(..., ge=1, le=12)
    topic: str = Field(..., min_length=3, max_length=255)
    milestone: str = Field(..., min_length=5, max_length=500)
    resources: list[str] = Field(default_factory=list)


def generate_roadmap_weeks(
    *,
    student_name: str,
    branch: str,
    year: str,
    role: dict[str, Any],
    matched_skills: list[str],
    missing_skills: list[str],
    quiz_weak_skills: list[str],
    weeks: int = 6,
) -> list[GeneratedWeek]:
    """Generate a personalized week-by-week roadmap grounded in verified gaps and quiz results."""
    coding_note = (
        ""
        if role.get("requires_coding", False)
        else (
            f"STRICT DOMAIN RULE: '{role['name']}' is a NON-CODING role ({role.get('domain', 'general')}). "
            "Do NOT suggest coding projects, GitHub, React, or software engineering tasks unless directly needed. "
            "Recommend domain-appropriate free resources (e.g., official regulatory guides like PCI/IPC/CDSCO/BIS/ICAI, "
            "NPTEL, Coursera audit, PubMed, AAPC guides, Microsoft Excel docs, HubSpot Academy)."
        )
    )
    system_instruction = (
        "You are VidyaGuide's curriculum planner for college students across Pharmacy, "
        "Engineering, and Degree programs. "
        "Create an achievable, practical week-by-week learning plan tailored specifically "
        "to the student's target role, missing resume skills, and weak quiz skills. "
        f"{coding_note} "
        "Do NOT assume the student already has skills that are in missing_skills. "
        "Each week must include one concrete deliverable milestone and 2 concise free learning resource ideas. "
        "Return ONLY valid JSON."
    )
    user_prompt = f"""Build a {weeks}-week learning roadmap for:
- Student: {student_name} ({branch}, {year})
- Target role: {role['name']}
- Verified matched skills: {matched_skills}
- Missing role skills (prioritize core gaps): {missing_skills}
- Weak skills from skill quiz (reinforce early): {quiz_weak_skills}

Return JSON with this exact shape:
{{
  "weeks": [
    {{
      "week": 1,
      "topic": "Short clear topic title",
      "milestone": "Concrete measurable deliverable the student completes this week",
      "resources": ["Resource name 1", "Resource name 2"]
    }}
  ]
}}"""

    try:
        raw = generate_json(
            system_instruction=system_instruction,
            user_prompt=user_prompt,
            temperature=0.25,
            max_output_tokens=2500,
        )
    except LLMError as exc:
        if exc.status_code in {429, 503, 504}:
            return _fallback_roadmap_weeks(role, missing_skills, quiz_weak_skills, weeks)
        raise

    raw_weeks = raw.get("weeks") or []
    validated: list[GeneratedWeek] = []
    for idx, item in enumerate(raw_weeks, start=1):
        if not isinstance(item, dict):
            continue
        resources = [str(r).strip() for r in (item.get("resources") or []) if str(r).strip()][:3]
        try:
            validated.append(
                GeneratedWeek(
                    week=idx,
                    topic=str(item.get("topic", "")).strip(),
                    milestone=str(item.get("milestone", "")).strip(),
                    resources=resources,
                )
            )
        except Exception:
            continue

    if not validated:
        fallback = _fallback_roadmap_weeks(role, missing_skills, quiz_weak_skills, weeks)
        if fallback:
            return fallback
        raise LLMError(
            "Gemini did not return a valid roadmap plan. Please try again.",
            status_code=502,
        )
    return validated[:weeks]


def _fallback_roadmap_weeks(
    role: dict[str, Any],
    missing_skills: list[str],
    quiz_weak_skills: list[str],
    weeks: int,
) -> list[GeneratedWeek]:
    """Deterministic role roadmap used only during temporary Gemini 503/429 outages."""
    topics = role.get("default_topics", [])
    priority = {s.lower() for s in (quiz_weak_skills + missing_skills)}
    prioritized = [t for t in topics if t["skill"].lower() in priority]
    remaining = [t for t in topics if t["skill"].lower() not in priority]
    ordered = (prioritized + remaining)[:weeks]
    return [
        GeneratedWeek(
            week=idx,
            topic=item["topic"],
            milestone=item["milestone"],
            resources=["roadmap.sh", "Official documentation"],
        )
        for idx, item in enumerate(ordered, start=1)
    ]
