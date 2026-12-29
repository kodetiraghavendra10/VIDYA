"""Pydantic schemas for strict validation across VidyaGuide."""

from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


# ---------------------------------------------------------------------------
# Required core Output JSON contract
# ---------------------------------------------------------------------------

class RoadmapWeekBrief(BaseModel):
    week: int = Field(..., ge=1, le=52)
    topic: str = Field(..., min_length=1, max_length=255)


class CareerOutput(BaseModel):
    """Exact required output JSON schema validated with Pydantic."""

    target_role: str = Field(..., min_length=1)
    resume_score: int = Field(..., ge=0, le=100)
    matched_skills: List[str] = Field(default_factory=list)
    missing_skills: List[str] = Field(default_factory=list)
    suggestions: List[str] = Field(default_factory=list)
    roadmap: List[RoadmapWeekBrief] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Phase 1: Resume parsing
# ---------------------------------------------------------------------------

class ParsedResumeResponse(BaseModel):
    filename: str
    file_type: Literal["pdf", "docx"]
    page_count: int
    line_count: int
    char_count: int
    lines: List[str]
    raw_text: str
    warnings: List[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Students
# ---------------------------------------------------------------------------

class StudentCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    stream: str = Field(default="", max_length=60)
    course: str = Field(default="", max_length=120)
    branch: str = Field(..., min_length=1, max_length=120)
    year: str = Field(..., min_length=1, max_length=60)
    target_role: str = Field(..., min_length=1, max_length=120)


class StudentResponse(StudentCreate):
    id: int
    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Phase 2: Evidence-verified extraction, scoring, recommendations
# ---------------------------------------------------------------------------

class VerifiedSkill(BaseModel):
    skill: str
    evidence_line: str


class VerifiedProject(BaseModel):
    title: str
    description: str
    technologies: List[str] = Field(default_factory=list)
    metrics: Optional[str] = None
    evidence_line: str


class VerifiedEducation(BaseModel):
    degree: str
    institution: Optional[str] = None
    year: Optional[str] = None
    score: Optional[str] = None
    evidence_line: str


class SuggestionDetail(BaseModel):
    text: str
    anchor_type: Literal["resume_line", "missing_skill"]
    anchor_value: str


class ScoreBreakdown(BaseModel):
    role_skill_match: int = Field(..., ge=0, le=50)
    projects: int = Field(..., ge=0, le=25)
    education: int = Field(..., ge=0, le=10)
    results_and_clarity: int = Field(..., ge=0, le=15)
    total: int = Field(..., ge=0, le=100)
    notes: List[str] = Field(default_factory=list)


class CareerRecommendation(BaseModel):
    role: str
    fit_score: int = Field(..., ge=0, le=100)
    matched_skills: List[str] = Field(default_factory=list)
    missing_skills: List[str] = Field(default_factory=list)
    reason: str


class LicenseRequirement(BaseModel):
    name: str
    required: bool = False
    note: str = "Verify with the official body."


class ResumeAnalysisResponse(BaseModel):
    resume_id: int
    student_id: int
    stream: str = ""
    course: str = ""
    role_domain: str = ""
    requires_coding: bool = False
    output: CareerOutput
    score_breakdown: ScoreBreakdown
    verified_skills: List[VerifiedSkill] = Field(default_factory=list)
    projects: List[VerifiedProject] = Field(default_factory=list)
    education: List[VerifiedEducation] = Field(default_factory=list)
    unverified_claims: List[str] = Field(default_factory=list)
    suggestion_details: List[SuggestionDetail] = Field(default_factory=list)
    follow_up_questions: List[str] = Field(default_factory=list)
    career_recommendations: List[CareerRecommendation] = Field(default_factory=list)
    license_requirements: List[LicenseRequirement] = Field(default_factory=list)
    raw_lines_count: int = 0
    warnings: List[str] = Field(default_factory=list)
    llm_used: bool = True


# ---------------------------------------------------------------------------
# Phase 3: Quiz (always separate from resume_score)
# ---------------------------------------------------------------------------

class QuizQuestion(BaseModel):
    id: int
    skill: str
    question: str
    options: List[str] = Field(..., min_length=4, max_length=4)
    difficulty: Literal["beginner", "intermediate", "advanced"] = "beginner"


class QuizQuestionWithAnswer(QuizQuestion):
    correct_index: int = Field(..., ge=0, le=3)
    explanation: str


class QuizGenerateResponse(BaseModel):
    attempt_id: int
    student_id: int
    target_role: str
    questions: List[QuizQuestion]


class QuizSubmitRequest(BaseModel):
    attempt_id: int
    answers: List[int] = Field(..., min_length=1)


class QuizResultItem(BaseModel):
    id: int
    skill: str
    question: str
    selected_index: int
    correct_index: int
    is_correct: bool
    explanation: str


class QuizSubmitResponse(BaseModel):
    attempt_id: int
    student_id: int
    target_role: str
    quiz_score: int
    total_questions: int
    percentage: int = Field(..., ge=0, le=100)
    weak_skills: List[str] = Field(default_factory=list)
    strong_skills: List[str] = Field(default_factory=list)
    results: List[QuizResultItem] = Field(default_factory=list)
    note: str = "Quiz score is tracked separately from your resume score."


# ---------------------------------------------------------------------------
# Phase 4: Roadmap
# ---------------------------------------------------------------------------

RoadmapStatus = Literal["todo", "in_progress", "done"]


class RoadmapItemResponse(BaseModel):
    id: int
    student_id: int
    week: int
    topic: str
    status: RoadmapStatus
    milestone: str = ""
    resources: List[str] = Field(default_factory=list)


class RoadmapStatusUpdate(BaseModel):
    status: RoadmapStatus


# ---------------------------------------------------------------------------
# Phase 5: Mentor chat
# ---------------------------------------------------------------------------

class ChatSendRequest(BaseModel):
    student_id: int
    message: str = Field(..., min_length=1, max_length=2000)


class ChatMessageResponse(BaseModel):
    id: int
    student_id: int
    role: Literal["user", "assistant"]
    content: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Mock Interview Mode (domain-accurate, no coding unless role requires it)
# ---------------------------------------------------------------------------

class InterviewQuestionRequest(BaseModel):
    student_id: int
    round_number: int = Field(default=1, ge=1, le=20)
    previous_questions: List[str] = Field(default_factory=list)


class InterviewQuestionResponse(BaseModel):
    target_role: str
    domain: str
    requires_coding: bool
    question: str
    focus_skill: str
    question_type: str
    tip: str = ""


class InterviewEvaluateRequest(BaseModel):
    student_id: int
    question: str = Field(..., min_length=5, max_length=1000)
    focus_skill: str = ""
    answer: str = Field(..., min_length=1, max_length=4000)


class InterviewEvaluateResponse(BaseModel):
    score_out_of_10: int = Field(..., ge=0, le=10)
    strengths: List[str] = Field(default_factory=list)
    improvements: List[str] = Field(default_factory=list)
    sample_answer: str
    note: str = "Mock interview score is separate from your resume score and quiz score."


# ---------------------------------------------------------------------------
# Authentication (Register / Login / Session)
# ---------------------------------------------------------------------------

class AuthRegisterRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=6, max_length=128)


class AuthLoginRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=1, max_length=128)


class UserResponse(BaseModel):
    id: int
    name: str
    email: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class AuthResponse(BaseModel):
    token: str
    user: UserResponse
