"""Domain-accurate Mock Interview Mode service.

Strictly follows the selected role (no coding questions for Pharmacy / non-coding roles).
Evaluates student answers with constructive feedback and sample answers.
Includes a clean fallback for transient Gemini 503/429 spikes.
"""

from __future__ import annotations

import json
import random
from typing import Any

from app.schemas import InterviewEvaluateResponse, InterviewQuestionResponse
from app.services.llm import LLMError, generate_json


_FALLBACK_INTERVIEW_BY_DOMAIN: dict[str, list[dict[str, str]]] = {
    "pharmacy": [
        {
            "question": "Walk me through how you would verify a prescription safely before dispensing it to a patient.",
            "question_type": "scenario",
            "tip": "Mention the core verification checks (patient, drug, dose, route, frequency, interactions, expiry).",
        },
        {
            "question": "Explain ALCOA+ data integrity principles and give one example from lab or batch documentation.",
            "question_type": "domain",
            "tip": "Cover Attributable, Legible, Contemporaneous, Original, Accurate — plus single-line error correction.",
        },
        {
            "question": "What are the four minimum criteria required for a valid Individual Case Safety Report (ICSR) in pharmacovigilance?",
            "question_type": "domain",
            "tip": "State patient, reporter, suspect drug, and adverse event clearly.",
        },
        {
            "question": "A patient wants to stop an antibiotic course early because they feel better. How would you counsel them?",
            "question_type": "scenario",
            "tip": "Use empathetic, simple language emphasizing resistance and completing the prescribed duration.",
        },
    ],
    "engineering": [
        {
            "question": "Walk me through one academic project, lab practical, or training experience on your resume. What problem did it solve and what was your role?",
            "question_type": "behavioral",
            "tip": "Use Problem → Action → Tool/Method → Measurable Result.",
        },
        {
            "question": "How do you debug or isolate a fault when a system, circuit, design, or process does not behave as expected?",
            "question_type": "scenario",
            "tip": "Describe a systematic checklist: reproduce, measure inputs/outputs, check specs, isolate the root cause.",
        },
        {
            "question": "Which quality or safety check do you consider non-negotiable in your target engineering role, and why?",
            "question_type": "domain",
            "tip": "Tie your answer to a real standard, testing step, or tolerance check.",
        },
    ],
    "degree": [
        {
            "question": "Walk me through one coursework project, internship, or college responsibility you handled and what measurable outcome you achieved.",
            "question_type": "behavioral",
            "tip": "Be concrete about what you owned personally and any numbers or deliverables.",
        },
        {
            "question": "How do you double-check your work for accuracy when handling tight deadlines, reports, or client details?",
            "question_type": "scenario",
            "tip": "Mention checklists, reconciliation, peer review, or structured templates.",
        },
        {
            "question": "What made you choose this target role, and which skill are you actively improving right now?",
            "question_type": "domain",
            "tip": "Connect your degree strengths directly to the role's daily responsibilities.",
        },
    ],
}


