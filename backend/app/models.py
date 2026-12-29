"""Cloud Firestore collection reference for VidyaGuide.

All persistence is handled by `app.firestore_db.FirestoreStore` using the
official Cloud Firestore REST API v1. Direct client access is blocked by
`firestore.rules`.

Collections:
- users(id, name, email, password_hash, created_at)
- user_sessions(token, user_id, created_at, expires_at)
- students(id, user_id, name, stream, course, branch, year, target_role)
- resumes(id, student_id, extracted_json, score)
- roadmaps(id, student_id, week, topic, status, milestone, resources_json)
- quiz_attempts(id, student_id, target_role, questions_json, answers_json, score, total, weak_skills_json, created_at)
- chat_messages(id, student_id, role, content, created_at)
- _counters(name -> {value})
"""

COLLECTIONS = (
    "users",
    "user_sessions",
    "students",
    "resumes",
    "roadmaps",
    "quiz_attempts",
    "chat_messages",
    "_counters",
)
