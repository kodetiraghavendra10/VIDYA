import { useEffect, useState } from "react";
import {
  FileCheck2,
  GraduationCap,
  HelpCircle,
  Loader2,
  LogOut,
  Map,
  MessageSquareText,
  Mic,
  UploadCloud,
} from "lucide-react";
import { api, getStoredToken, setStoredToken } from "./api/client";
import { getResumeStrength } from "./components/resumeStrength";
import { AnalysisPage } from "./pages/AnalysisPage";
import { ChatPage } from "./pages/ChatPage";
import { InterviewPage } from "./pages/InterviewPage";
import { LandingPage } from "./pages/LandingPage";
import { OnboardingPage } from "./pages/OnboardingPage";
import { QuizPage } from "./pages/QuizPage";
import { RoadmapPage } from "./pages/RoadmapPage";

const NAV_ITEMS = [
  { id: "onboarding", label: "Upload & Profile", icon: UploadCloud },
  { id: "analysis", label: "Resume Analysis", icon: FileCheck2 },
  { id: "quiz", label: "Skill Quiz", icon: HelpCircle },
  { id: "roadmap", label: "Learning Plan", icon: Map },
  { id: "interview", label: "Mock Interview", icon: Mic },
  { id: "chat", label: "Mentor Chat", icon: MessageSquareText },
];

