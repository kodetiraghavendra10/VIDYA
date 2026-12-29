import { useState } from "react";
import {
  CheckCircle2,
  Lightbulb,
  Loader2,
  Mic,
  RefreshCw,
  Send,
  Sparkles,
} from "lucide-react";
import { api } from "../api/client";
import { ErrorBanner } from "../components/ErrorBanner";

export function InterviewPage({ student, onNavigate }) {
  const [questionData, setQuestionData] = useState(null);
  const [askedQuestions, setAskedQuestions] = useState([]);
  const [round, setRound] = useState(1);
  const [answer, setAnswer] = useState("");
  const [evaluation, setEvaluation] = useState(null);
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(false);
  const [evaluating, setEvaluating] = useState(false);
  const [error, setError] = useState("");

  if (!student) {
    return (
      <div className="card p-10 text-center">
        <p className="text-sm text-navy/70">
          Upload your resume first so VidyaGuide can run a role-specific mock interview.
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

  const fetchQuestion = async (nextRound) => {
    setError("");
    setEvaluation(null);
    setAnswer("");
    setLoading(true);
    try {
      const q = await api.getInterviewQuestion({
        studentId: student.id,
        roundNumber: nextRound,
        previousQuestions: askedQuestions,
      });
      setQuestionData(q);
      setRound(nextRound);
      setAskedQuestions((prev) => [...prev, q.question]);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleEvaluate = async (e) => {
    e.preventDefault();
    if (!questionData || !answer.trim()) return;
    setError("");
    setEvaluating(true);
    try {
      const res = await api.evaluateInterviewAnswer({
        studentId: student.id,
        question: questionData.question,
        focusSkill: questionData.focus_skill,
        answer: answer.trim(),
      });
      setEvaluation(res);
      setHistory((prev) => [
        {
          round,
          skill: questionData.focus_skill,
          question: questionData.question,
          score: res.score_out_of_10,
        },
        ...prev,
      ]);
    } catch (err) {
      setError(err.message);
    } finally {
      setEvaluating(false);
    }
  };

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-navy">
            Mock Interview · {student.target_role}
          </h1>
          <p className="text-sm text-navy/60">
            Role-specific practice tailored to {[student.stream, student.course].filter(Boolean).join(" · ") || student.branch} — no coding questions unless your role needs them.
          </p>
        </div>
        <button
          onClick={() => fetchQuestion(questionData ? round + 1 : 1)}
          disabled={loading}
          className="inline-flex items-center gap-2 rounded-xl bg-navy px-4 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-navy-soft disabled:opacity-60"
        >
          {loading ? (
            <Loader2 className="h-4 w-4 animate-spin" />
          ) : questionData ? (
            <RefreshCw className="h-4 w-4" />
          ) : (
            <Mic className="h-4 w-4" />
          )}
          {loading ? "Preparing question..." : questionData ? "Next Question" : "Start Mock Interview"}
        </button>
      </div>

      <ErrorBanner message={error} onDismiss={() => setError("")} />

      {!questionData && (
        <div className="card p-8 text-center">
          <div className="mx-auto mb-3 flex h-14 w-14 items-center justify-center rounded-2xl bg-navy-tint/60 text-navy">
            <Mic className="h-7 w-7" />
          </div>
          <h2 className="text-base font-bold text-navy">
            Practice realistic {student.target_role} interview questions
          </h2>
          <p className="mx-auto mt-1 max-w-lg text-sm text-navy/60">
            Answer one question at a time to receive a score out of 10 (kept separate from your resume and quiz scores), concrete strengths, improvements, and a strong sample answer.
          </p>
        </div>
      )}

      {questionData && (
        <div className="card space-y-5 p-6">
          <div className="flex flex-wrap items-center gap-2 text-xs">
            <span className="rounded-full bg-navy px-2.5 py-0.5 font-bold text-white">
              Question #{round}
            </span>
            <span className="rounded-full bg-navy-tint/60 px-2.5 py-0.5 font-semibold text-navy">
              {questionData.focus_skill}
            </span>
            <span className="rounded-full bg-navy-tint/70 px-2.5 py-0.5 font-medium capitalize text-navy/70">
              {questionData.question_type}
            </span>
            <span
              className={`rounded-full px-2.5 py-0.5 font-semibold ${
                questionData.requires_coding
                  ? "bg-navy-tint/60 text-navy"
                  : "bg-navy-tint/60 text-navy"
              }`}
            >
              {questionData.requires_coding ? "Technical role" : "Non-coding role"}
            </span>
          </div>

          <p className="text-base font-bold leading-relaxed text-navy">
            {questionData.question}
          </p>

          {questionData.tip && (
            <div className="flex items-start gap-2 rounded-xl border border-navy/20 bg-navy-tint/70 px-3.5 py-2.5 text-xs text-navy">
              <Lightbulb className="mt-0.5 h-3.5 w-3.5 shrink-0 text-navy-soft" />
              <span>Coach tip: {questionData.tip}</span>
            </div>
          )}

          <form onSubmit={handleEvaluate} className="space-y-3">
            <textarea
              rows={5}
              value={answer}
              onChange={(e) => setAnswer(e.target.value)}
              placeholder="Type your interview answer naturally in your own words..."
              className="w-full rounded-xl border border-navy/15 px-4 py-3 text-sm outline-none transition focus:border-navy/20 focus:ring-2 focus:ring-navy/15"
              required
            />
            <button
              type="submit"
              disabled={evaluating || !answer.trim()}
              className="inline-flex items-center gap-2 rounded-xl bg-navy px-5 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-navy-soft disabled:opacity-60"
            >
              {evaluating ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Evaluating answer...
                </>
              ) : (
                <>
                  <Send className="h-4 w-4" />
                  Submit Answer for Feedback
                </>
              )}
            </button>
          </form>
        </div>
      )}

      {evaluation && (
        <div className="card space-y-5 border-navy/20 p-6 animate-fade-in">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-navy-tint font-mono text-lg font-extrabold text-navy">
                {evaluation.score_out_of_10}/10
              </div>
              <div>
                <h3 className="text-sm font-bold text-navy">Interview Feedback</h3>
                <p className="text-xs text-navy/60">{evaluation.note}</p>
              </div>
            </div>
            <button
              onClick={() => fetchQuestion(round + 1)}
              className="inline-flex items-center gap-1.5 rounded-xl bg-navy px-3.5 py-2 text-xs font-semibold text-white hover:bg-navy-soft"
            >
              <Sparkles className="h-3.5 w-3.5" />
              Next Question
            </button>
          </div>

          <div className="grid gap-4 md:grid-cols-2">
            <div className="rounded-xl border border-navy/20 bg-navy-tint/60 p-4">
              <div className="mb-2 text-xs font-bold uppercase tracking-wide text-navy">
                Strengths
              </div>
              <ul className="space-y-1.5 text-xs text-navy/85">
                {evaluation.strengths.map((s, i) => (
                  <li key={i} className="flex gap-1.5">
                    <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-navy" />
                    <span>{s}</span>
                  </li>
                ))}
              </ul>
            </div>
            <div className="rounded-xl border border-navy/20 bg-navy-tint/70 p-4">
              <div className="mb-2 text-xs font-bold uppercase tracking-wide text-navy">
                How to Improve
              </div>
              <ul className="list-disc space-y-1.5 pl-4 text-xs text-navy/85">
                {evaluation.improvements.map((s, i) => (
                  <li key={i}>{s}</li>
                ))}
              </ul>
            </div>
          </div>

          <div className="rounded-xl border border-navy/15 bg-paper p-4">
            <div className="mb-1 text-xs font-bold uppercase tracking-wide text-navy/70">
              Sample Strong Answer
            </div>
            <p className="text-sm leading-relaxed text-navy/85">
              {evaluation.sample_answer}
            </p>
          </div>
        </div>
      )}

      {history.length > 0 && (
        <div className="card p-5">
          <h3 className="mb-3 text-sm font-bold text-navy">Session Summary</h3>
          <div className="divide-y divide-navy/10">
            {history.map((item) => (
              <div key={item.round} className="flex items-center justify-between gap-3 py-2 text-xs">
                <span className="truncate text-navy/85">
                  <span className="font-bold text-navy">Q{item.round}</span> ({item.skill}): {item.question}
                </span>
                <span className="shrink-0 rounded-full bg-navy-tint/60 px-2.5 py-0.5 font-mono font-bold text-navy">
                  {item.score}/10
                </span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
