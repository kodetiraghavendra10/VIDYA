import { useEffect, useState } from "react";
import {
  BookMarked,
  CheckCircle2,
  Circle,
  Clock,
  Loader2,
  Sparkles,
} from "lucide-react";
import { api } from "../api/client";
import { ErrorBanner } from "../components/ErrorBanner";

const STATUS_OPTIONS = [
  { value: "todo", label: "To Do", icon: Circle, style: "bg-navy-tint/70 text-navy/85 border-navy/15" },
  { value: "in_progress", label: "In Progress", icon: Clock, style: "bg-navy-tint/70 text-navy border-navy/20" },
  { value: "done", label: "Done", icon: CheckCircle2, style: "bg-navy-tint/60 text-navy border-navy/20" },
];

export function RoadmapPage({ student, onNavigate }) {
  const [weeks, setWeeks] = useState([]);
  const [numWeeks, setNumWeeks] = useState(6);
  const [loading, setLoading] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!student) return;
    setLoading(true);
    api
      .getRoadmap(student.id)
      .then((rows) => setWeeks(rows || []))
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [student?.id]);

  if (!student) {
    return (
      <div className="card p-10 text-center">
        <p className="text-sm text-navy/70">
          Upload your resume first to generate a personalized learning roadmap.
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

  const handleGenerate = async () => {
    setError("");
    setGenerating(true);
    try {
      const rows = await api.generateRoadmap(student.id, numWeeks);
      setWeeks(rows || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setGenerating(false);
    }
  };

  const handleStatusChange = async (roadmapId, status) => {
    setError("");
    const prev = weeks;
    setWeeks((curr) =>
      curr.map((w) => (w.id === roadmapId ? { ...w, status } : w))
    );
    try {
      await api.updateRoadmapStatus(roadmapId, status);
    } catch (err) {
      setWeeks(prev);
      setError(err.message);
    }
  };

  const doneCount = weeks.filter((w) => w.status === "done").length;
  const pct = weeks.length ? Math.round((doneCount / weeks.length) * 100) : 0;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-navy">
            Learning Roadmap · {student.target_role}
          </h1>
          <p className="text-sm text-navy/60">
            Week-by-week plan built from your verified gaps and latest quiz weak skills.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <select
            value={numWeeks}
            onChange={(e) => setNumWeeks(Number(e.target.value))}
            className="rounded-xl border border-navy/15 bg-white px-3 py-2 text-xs font-semibold text-navy/85 outline-none focus:border-navy/20"
          >
            <option value={4}>4 Weeks</option>
            <option value={6}>6 Weeks</option>
            <option value={8}>8 Weeks</option>
          </select>
          <button
            onClick={handleGenerate}
            disabled={generating}
            className="inline-flex items-center gap-2 rounded-xl bg-navy px-4 py-2 text-xs font-semibold text-white shadow-sm hover:bg-navy-soft disabled:opacity-60"
          >
            {generating ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Sparkles className="h-4 w-4" />
            )}
            {generating
              ? "Generating..."
              : weeks.length > 0
              ? "Regenerate Plan"
              : "Generate Plan"}
          </button>
        </div>
      </div>

      <ErrorBanner message={error} onDismiss={() => setError("")} />

      {loading ? (
        <div className="card p-10 text-center text-sm text-navy/60">
          <Loader2 className="mx-auto mb-2 h-5 w-5 animate-spin text-navy" />
          Loading roadmap...
        </div>
      ) : weeks.length === 0 ? (
        <div className="card p-10 text-center">
          <Sparkles className="mx-auto mb-3 h-8 w-8 text-navy/80" />
          <h2 className="text-base font-bold text-navy">
            Ready to generate your {numWeeks}-week plan?
          </h2>
          <p className="mx-auto mt-1 max-w-md text-sm text-navy/60">
            Click Generate Plan to create tailored weekly topics, concrete
            deliverable milestones, and free learning resources saved to Cloud Firestore.
          </p>
        </div>
      ) : (
        <>
          <div className="card p-5">
            <div className="mb-2 flex items-center justify-between text-xs font-semibold">
              <span className="text-navy/85">
                Overall Progress: {doneCount} of {weeks.length} weeks completed
              </span>
              <span className="font-mono text-navy">{pct}%</span>
            </div>
            <div className="h-2.5 w-full overflow-hidden rounded-full bg-navy-tint/70">
              <div
                className="h-full rounded-full bg-navy transition-all duration-500"
                style={{ width: `${pct}%` }}
              />
            </div>
          </div>

          <div className="space-y-4">
            {weeks.map((w) => (
              <div key={w.id} className="card p-6 transition hover:border-navy/20">
                <div className="flex flex-col gap-4 md:flex-row md:items-start md:justify-between">
                  <div className="space-y-2">
                    <div className="inline-flex items-center gap-2">
                      <span className="rounded-lg bg-navy px-2.5 py-0.5 text-xs font-bold text-white">
                        Week {w.week}
                      </span>
                      <h3 className="text-base font-bold text-navy">
                        {w.topic}
                      </h3>
                    </div>
                    {w.milestone && (
                      <p className="text-sm text-navy/70">
                        <span className="font-semibold text-navy">Milestone:</span>{" "}
                        {w.milestone}
                      </p>
                    )}
                    {w.resources?.length > 0 && (
                      <div className="flex flex-wrap items-center gap-2 pt-1">
                        <BookMarked className="h-3.5 w-3.5 text-navy/45" />
                        {w.resources.map((res, i) => (
                          <span
                            key={i}
                            className="rounded-full bg-navy-tint/70 px-2.5 py-0.5 text-[11px] font-medium text-navy/85"
                          >
                            {res}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>

                  <div className="flex shrink-0 flex-wrap gap-1.5">
                    {STATUS_OPTIONS.map((opt) => {
                      const Icon = opt.icon;
                      const active = w.status === opt.value;
                      return (
                        <button
                          key={opt.value}
                          onClick={() => handleStatusChange(w.id, opt.value)}
                          className={`inline-flex items-center gap-1 rounded-lg border px-2.5 py-1.5 text-xs font-semibold transition ${
                            active
                              ? `${opt.style} ring-2 ring-offset-1 ring-navy/15`
                              : "border-navy/15 bg-white text-navy/60 hover:bg-paper"
                          }`}
                        >
                          <Icon className="h-3.5 w-3.5" />
                          {opt.label}
                        </button>
                      );
                    })}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
