import { useEffect, useState } from "react";
import {
  Award,
  CheckCircle2,
  Loader2,
  PlayCircle,
  RefreshCw,
  XCircle,
} from "lucide-react";
import { api } from "../api/client";
import { ErrorBanner } from "../components/ErrorBanner";

export function QuizPage({ student, resumeScore, onQuizCompleted, onNavigate }) {
  const [quiz, setQuiz] = useState(null);
  const [answers, setAnswers] = useState({});
  const [result, setResult] = useState(null);
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!student) return;
    api
      .getQuizHistory(student.id)
      .then((d) => setHistory(d.attempts || []))
      .catch(() => {});
  }, [student?.id]);

  if (!student) {
    return (
      <div className="card p-10 text-center">
        <p className="text-sm text-navy/70">
          Upload your resume first so VidyaGuide can tailor the quiz to your target role.
        </p>
        <button
          onClick={() => onNavigate("onboarding")}
          className="mt-4 rounded-xl bg-navy px-4 py-2 text-sm font-semibold text-white hover:bg-navy-soft"
        >
          Go to Upload
        </button>
      </div>
    );
  }

  const handleStart = async () => {
    setError("");
    setResult(null);
    setAnswers({});
    setLoading(true);
    try {
      const data = await api.generateQuiz(student.id, 6);
      setQuiz(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async () => {
    if (!quiz) return;
    const ordered = quiz.questions.map((_, i) => answers[i]);
    if (ordered.some((v) => v === undefined)) {
      setError("Please answer all questions before submitting.");
      return;
    }
    setError("");
    setSubmitting(true);
    try {
      const res = await api.submitQuiz(quiz.attempt_id, ordered);
      setResult(res);
      setQuiz(null);
      const hist = await api.getQuizHistory(student.id);
      setHistory(hist.attempts || []);
      if (onQuizCompleted) onQuizCompleted(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const answeredCount = Object.keys(answers).length;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-navy">
            Skill Assessment · {student.target_role}
          </h1>
          <p className="text-sm text-navy/60">
            Your quiz score is tracked <span className="font-semibold text-navy/85">separately</span> from your resume score ({resumeScore ?? "—"}/100).
          </p>
        </div>
        {!quiz && (
          <button
            onClick={handleStart}
            disabled={loading}
            className="inline-flex items-center gap-2 rounded-xl bg-navy px-4 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-navy-soft disabled:opacity-60"
          >
            {loading ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : result ? (
              <RefreshCw className="h-4 w-4" />
            ) : (
              <PlayCircle className="h-4 w-4" />
            )}
            {loading ? "Generating quiz..." : result ? "Retake Quiz" : "Start 6-Question Quiz"}
          </button>
        )}
      </div>

      <ErrorBanner message={error} onDismiss={() => setError("")} />

      {!quiz && !result && (
        <div className="card grid gap-6 p-8 md:grid-cols-2 md:items-center">
          <div>
            <h2 className="text-lg font-bold text-navy">
              Quick readiness check for {student.target_role}
            </h2>
            <p className="mt-2 text-sm text-navy/70 leading-relaxed">
              We generate 6 targeted MCQs covering both your claimed resume skills
              and core target-role gaps. Missed skills automatically feed into your
              learning roadmap and mentor chat context — without altering your resume score.
            </p>
          </div>
          <div className="grid grid-cols-2 gap-3 text-center">
            <div className="rounded-2xl border border-navy/15 bg-paper p-4">
              <div className="text-xs font-semibold uppercase tracking-wide text-navy/60">
                Resume Score
              </div>
              <div className="mt-1 text-2xl font-extrabold text-navy">
                {resumeScore ?? "—"}
                <span className="text-sm font-medium text-navy/45">/100</span>
              </div>
            </div>
            <div className="rounded-2xl border border-navy/20 bg-navy-tint/60 p-4">
              <div className="text-xs font-semibold uppercase tracking-wide text-navy">
                Latest Quiz
              </div>
              <div className="mt-1 text-2xl font-extrabold text-navy">
                {history[0] ? `${history[0].quiz_score}/${history[0].total_questions}` : "—"}
              </div>
            </div>
          </div>
        </div>
      )}

      {quiz && (
        <div className="space-y-4">
          <div className="flex items-center justify-between text-xs font-semibold text-navy/70">
            <span>
              Answered {answeredCount} of {quiz.questions.length}
            </span>
            <span className="text-navy">Target: {quiz.target_role}</span>
          </div>

          {quiz.questions.map((q, idx) => (
            <div key={q.id} className="card p-6">
              <div className="mb-2 flex flex-wrap items-center gap-2">
                <span className="rounded-full bg-navy-tint/60 px-2.5 py-0.5 text-xs font-semibold text-navy">
                  Q{idx + 1} · {q.skill}
                </span>
                <span className="rounded-full bg-navy-tint/70 px-2.5 py-0.5 text-[11px] font-medium capitalize text-navy/70">
                  {q.difficulty}
                </span>
              </div>
              <p className="mb-4 text-sm font-semibold text-navy">{q.question}</p>
              <div className="grid gap-2 sm:grid-cols-2">
                {q.options.map((opt, optIdx) => {
                  const selected = answers[idx] === optIdx;
                  return (
                    <button
                      key={optIdx}
                      onClick={() => setAnswers((prev) => ({ ...prev, [idx]: optIdx }))}
                      className={`rounded-xl border px-4 py-3 text-left text-sm transition ${
                        selected
                          ? "border-navy/20 bg-navy-tint/60 font-medium text-navy ring-2 ring-navy/15"
                          : "border-navy/15 hover:border-navy/20 hover:bg-paper"
                      }`}
                    >
                      <span className="mr-2 font-mono text-xs text-navy/45">
                        {String.fromCharCode(65 + optIdx)}.
                      </span>
                      {opt}
                    </button>
                  );
                })}
              </div>
            </div>
          ))}

          <button
            onClick={handleSubmit}
            disabled={submitting}
            className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-navy px-6 py-3 text-sm font-semibold text-white shadow-sm hover:bg-navy-soft disabled:opacity-60"
          >
            {submitting ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                Grading in Python...
              </>
            ) : (
              "Submit Quiz & See Feedback"
            )}
          </button>
        </div>
      )}

      {result && (
        <div className="space-y-4">
          <div className="card flex flex-col gap-4 p-6 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex items-center gap-4">
              <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-navy-tint text-navy">
                <Award className="h-8 w-8" />
              </div>
              <div>
                <div className="text-xs font-semibold uppercase tracking-wide text-navy">
                  Quiz Score (Separate from Resume Score)
                </div>
                <div className="text-3xl font-extrabold text-navy">
                  {result.quiz_score} / {result.total_questions}{" "}
                  <span className="text-base font-semibold text-navy/60">
                    ({result.percentage}%)
                  </span>
                </div>
                <p className="text-xs text-navy/60">{result.note}</p>
              </div>
            </div>
            <button
              onClick={() => onNavigate("roadmap")}
              className="rounded-xl bg-navy px-4 py-2 text-xs font-semibold text-white hover:bg-navy-soft"
            >
              Update Roadmap with Weak Skills
            </button>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div className="card p-5">
              <div className="mb-2 text-xs font-semibold uppercase tracking-wide text-navy">
                Strong Skills
              </div>
              <div className="flex flex-wrap gap-2">
                {result.strong_skills.length > 0 ? (
                  result.strong_skills.map((s) => (
                    <span
                      key={s}
                      className="rounded-full bg-navy-tint/60 px-3 py-1 text-xs font-medium text-navy border border-navy/20"
                    >
                      {s}
                    </span>
                  ))
                ) : (
                  <span className="text-xs text-navy/60">None yet — keep practicing!</span>
                )}
              </div>
            </div>
            <div className="card p-5">
              <div className="mb-2 text-xs font-semibold uppercase tracking-wide text-rose-700">
                Skills to Reinforce
              </div>
              <div className="flex flex-wrap gap-2">
                {result.weak_skills.length > 0 ? (
                  result.weak_skills.map((s) => (
                    <span
                      key={s}
                      className="rounded-full bg-rose-50 px-3 py-1 text-xs font-medium text-rose-800 border border-rose-200"
                    >
                      {s}
                    </span>
                  ))
                ) : (
                  <span className="text-xs text-navy">Perfect score!</span>
                )}
              </div>
            </div>
          </div>

          <div className="space-y-3">
            {result.results.map((item, idx) => (
              <div
                key={item.id}
                className={`card border p-5 ${
                  item.is_correct ? "border-navy/20" : "border-rose-200"
                }`}
              >
                <div className="flex items-start gap-2.5">
                  {item.is_correct ? (
                    <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-navy" />
                  ) : (
                    <XCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
                  )}
                  <div className="space-y-1">
                    <div className="text-xs font-semibold text-navy/60">
                      Q{idx + 1} · {item.skill}
                    </div>
                    <p className="text-sm font-semibold text-navy">
                      {item.question}
                    </p>
                    <p className="text-xs text-navy/70">{item.explanation}</p>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {history.length > 0 && (
        <div className="card p-6">
          <h3 className="mb-3 text-sm font-bold text-navy">
            Past Quiz Attempts
          </h3>
          <div className="divide-y divide-navy/10">
            {history.map((h) => (
              <div
                key={h.attempt_id}
                className="flex flex-wrap items-center justify-between gap-2 py-2.5 text-sm"
              >
                <div>
                  <span className="font-semibold text-navy">{h.target_role}</span>
                  {h.weak_skills?.length > 0 && (
                    <span className="ml-2 text-xs text-navy/60">
                      Weak: {h.weak_skills.join(", ")}
                    </span>
                  )}
                </div>
                <span className="rounded-full bg-navy-tint/70 px-3 py-0.5 font-mono text-xs font-semibold text-navy">
                  {h.quiz_score}/{h.total_questions} ({h.percentage}%)
                </span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
