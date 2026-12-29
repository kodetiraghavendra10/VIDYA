"""Evidence-line verification and anti-hallucination guardrails.

Every extracted skill, project, and education item MUST be backed by an exact
line present in the parsed resume text. Unverified items are dropped and logged.
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.schemas import VerifiedEducation, VerifiedProject, VerifiedSkill

ROLES_PATH = Path(__file__).resolve().parents[1] / "data" / "roles.json"


@lru_cache
def load_catalog() -> dict[str, Any]:
    return json.loads(ROLES_PATH.read_text(encoding="utf-8"))


@lru_cache
def load_roles_catalog() -> list[dict[str, Any]]:
    return load_catalog()["roles"]


def _norm(text: str) -> str:
    """Normalize whitespace, leading bullets, and case for faithful line matching."""
    cleaned = re.sub(r"^\s*[-*•]+\s*", "", text or "")
    cleaned = re.sub(r"\s+", " ", cleaned).strip().lower()
    return cleaned


def _name_tokens(name: str) -> list[str]:
    """Extract lowercase alpha name tokens ignoring initials and tiny words."""
    tokens = re.findall(r"[a-zA-Z]+", name or "")
    meaningful = [t.lower() for t in tokens if len(t) >= 3]
    if meaningful:
        return meaningful
    return [t.lower() for t in tokens if len(t) >= 2]


def verify_resume_belongs_to_user(expected_name: str, resume_lines: list[str]) -> bool:
    """Verify that the uploaded CV belongs to the expected person.

    Prevents analyzing another person's resume. Matches case-insensitively across
    the top header lines (first 12 lines) with full-resume fallback:
    - Exact normalized full-name substring match, OR
    - At least 2 meaningful name tokens present (or all tokens if name has only 1).
    """
    tokens = _name_tokens(expected_name)
    if not tokens:
        return False

    header_text = " ".join(resume_lines[:12]).lower()
    header_norm = re.sub(r"[^a-z0-9]+", " ", header_text).strip()
    expected_norm = re.sub(r"[^a-z0-9]+", " ", expected_name.lower()).strip()

    if expected_norm and re.search(rf"(?<![a-z0-9]){re.escape(expected_norm)}(?![a-z0-9])", header_norm):
        return True

    header_words = set(re.findall(r"[a-z]+", header_text))
    required = 1 if len(tokens) == 1 else min(2, len(tokens))
    header_hits = sum(1 for tok in tokens if tok in header_words)
    if header_hits >= required:
        return True

    # Fallback check against the full resume text in case the CV puts name lower down
    # (e.g., declaration line or contact footer on multi-column PDFs).
    full_text = " ".join(resume_lines).lower()
    full_norm = re.sub(r"[^a-z0-9]+", " ", full_text).strip()
    if expected_norm and re.search(rf"(?<![a-z0-9]){re.escape(expected_norm)}(?![a-z0-9])", full_norm):
        return True
    full_words = set(re.findall(r"[a-z]+", full_text))
    if len(tokens) == 1:
        return tokens[0] in full_words
    return sum(1 for tok in tokens if tok in full_words) >= len(tokens)


def _build_global_alias_map() -> dict[str, str]:
    """Map lowercased skill names and aliases across all roles to canonical names."""
    alias_map: dict[str, str] = {}
    for role in load_roles_catalog():
        for skill in role["core_skills"] + role["nice_to_have_skills"]:
            alias_map[skill.lower()] = skill
        for alias, canonical in role.get("aliases", {}).items():
            alias_map[alias.lower()] = canonical
    return alias_map


def canonicalize_skill(raw_skill: str, role_aliases: dict[str, str] | None = None) -> str:
    cleaned = re.sub(r"\s+", " ", (raw_skill or "")).strip()
    low = cleaned.lower()
    if role_aliases:
        for alias, canonical in role_aliases.items():
            if low == alias.lower():
                return canonical
    global_map = _build_global_alias_map()
    if low in global_map:
        return global_map[low]
    return cleaned


def _find_matching_line(evidence: str, resume_lines: list[str]) -> str | None:
    """Return the original resume line matching evidence, or None if fabricated."""
    target = _norm(evidence)
    if len(target) < 3:
        return None
    for line in resume_lines:
        nline = _norm(line)
        if target == nline or target in nline:
            return line
    return None


def _term_in_text(term: str, text: str) -> bool:
    """Check whether term appears as a standalone token/phrase (safe for C++, C#, Node.js)."""
    t = term.strip().lower()
    if not t:
        return False
    escaped = re.escape(t)
    # Require non-alphanumeric boundaries so "js" doesn't match "json" or "git" match "digital".
    pattern = rf"(?<![a-z0-9]){escaped}(?![a-z0-9])"
    return re.search(pattern, text.lower()) is not None


def _skill_supported_by_line(
    raw_skill: str,
    canonical: str,
    line: str,
    role_aliases: dict[str, str],
) -> bool:
    """Ensure the claimed skill (or a matching alias) actually appears on evidence_line."""
    candidates = {raw_skill.lower(), canonical.lower()}
    for alias, target in role_aliases.items():
        if target.lower() == canonical.lower():
            candidates.add(alias.lower())
    for alias, target in _build_global_alias_map().items():
        if target.lower() == canonical.lower():
            candidates.add(alias.lower())
    return any(_term_in_text(cand, line) for cand in candidates)


def scan_explicit_skills_from_lines(
    resume_lines: list[str],
    role_aliases: dict[str, str] | None = None,
) -> list[VerifiedSkill]:
    """Deterministically find known role skills explicitly written on resume lines."""
    global_map = _build_global_alias_map()
    merged: dict[str, str] = dict(global_map)
    if role_aliases:
        for k, v in role_aliases.items():
            merged[k.lower()] = v

    # Longer phrases first so "Responsive Web Design" matches cleanly before shorter parts.
    sorted_terms = sorted(merged.items(), key=lambda kv: len(kv[0]), reverse=True)
    found: dict[str, VerifiedSkill] = {}

    for line in resume_lines:
        # Skip email/URL metadata lines to avoid matching "github" purely from a URL
        # when checking skill claims, EXCEPT keep Git only if written in non-URL context
        # or explicit "GitHub:" / "Git" mention.
        non_url_line = re.sub(r"https?://\S+|www\.\S+|\S+@\S+|\bgithub\.com/\S+|\blinkedin\.com/\S+", " ", line, flags=re.IGNORECASE)
        for term, canonical in sorted_terms:
            if canonical.lower() in found:
                continue
            if term == "github" and "github:" in line.lower() and not _term_in_text("git", non_url_line):
                continue
            if _term_in_text(term, non_url_line):
                found[canonical.lower()] = VerifiedSkill(skill=canonical, evidence_line=line)
    return list(found.values())


def verify_extraction(
    raw_extraction: dict[str, Any],
    resume_lines: list[str],
    role_aliases: dict[str, str] | None = None,
) -> tuple[
    list[VerifiedSkill],
    list[VerifiedProject],
    list[VerifiedEducation],
    list[str],
]:
    """Verify LLM-extracted items verbatim against resume_lines.

    Returns (verified_skills, verified_projects, verified_education, unverified_claims).
    """
    aliases = role_aliases or {}
    unverified: list[str] = []
    skills_by_key: dict[str, VerifiedSkill] = {}

    # 1. Verify LLM-extracted skills
    for item in raw_extraction.get("skills", []) or []:
        if not isinstance(item, dict):
            continue
        raw_skill = str(item.get("skill", "")).strip()
        evidence = str(item.get("evidence_line", "")).strip()
        if not raw_skill:
            continue
        matched_line = _find_matching_line(evidence, resume_lines)
        if not matched_line:
            unverified.append(f"Dropped skill '{raw_skill}': evidence line not found in resume.")
            continue
        canonical = canonicalize_skill(raw_skill, aliases)
        non_url_line = re.sub(
            r"https?://\S+|www\.\S+|\S+@\S+|\bgithub\.com/\S+|\blinkedin\.com/\S+",
            " ",
            matched_line,
            flags=re.IGNORECASE,
        )
        if not _skill_supported_by_line(raw_skill, canonical, non_url_line, aliases):
            unverified.append(
                f"Dropped skill '{raw_skill}': not explicitly present in cited line '{matched_line}'."
            )
            continue
        key = canonical.lower()
        if key not in skills_by_key:
            skills_by_key[key] = VerifiedSkill(skill=canonical, evidence_line=matched_line)

    # 2. Supplement deterministically with catalog skills literally present in lines
    for scanned in scan_explicit_skills_from_lines(resume_lines, aliases):
        key = scanned.skill.lower()
        if key not in skills_by_key:
            skills_by_key[key] = scanned

    # 3. Verify projects
    verified_projects: list[VerifiedProject] = []
    seen_titles: set[str] = set()
    for item in raw_extraction.get("projects", []) or []:
        if not isinstance(item, dict):
            continue
        title = str(item.get("title", "")).strip()
        evidence = str(item.get("evidence_line", "")).strip()
        description = str(item.get("description", "")).strip()
        if not title:
            continue
        matched_line = _find_matching_line(evidence, resume_lines)
        if not matched_line:
            unverified.append(f"Dropped project '{title}': evidence line not found in resume.")
            continue
        if title.lower() in seen_titles:
            continue
        seen_titles.add(title.lower())
        raw_techs = item.get("technologies") or []
        verified_techs: list[str] = []
        full_text = "\n".join(resume_lines)
        for tech in raw_techs:
            tech_str = str(tech).strip()
            if tech_str and _term_in_text(tech_str, full_text):
                verified_techs.append(canonicalize_skill(tech_str, aliases))
        metrics_val = item.get("metrics")
        metrics_str = str(metrics_val).strip() if metrics_val else None
        if metrics_str and _norm(metrics_str) not in _norm(full_text):
            metrics_str = None
        verified_projects.append(
            VerifiedProject(
                title=title,
                description=description or matched_line,
                technologies=verified_techs,
                metrics=metrics_str,
                evidence_line=matched_line,
            )
        )

    # 4. Verify education
    verified_education: list[VerifiedEducation] = []
    for item in raw_extraction.get("education", []) or []:
        if not isinstance(item, dict):
            continue
        degree = str(item.get("degree", "")).strip()
        evidence = str(item.get("evidence_line", "")).strip()
        if not degree:
            continue
        matched_line = _find_matching_line(evidence, resume_lines)
        if not matched_line:
            unverified.append(f"Dropped education '{degree}': evidence line not found in resume.")
            continue
        full_text_low = _norm("\n".join(resume_lines))
        inst = str(item.get("institution")).strip() if item.get("institution") else None
        year = str(item.get("year")).strip() if item.get("year") else None
        score = str(item.get("score")).strip() if item.get("score") else None
        if inst and _norm(inst) not in full_text_low:
            inst = None
        if year and _norm(year) not in full_text_low:
            year = None
        if score and _norm(score) not in full_text_low:
            score = None
        verified_education.append(
            VerifiedEducation(
                degree=degree,
                institution=inst,
                year=year,
                score=score,
                evidence_line=matched_line,
            )
        )

    return list(skills_by_key.values()), verified_projects, verified_education, unverified