export default function App() {
  const [user, setUser] = useState(null);
  const [authChecking, setAuthChecking] = useState(true);

  const [page, setPage] = useState("onboarding");
  const [streams, setStreams] = useState([]);
  const [roles, setRoles] = useState([]);
  const [activeStudent, setActiveStudent] = useState(null);
  const [analysis, setAnalysis] = useState(null);
  const [latestQuiz, setLatestQuiz] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const loadWorkspaceData = async () => {
    setError("");
    try {
      const d = await api.getCatalog();
      setStreams(d.streams || []);
      setRoles(d.roles || []);
    } catch (err) {
      setError(`Could not load streams and roles: ${err.message}`);
    }
  };

  // Restore logged-in session if a valid Bearer token exists.
  useEffect(() => {
    const token = getStoredToken();
    if (!token) {
      setAuthChecking(false);
      return;
    }
    api
      .me()
      .then((u) => {
        setUser(u);
      })
      .catch(() => {
        setStoredToken("");
        setUser(null);
      })
      .finally(() => setAuthChecking(false));
  }, []);

  // Load workspace catalog & user's saved students strictly after authentication.
  useEffect(() => {
    if (!user) return;
    // Keep dashboard clean in light archival theme
    document.documentElement.classList.remove("dark");
    loadWorkspaceData();
  }, [user?.id]);

  const handleAuthenticated = (authenticatedUser) => {
    setUser(authenticatedUser);
    setActiveStudent(null);
    setAnalysis(null);
    setLatestQuiz(null);
    setPage("onboarding");
  };

  const handleSignOut = async () => {
    try {
      await api.logout();
    } catch {
      // Proceed cleanly even if backend session already expired.
    }
    setStoredToken("");
    setUser(null);
    setActiveStudent(null);
    setAnalysis(null);
    setLatestQuiz(null);
    setPage("onboarding");
  };

  const handleAnalyze = async (payload) => {
    setError("");
    setLoading(true);
    try {
      const result = await api.analyzeResume(payload);
      setAnalysis(result);
      const studentObj = await api.getStudent(result.student_id);
      setActiveStudent(studentObj);
      setLatestQuiz(null);
      setPage("analysis");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  if (authChecking) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-paper text-navy">
        <div className="flex flex-col items-center gap-3">
          <Loader2 className="h-6 w-6 animate-spin text-oxblood" />
          <span className="font-serif text-lg font-semibold">VidyaGuide</span>
        </div>
      </div>
    );
  }

  // Every visitor MUST sign in or register before accessing the dashboard.
  if (!user) {
    return <LandingPage onAuthenticated={handleAuthenticated} />;
  }

  const resumeScore = analysis?.output?.resume_score ?? null;
  const strength = getResumeStrength(resumeScore);

  return (
    <div className="min-h-screen bg-paper text-navy lg:flex">
      <aside className="flex flex-col border-b border-navy/10 bg-white lg:sticky lg:top-0 lg:h-screen lg:w-64 lg:shrink-0 lg:border-b-0 lg:border-r">
        <div className="flex items-center justify-between px-5 py-5">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-md bg-navy text-brass-soft shadow-sm">
              <GraduationCap className="h-5 w-5" />
            </div>
            <div>
              <div className="font-serif text-xl font-bold leading-none tracking-tight text-navy">
                VidyaGuide
              </div>
              <div className="mt-0.5 text-[10px] font-semibold uppercase tracking-[0.18em] text-brass">
                Career Guide
              </div>
            </div>
          </div>
          <button
            type="button"
            onClick={handleSignOut}
            className="rounded-md p-1.5 text-navy/55 transition hover:bg-oxblood/10 hover:text-oxblood lg:hidden"
            aria-label="Sign out"
            title="Sign out"
          >
            <LogOut className="h-4 w-4" />
          </button>
        </div>

        <div className="mx-3 mb-3 hidden rounded-xl border border-navy/10 bg-paper px-3.5 py-2.5 lg:block">
          <div className="flex items-center justify-between text-[11px]">
            <span className="font-semibold text-navy/75">Resume Strength</span>
            <span className={`font-bold ${strength.textClass}`}>
              {strength.label}
              {resumeScore !== null ? ` · ${resumeScore}%` : ""}
            </span>
          </div>
          <div className="mt-1.5 h-1.5 w-full overflow-hidden rounded-full bg-navy/10">
            <div
              className={`h-full rounded-full transition-all duration-700 ${strength.barColor}`}
              style={{ width: `${strength.pct}%` }}
            />
          </div>
        </div>

        <nav className="flex gap-1 overflow-x-auto px-3 pb-3 lg:flex-col lg:overflow-visible">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = page === item.id;
            return (
              <button
                key={item.id}
                onClick={() => setPage(item.id)}
                className={`flex shrink-0 items-center gap-2.5 rounded-lg px-3.5 py-2.5 text-sm font-medium transition ${
                  active
                    ? "bg-navy text-paper shadow-sm"
                    : "text-navy/70 hover:bg-paper hover:text-navy"
                }`}
              >
                <Icon className={`h-4 w-4 ${active ? "text-brass-soft" : ""}`} />
                {item.label}
              </button>
            );
          })}
        </nav>

        <div className="mx-3 mb-4 mt-auto hidden space-y-2.5 lg:block">
          {activeStudent && (
            <div className="rounded-xl border border-navy/10 bg-paper p-3.5 animate-fade-in">
              <div className="truncate text-xs font-bold text-navy">
                {activeStudent.name}
              </div>
              <div className="truncate text-[11px] text-navy/60">
                {[activeStudent.stream, activeStudent.course || activeStudent.branch].filter(Boolean).join(" · ")}
              </div>
              <div className="mt-0.5 truncate text-[11px] font-semibold text-oxblood">
                {activeStudent.target_role}
              </div>
              <div className="mt-2.5 grid grid-cols-2 gap-2">
                <div className="rounded-lg border border-navy/10 bg-white p-2 text-center">
                  <div className="text-[10px] font-semibold uppercase text-navy/45">
                    Resume
                  </div>
                  <div className="font-mono text-sm font-extrabold text-navy">
                    {resumeScore ?? "—"}
                  </div>
                </div>
                <div className="rounded-lg border border-navy/10 bg-white p-2 text-center">
                  <div className="text-[10px] font-semibold uppercase text-navy/45">
                    Quiz
                  </div>
                  <div className="font-mono text-sm font-extrabold text-oxblood">
                    {latestQuiz
                      ? `${latestQuiz.quiz_score}/${latestQuiz.total_questions}`
                      : "—"}
                  </div>
                </div>
              </div>
            </div>
          )}

          <div className="flex items-center justify-between gap-2 rounded-xl border border-navy/10 bg-white px-3 py-2.5">
            <div className="min-w-0">
              <div className="truncate text-xs font-bold text-navy">Hi, {user.name}</div>
              <div className="truncate text-[11px] text-navy/55">{user.email}</div>
            </div>
            <button
              type="button"
              onClick={handleSignOut}
              className="shrink-0 rounded-md p-1.5 text-navy/55 transition hover:bg-oxblood/10 hover:text-oxblood"
              aria-label="Sign out"
              title="Sign out"
            >
              <LogOut className="h-4 w-4" />
            </button>
          </div>
        </div>
      </aside>

      <main className="flex-1 px-4 py-6 sm:px-8 lg:px-10 lg:py-8">
        <div className="mx-auto max-w-5xl">
          <div className="mb-6 flex flex-wrap items-center justify-between gap-3 border-b border-navy/10 pb-4 animate-fade-in">
            <div>
              <h2 className="font-serif text-3xl font-semibold tracking-tight text-navy">
                Hi, <span className="italic">{user.name}</span>
              </h2>
              <p className="text-xs text-navy/60">
                Welcome to your VidyaGuide workspace
              </p>
            </div>
            <button
              type="button"
              onClick={handleSignOut}
              className="inline-flex items-center gap-1.5 rounded-lg border border-navy/15 bg-white px-3 py-1.5 text-xs font-semibold text-navy/80 transition hover:bg-navy-tint/70 hover:text-navy"
            >
              <LogOut className="h-3.5 w-3.5" />
              Sign out
            </button>
          </div>
          {page === "onboarding" && (
            <OnboardingPage
              streams={streams}
              roles={roles}
              activeStudent={activeStudent}
              defaultName={user.name}
              onAnalyze={handleAnalyze}
              loading={loading}
              error={error}
              onClearError={() => setError("")}
              onRetryRoles={loadWorkspaceData}
            />
          )}
          {page === "analysis" && (
            <AnalysisPage analysis={analysis} onNavigate={setPage} />
          )}
          {page === "quiz" && (
            <QuizPage
              student={activeStudent}
              resumeScore={resumeScore}
              onQuizCompleted={(res) => setLatestQuiz(res)}
              onNavigate={setPage}
            />
          )}
          {page === "roadmap" && (
            <RoadmapPage student={activeStudent} onNavigate={setPage} />
          )}
          {page === "interview" && (
            <InterviewPage student={activeStudent} onNavigate={setPage} />
          )}
          {page === "chat" && (
            <ChatPage
              student={activeStudent}
              resumeScore={resumeScore}
              latestQuiz={latestQuiz}
              onNavigate={setPage}
            />
          )}
        </div>
      </main>
    </div>
  );
}
