# VidyaGuide — AI Career Mentor Agent for Students

VidyaGuide helps college students turn their resume into an **evidence-verified**, role-specific career plan. Every extracted skill is checked against exact resume lines in Python, scored deterministically (never by the LLM), tested via a separate skill quiz, turned into a tracked week-by-week roadmap, and backed by a context-aware mentor chat.

## Key Features
1. **PDF & DOCX Resume Parsing + Evidence Verification:** Clean line extraction supporting paragraphs and tables, graceful handling of corrupt/empty/scanned/oversized files, and strict Python verification dropping any fabricated claim.
2. **Deterministic Scoring (0–100):** Calculated strictly in Python with a visible breakdown:
   - Role Skill Match: **50 pts** (38 core + 12 nice-to-have)
   - Projects & Relevance: **25 pts**
   - Education: **10 pts**
   - Measurable Results & Clarity: **15 pts**
3. **Grounded Suggestions & Follow-Up Questions:** Every suggestion points directly to a verified `resume_line` or a `missing_skill`. Follow-up questions ask for missing depth/metrics.
4. **Career Recommendations:** Ranked against 8 curated target-role rubrics with reasons grounded in verified skills, branch, year, and quiz data.
5. **Skill Assessment Quiz (Separate Score):** Role-specific MCQs graded in Python, stored and shown separately from `resume_score`.
6. **Week-by-Week Learning Roadmap:** Milestones, free resource suggestions, and persistent `todo` / `in_progress` / `done` tracking in SQLite.
7. **Interactive Mentor Chat:** Grounded in the student's verified resume lines, gaps, separate quiz results, and roadmap progress—with `<resume_data>` prompt-injection fencing.

## Tech Stack
- **Backend:** FastAPI, Python 3.13+, SQLAlchemy, SQLite, Pydantic v2, `pypdf`, `python-docx`, `google-genai`
- **Frontend:** React (Vite), Tailwind CSS, Lucide Icons
- **LLM:** Gemini API (`GEMINI_API_KEY` and `GEMINI_MODEL` in `.env`)

## Project Structure
```text
.
├── .env.example
├── backend/
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py              # FastAPI app & CORS
│   │   ├── config.py            # .env settings
│   │   ├── database.py          # SQLite + SQLAlchemy
│   │   ├── models.py            # students, resumes, roadmaps, quiz_attempts, chat_messages
│   │   ├── schemas.py           # Pydantic schemas incl. CareerOutput
│   │   ├── data/roles.json      # 8 target-role skill rubrics
│   │   ├── services/            # parser, llm, verifier, scorer, recommender, quiz, roadmap, chat
│   │   └── routers/             # students, resumes, recommendations, quiz, roadmap, chat
│   ├── sample_data/
│   │   ├── sample_resume.pdf
│   │   ├── sample_resume.docx
│   │   └── generate_samples.py
│   └── tests/                   # pytest suite (unit + end-to-end)
└── frontend/
    ├── package.json
    ├── vite.config.js
    └── src/
        ├── App.jsx
        ├── api/client.js
        ├── components/
        └── pages/
```

## Setup & Run Steps

### 1. Configure `.env`
Copy `.env.example` to `.env` and set your Gemini API key:
```bash
cp .env.example .env
```
Variables:
```env
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-3.5-flash-lite
DATABASE_URL=sqlite:///./vidyaguide.db
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
MAX_UPLOAD_MB=5
```

### 2. Backend (FastAPI)
Windows PowerShell:
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```
API docs: `http://127.0.0.1:8000/docs`

### 3. Frontend (React + Vite + Tailwind)
In a second terminal:
```powershell
cd frontend
npm install
npm run dev
```
Open: `http://localhost:5173`

### 4. Try With the Sample Resume
Upload `backend/sample_data/sample_resume.pdf` (or `.docx`) with target role **Frontend Developer** to immediately see:
- Exact line-verified skills vs. missing skills (`React`, `Git`, `TypeScript`, etc.)
- Deterministic score breakdown (`68/100`)
- Grounded suggestions & follow-up questions
- Separate skill quiz, roadmap milestones, and context-aware mentor chat

### 5. Run Tests
```powershell
backend\.venv\Scripts\python.exe -m pytest backend\tests -v
```

## Core Output JSON Contract (Validated with Pydantic)
```json
{
  "target_role": "Frontend Developer",
  "resume_score": 68,
  "matched_skills": ["HTML", "CSS", "JavaScript", "Responsive Design"],
  "missing_skills": ["React", "Git", "TypeScript", "Tailwind CSS"],
  "suggestions": ["Add a measurable outcome to 'Campus Event Portal'"],
  "roadmap": [{"week": 1, "topic": "Git & GitHub workflow"}]
}
```

## Database Tables (SQLite)
- `students(id, name, branch, year, target_role)`
- `resumes(id, student_id, extracted_json, score)`
- `roadmaps(id, student_id, week, topic, status, milestone, resources_json)`
- `quiz_attempts(...)` (kept strictly separate from resume score)
- `chat_messages(...)`