def generate_interview_question(
    *,
    role: dict[str, Any],
    student_name: str,
    branch: str,
    year: str,
    matched_skills: list[str],
    missing_skills: list[str],
    round_number: int = 1,
    previous_questions: list[str] | None = None,
) -> InterviewQuestionResponse:
    """Generate 1 domain-accurate mock interview question."""
    domain = role.get("domain", "degree")
    requires_coding = bool(role.get("requires_coding", False))
    pool = role["core_skills"] + role.get("nice_to_have_skills", [])
    focus_skill = pool[(round_number - 1) % len(pool)] if pool else role["name"]

    coding_rule = (
        "You may include practical technical or coding design questions where relevant."
        if requires_coding
        else (
            f"STRICT RULE: '{role['name']}' is a NON-CODING role ({domain}). "
            "Do NOT ask coding, programming, algorithm, or software-engineering questions."
        )
    )
    avoid = ""
    if previous_questions:
        avoid = "Do NOT repeat or paraphrase these already-asked questions:\n" + "\n".join(
            f"- {q}" for q in previous_questions[-10:]
        )

    system_instruction = (
        "You are VidyaGuide's friendly, realistic mock interviewer for college students. "
        f"{coding_rule} Return ONLY valid JSON."
    )
    user_prompt = f"""Ask interview question #{round_number} for:
- Candidate: {student_name} ({branch}, {year})
- Target role: {role['name']} (domain: {domain})
- Focus skill: {focus_skill}
- Matched resume skills: {matched_skills}
- Missing skills: {missing_skills}
{avoid}

Return JSON with this exact shape:
{{
  "question": "Clear, realistic single interview question",
  "question_type": "domain",
  "tip": "One short sentence coaching the student on what a strong answer includes"
}}
question_type must be one of: "domain", "scenario", "behavioral"."""

    try:
        raw = generate_json(
            system_instruction=system_instruction,
            user_prompt=user_prompt,
            temperature=0.6,
            max_output_tokens=600,
        )
        question = str(raw.get("question", "")).strip()
        if question:
            return InterviewQuestionResponse(
                target_role=role["name"],
                domain=domain,
                requires_coding=requires_coding,
                question=question,
                focus_skill=focus_skill,
                question_type=str(raw.get("question_type", "domain")).strip() or "domain",
                tip=str(raw.get("tip", "")).strip(),
            )
    except LLMError as exc:
        if exc.status_code not in {429, 503, 504}:
            raise

    bank = _FALLBACK_INTERVIEW_BY_DOMAIN.get(domain, _FALLBACK_INTERVIEW_BY_DOMAIN["degree"])
    prev_low = {q.strip().lower() for q in (previous_questions or [])}
    fresh = [item for item in bank if item["question"].strip().lower() not in prev_low]
    picked = random.choice(fresh or bank)
    return InterviewQuestionResponse(
        target_role=role["name"],
        domain=domain,
        requires_coding=requires_coding,
        question=picked["question"],
        focus_skill=focus_skill,
        question_type=picked["question_type"],
        tip=picked["tip"],
    )


def evaluate_interview_answer(
    *,
    role: dict[str, Any],
    question: str,
    focus_skill: str,
    answer: str,
) -> InterviewEvaluateResponse:
    """Evaluate a student's mock interview answer cleanly out of 10."""
    domain = role.get("domain", "degree")
    requires_coding = bool(role.get("requires_coding", False))
    coding_note = (
        ""
        if requires_coding
        else "This is a NON-CODING role — evaluate based on domain accuracy, clarity, and professionalism, NOT coding."
    )
    system_instruction = (
        "You are VidyaGuide's supportive interview coach evaluating a college student's answer. "
        f"{coding_note} Be fair, specific, and practical. Return ONLY valid JSON."
    )
    user_prompt = f"""Target role: {role['name']} ({domain})
Focus skill: {focus_skill}
Question: {question}
Student answer: {answer}

Return JSON with this exact shape:
{{
  "score_out_of_10": 7,
  "strengths": ["specific strength 1", "specific strength 2"],
  "improvements": ["actionable improvement 1", "actionable improvement 2"],
  "sample_answer": "A concise 3-4 sentence strong model answer appropriate for a student."
}}"""

    try:
        raw = generate_json(
            system_instruction=system_instruction,
            user_prompt=user_prompt,
            temperature=0.3,
            max_output_tokens=900,
        )
        score = max(0, min(10, int(raw.get("score_out_of_10", 6))))
        return InterviewEvaluateResponse(
            score_out_of_10=score,
            strengths=[str(s).strip() for s in (raw.get("strengths") or []) if str(s).strip()][:3],
            improvements=[str(s).strip() for s in (raw.get("improvements") or []) if str(s).strip()][:3],
            sample_answer=str(raw.get("sample_answer", "")).strip()
            or "Structure your answer with the key principle, one concrete example, and the outcome.",
        )
    except LLMError as exc:
        if exc.status_code not in {429, 503, 504}:
            raise
        words = len(answer.split())
        score = 4 if words < 10 else 6 if words < 30 else 7
        return InterviewEvaluateResponse(
            score_out_of_10=score,
            strengths=["You attempted the question directly in your own words."],
            improvements=[
                f"Include specific {focus_skill or role['name']} terminology and one concrete example from training, lab work, or coursework.",
                "Mention the outcome or why the step matters for safety, accuracy, or quality.",
            ],
            sample_answer=(
                f"A strong {role['name']} answer states the core {focus_skill or 'domain'} principle first, "
                "walks through the exact step-by-step process you follow, and closes with a brief example from your training or coursework."
            ),
        )
