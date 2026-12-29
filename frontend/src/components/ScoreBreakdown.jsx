import { getResumeStrength } from "./resumeStrength";

const METRICS = [
  { key: "role_skill_match", label: "Role Skill Match", max: 50, color: "bg-navy" },
  { key: "projects", label: "Projects, Internships & Lab Work", max: 25, color: "bg-navy-soft" },
  { key: "education", label: "Education", max: 10, color: "bg-navy" },
  { key: "results_and_clarity", label: "Measurable Results & Clarity", max: 15, color: "bg-navy-muted" },
];

export function ScoreBreakdown({ breakdown }) {
  const total = breakdown.total ?? 0;
  const strength = getResumeStrength(total);
  const ringColor =
    total >= 85
      ? "text-navy"
      : total >= 70
      ? "text-navy"
      : total >= 50
      ? "text-navy-soft"
      : total >= 30
      ? "text-navy-muted"
      : "text-rose-500";

  const radius = 52;
  const circumference = 2 * Math.PI * radius;
  const dashOffset = circumference - (total / 100) * circumference;

  return (
    <div className="card p-6">
      <div className="flex flex-col gap-6 sm:flex-row sm:items-center">
        <div className="relative flex h-36 w-36 shrink-0 items-center justify-center self-center sm:self-auto">
          <svg className="h-36 w-36 -rotate-90" viewBox="0 0 128 128">
            <circle
              cx="64"
              cy="64"
              r={radius}
              strokeWidth="12"
              className="fill-none stroke-navy/10"
            />
            <circle
              cx="64"
              cy="64"
              r={radius}
              strokeWidth="12"
              strokeLinecap="round"
              strokeDasharray={circumference}
              strokeDashoffset={dashOffset}
              className={`fill-none stroke-current transition-all duration-700 ${ringColor}`}
            />
          </svg>
          <div className="absolute text-center">
            <div className="text-3xl font-extrabold tracking-tight text-navy">
              {total}
            </div>
            <div className="text-xs font-medium text-navy/60">/ 100</div>
          </div>
        </div>

        <div className="flex-1 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-lg font-bold text-navy">Resume Score</h2>
              <p className="text-xs text-navy/60">
                Computed deterministically in Python (50 / 25 / 10 / 15 rubric)
              </p>
            </div>
            <span className={`rounded-full px-3 py-1 text-xs font-semibold ${strength.badgeClass}`}>
              Resume Strength: {strength.label}
            </span>
          </div>

          <div className="space-y-3">
            {METRICS.map((m) => {
              const value = breakdown[m.key] ?? 0;
              const pct = Math.min(100, Math.round((value / m.max) * 100));
              return (
                <div key={m.key}>
                  <div className="mb-1 flex items-center justify-between text-xs font-medium">
                    <span className="text-navy/85">{m.label}</span>
                    <span className="font-mono text-navy">
                      {value} / {m.max}
                    </span>
                  </div>
                  <div className="h-2.5 w-full overflow-hidden rounded-full bg-navy-tint/70">
                    <div
                      className={`h-full rounded-full transition-all duration-700 ${m.color}`}
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </div>

      {breakdown.notes?.length > 0 && (
        <div className="mt-5 grid gap-2 border-t border-navy/15 pt-4 sm:grid-cols-2">
          {breakdown.notes.map((note, idx) => (
            <div
              key={idx}
              className="rounded-lg bg-paper px-3 py-2 text-xs text-navy/70"
            >
              {note}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
