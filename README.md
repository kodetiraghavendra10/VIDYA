# VidyaGuide — AI Career Mentor Agent for Students

VidyaGuide helps college students across **Pharmacy, Engineering, Diploma, Degree, MBA, and MCA** turn their resume into an **evidence-verified**, role-specific career plan. Every extracted skill is checked against exact resume lines in Python, scored deterministically (never by the LLM), tested via a separate skill quiz, turned into a tracked week-by-week roadmap, practiced in a mock interview, and backed by a context-aware mentor chat.

## Key Features
1. **Landing Page & Auth Gate:** Classic coffee-themed UI (`Cormorant Garamond` + `Source Sans 3`) with dark mode toggle, animated stream tabs, salted `scrypt` password hashing, and 7-day Bearer session tokens stored in Cloud Firestore. Every user signs in or registers before entering the workspace.
2. **Multi-Domain Registration (6 Streams · 78 Branches · 48 Roles):** Dependent dropdowns (`Stream > Course/Branch > Year > Target Role`) with matching course durations and free-text `"Other role"` support. Non-coding roles stay strictly non-coding across quizzes, roadmaps, and mock interviews.
3. **PDF & DOCX Resume Parsing + Owner & Evidence Verification:**
   - Rejects bad, empty, scanned, or oversized files gracefully.
   - Verifies that the uploaded CV matches the signed-in account name (returns `"CV not found"` on mismatch).
   - Verifies every claimed skill, project/internship/lab entry, and education item verbatim against exact resume lines in Python — dropping fabricated claims.
4. **Deterministic Scoring (0–100):** Calculated strictly in Python with a live **Resume Strength** meter:
   - Role Skill Match: **50 pts**
   - Projects, Internships, Training & Lab Work: **25 pts**
   - Education: **10 pts**
   - Measurable Results & Clarity: **15 pts**
5. **Grounded Suggestions, Follow-Ups & Licence Notes:** Suggestions tie directly to a verified resume line or missing skill. Regulated roles display licence/exam reminders with *"verify with the official body"*.
6. **Skill Assessment Quiz (Separate Score):** Role-specific MCQs with non-repeating rotation across attempts, shuffled options, Python grading, and a fallback bank during transient Gemini 503 outages. Tracked separately from `resume_score`.
7. **Week-by-Week Learning Roadmap:** Milestones, free resource suggestions, and persistent `todo` / `in_progress` / `done` status tracking in Cloud Firestore.
8. **Mock Interview Mode & Mentor Chat:** One-question-at-a-time domain-accurate interviews with structured feedback and a mentor chat grounded in verified resume lines, gaps, quiz weak skills, and roadmap progress — fenced with `<resume_data>` delimiters against prompt injection.

## Tech Stack
- **Backend:** FastAPI, Python 3.13+, Pydantic v2, `pypdf`, `python-docx`, `google-genai`, `google-auth`, `requests`
- **Database:** Cloud Firestore (Enterprise Native Mode) via pure-Python Firestore REST API v1; direct client access locked down by `firestore.rules`
- **Frontend:** React 18 (Vite 6), Tailwind CSS 3, Framer Motion, Lucide Icons
- **LLM:** Gemini API (`GEMINI_API_KEY` and `GEMINI_MODEL` in `.env`, default `gemini-3.5-flash-lite`)

## Project Structure
```text
.
├── package.json                 # Root scripts to launch backend + frontend together
├── scripts/dev.mjs              # Starts FastAPI (8000) & Vite (5173) cleanly
├── .env.example
├── firebase.json
├── firestore.rules              # Server-only deny-all client rules
├── firestore.indexes.json
├── backend/
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py              # FastAPI app & CORS
│   │   ├── config.py            # .env settings
│   │   ├── database.py          # Firestore store entrypoint
│   │   ├── firestore_db.py      # Cloud Firestore REST API v1 + InMemoryStore for tests
│   │   ├── models.py            # Collection schema reference
│   │   ├── schemas.py           # Pydantic v2 schemas incl. CareerOutput
│   │   ├── data/roles.json      # 6 streams, 78 branches/sub-branches, 48 roles
│   │   ├── services/            # auth, parser, llm, verifier, scorer, recommender, quiz, roadmap, interview, chat
│   │   └── routers/             # auth, students, resumes, recommendations, quiz, roadmap, interview, chat
│   ├── sample_data/
│   │   ├── sample_resume.pdf
│   │   ├── sample_resume.docx
│   │   └── generate_samples.py
│   └── tests/                   # pytest suite (29 tests)
└── frontend/
    ├── package.json
    ├── vite.config.js
    ├── tailwind.config.js
    └── src/
        ├── App.jsx
        ├── api/client.js
        ├── components/          # AuthModal, ErrorBanner, EvidenceBadge, ScoreBreakdown, resumeStrength
        └── pages/               # Landing, Onboarding, Analysis, Quiz, Roadmap, Interview, Chat
```

## Setup & Run Steps

### 1. Configure `.env` & Firebase Credentials
Copy `.env.example` to `.env` and fill in your values (never commit `.env` or `serviceAccountKey.json`):
```powershell
Copy-Item .env.example .env
```
```env
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-3.5-flash-lite
FIREBASE_PROJECT_ID=your_firebase_project_id
FIRESTORE_DATABASE_ID=vidyaguide-db
GOOGLE_APPLICATION_CREDENTIALS=serviceAccountKey.json
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
MAX_UPLOAD_MB=5
```

### 2. Install Dependencies
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
cd ..\frontend
npm install
cd ..
```

### 3. Run Both Servers (Recommended)
From the project root:
```powershell
npm run dev
```
- **Frontend:** `http://localhost:5173`
- **Backend API docs:** `http://127.0.0.1:8000/docs`
- **Health check:** `http://127.0.0.1:8000/api/health`

### 4. Try With the Sample Resume
Register an account whose name matches the sample resume in `backend/sample_data/`, then upload `backend/sample_data/sample_resume.pdf` (or `.docx`) to inspect evidence-verified skills, score breakdown, separate quiz, roadmap, mock interview, and mentor chat.

### 5. Build & Run Tests
```powershell
npm run test:backend
npm run build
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

## Cloud Firestore Collections
- `users(id, name, email, password_hash, created_at)`
- `user_sessions(token, user_id, created_at, expires_at)`
- `students(id, user_id, name, stream, course, branch, year, target_role)`
- `resumes(id, student_id, extracted_json, score)`
- `roadmaps(id, student_id, week, topic, status, milestone, resources_json)`
- `quiz_attempts(id, student_id, target_role, questions_json, answers_json, score, total, weak_skills_json, created_at)`
- `chat_messages(id, student_id, role, content, created_at)`
- `_counters(name -> {value})`
