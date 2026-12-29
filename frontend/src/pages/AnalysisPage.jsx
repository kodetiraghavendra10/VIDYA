import {
  AlertTriangle,
  ArrowRight,
  BookOpen,
  Compass,
  FolderGit2,
  GraduationCap,
  HelpCircle,
  MessageSquareText,
  Mic,
  ShieldCheck,
  Target,
} from "lucide-react";
import { EvidenceBadge } from "../components/EvidenceBadge";
import { ScoreBreakdown } from "../components/ScoreBreakdown";

export function AnalysisPage({ analysis, onNavigate }) {

  if (!analysis) {
    return (
      <div className="card p-10 text-center">
        <p className="text-sm text-navy/70">
          Upload a resume first to view your evidence-verified analysis.
        </p>
        <button
          onClick={() => onNavigate("onboarding")}
          className="mt-4 inline-flex items-center gap-2 rounded-xl bg-navy px-4 py-2 text-sm font-semibold text-white hover:bg-navy-soft"
        >
          Go to Upload
        </button>
      </div>
    );
  }

  const {
    output,
    stream,
    course,
    role_domain,
    requires_coding,
    score_breakdown,
    verified_skills,
    projects,
    education,
    suggestion_details,
    follow_up_questions,
    career_recommendations,
    license_requirements,
    warnings,
  } = analysis;

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="mb-1 flex flex-wrap items-center gap-2 text-xs">
            {(stream || course) && (
              <span className="rounded-full bg-navy/10 px-2.5 py-0.5 font-semibold text-navy/85">
                {[stream, course].filter(Boolean).join(" · ")}
              </span>
            )}
            {role_domain && (
              <span
                className={`rounded-full px-2.5 py-0.5 font-semibold ${
                  requires_coding
                    ? "bg-navy-tint/60 text-navy"
                    : "bg-navy-tint/60 text-navy"
                }`}
              >
                {requires_coding ? "Technical / Coding Track" : "Non-Coding Track"}
              </span>
            )}
          </div>
          <h1 className="text-2xl font-bold text-navy">
            Resume Analysis · {output.target_role}
          </h1>
          <p className="text-sm text-navy/60">
            Hover any verified skill badge to inspect the exact resume line proving it.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            onClick={() => onNavigate("quiz")}
            className="inline-flex items-center gap-1.5 rounded-xl border border-navy/15 bg-white px-3.5 py-2 text-xs font-semibold text-navy/85 shadow-sm hover:bg-paper"
          >
            Take Skill Quiz
            <ArrowRight className="h-3.5 w-3.5" />
          </button>
          <button
            onClick={() => onNavigate("interview")}
            className="inline-flex items-center gap-1.5 rounded-xl border border-navy/20 bg-navy-tint/60 px-3.5 py-2 text-xs font-semibold text-navy shadow-sm hover:bg-navy-tint"
          >
            <Mic className="h-3.5 w-3.5" />
            Mock Interview
          </button>
          <button
            onClick={() => onNavigate("roadmap")}
            className="inline-flex items-center gap-1.5 rounded-xl bg-navy px-3.5 py-2 text-xs font-semibold text-white shadow-sm hover:bg-navy-soft"
          >
            Open Learning Plan
            <ArrowRight className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>

      {warnings?.length > 0 && (
        <div className="rounded-xl border border-navy/20 bg-navy-tint/70 px-4 py-3 text-xs text-navy">
          {warnings.join(" ")}
        </div>
      )}

      <ScoreBreakdown breakdown={score_breakdown} />

      {license_requirements?.length > 0 && (
        <div className="card border-navy/20 bg-navy-tint/70 p-5">
          <div className="mb-3 flex items-center gap-2">
            <ShieldCheck className="h-4 w-4 text-navy-soft" />
            <h3 className="text-sm font-bold text-navy">
              Licences, Registrations & Exams to Check
            </h3>
          </div>
          <div className="grid gap-3 md:grid-cols-2">
            {license_requirements.map((lr, idx) => (
              <div
                key={idx}
                className="rounded-xl border border-navy/20 bg-white/90 p-3.5 text-xs"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-bold text-navy">{lr.name}</span>
                  <span
                    className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                      lr.required
                        ? "bg-rose-100 text-rose-800"
                        : "bg-navy-tint/70 text-navy/85"
                    }`}
                  >
                    {lr.required ? "Required" : "Optional / Recommended"}
                  </span>
                </div>
                <p className="mt-1.5 leading-relaxed text-navy/70">
                  {lr.note}
                </p>
              </div>
            ))}
          </div>
          <p className="mt-3 text-[11px] font-medium text-navy">
            Disclaimer: Rules and exam eligibility change periodically — always verify with the official body.
          </p>
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="card p-6">
          <div className="mb-3 flex items-center gap-2">
            <Target className="h-4 w-4 text-navy" />
            <h3 className="font-bold text-navy">
              Verified Skills ({verified_skills.length})
            </h3>
          </div>
          {verified_skills.length === 0 ? (
            <p className="text-sm text-navy/60">No verified skills extracted yet.</p>
          ) : (
            <div className="flex flex-wrap gap-2">
              {verified_skills.map((s) => (
                <EvidenceBadge
                  key={s.skill}
                  skill={s.skill}
                  evidenceLine={s.evidence_line}
                />
              ))}
            </div>
          )}
          <div className="mt-4 border-t border-navy/15 pt-3 text-xs text-navy/60">
            Matched target-role skills:{" "}
            <span className="font-semibold text-navy">
              {output.matched_skills.join(", ") || "None yet"}
            </span>
          </div>
        </div>

        <div className="card p-6">
          <div className="mb-3 flex items-center gap-2">
            <AlertTriangle className="h-4 w-4 text-navy-muted" />
            <h3 className="font-bold text-navy">
              Missing {output.target_role} Skills ({output.missing_skills.length})
            </h3>
          </div>
          {output.missing_skills.length === 0 ? (
            <p className="text-sm text-navy">
              Awesome! All target-role skills appear in your resume.
            </p>
          ) : (
            <div className="flex flex-wrap gap-2">
              {output.missing_skills.map((skill) => (
                <span
                  key={skill}
                  className="rounded-full border border-navy/20 bg-navy-tint/70 px-3 py-1 text-xs font-medium text-navy"
                >
                  {skill}
                </span>
              ))}
            </div>
          )}
        </div>
      </div>

      <div className="card p-6">
        <div className="mb-4 flex items-center gap-2">
          <BookOpen className="h-4 w-4 text-navy" />
          <h3 className="font-bold text-navy">
            Grounded Suggestions ({suggestion_details.length})
          </h3>
        </div>
        <div className="grid gap-3 md:grid-cols-2">
          {suggestion_details.map((sug, idx) => (
            <div
              key={idx}
              className="rounded-xl border border-navy/15 bg-paper p-4"
            >
              <p className="text-sm font-medium text-navy">{sug.text}</p>
              <div className="mt-2 flex items-start gap-2 text-xs">
                <span
                  className={`shrink-0 rounded-md px-2 py-0.5 font-semibold ${
                    sug.anchor_type === "resume_line"
                      ? "bg-navy-tint text-navy"
                      : "bg-navy-tint text-navy"
                  }`}
                >
                  {sug.anchor_type === "resume_line" ? "Resume line" : "Missing skill"}
                </span>
                <span className="font-mono text-navy/70 break-words">
                  {sug.anchor_value}
                </span>
              </div>
            </div>
          ))}
        </div>
      </div>

      {follow_up_questions?.length > 0 && (
        <div className="card border-navy/20 bg-navy-tint/60 p-6">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <HelpCircle className="h-4 w-4 text-navy" />
              <h3 className="font-bold text-navy">
                Follow-up Questions (where your resume needs more detail)
              </h3>
            </div>
            <button
              onClick={() => onNavigate("chat")}
              className="inline-flex items-center gap-1.5 rounded-lg bg-navy px-3 py-1.5 text-xs font-semibold text-white hover:bg-navy-soft"
            >
              <MessageSquareText className="h-3.5 w-3.5" />
              Answer in Mentor Chat
            </button>
          </div>
          <ul className="space-y-2 text-sm text-navy">
            {follow_up_questions.map((q, idx) => (
              <li
                key={idx}
                className="flex gap-2 rounded-lg bg-white/80 px-3.5 py-2.5 border border-navy/20"
              >
                <span className="font-bold text-navy">{idx + 1}.</span>
                <span>{q}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="card p-6">
          <div className="mb-3 flex items-center gap-2">
            <FolderGit2 className="h-4 w-4 text-navy-soft" />
            <h3 className="font-bold text-navy">
              Projects, Internships & Lab Work ({projects.length})
            </h3>
          </div>
          {projects.length === 0 ? (
            <p className="text-sm text-navy/60">
              No projects verified from the uploaded resume.
            </p>
          ) : (
            <div className="space-y-3">
              {projects.map((p, idx) => (
                <div key={idx} className="rounded-xl border border-navy/15 p-4">
                  <div className="font-semibold text-navy">{p.title}</div>
                  <p className="mt-1 text-xs text-navy/70">{p.description}</p>
                  {p.technologies?.length > 0 && (
                    <div className="mt-2 flex flex-wrap gap-1.5">
                      {p.technologies.map((t) => (
                        <span
                          key={t}
                          className="rounded-md bg-navy-tint/70 px-2 py-0.5 text-[11px] font-medium text-navy/85"
                        >
                          {t}
                        </span>
                      ))}
                    </div>
                  )}
                  <div className="mt-2 font-mono text-[11px] text-navy/60">
                    Evidence: "{p.evidence_line}"
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="card p-6">
          <div className="mb-3 flex items-center gap-2">
            <GraduationCap className="h-4 w-4 text-navy" />
            <h3 className="font-bold text-navy">
              Verified Education ({education.length})
            </h3>
          </div>
          {education.length === 0 ? (
            <p className="text-sm text-navy/60">
              No education entries verified from the uploaded resume.
            </p>
          ) : (
            <div className="space-y-3">
              {education.map((e, idx) => (
                <div key={idx} className="rounded-xl border border-navy/15 p-4">
                  <div className="font-semibold text-navy">{e.degree}</div>
                  <div className="mt-1 text-xs text-navy/70">
                    {[e.institution, e.year, e.score].filter(Boolean).join(" · ")}
                  </div>
                  <div className="mt-2 font-mono text-[11px] text-navy/60">
                    Evidence: "{e.evidence_line}"
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      <div className="card p-6">
        <div className="mb-4 flex items-center gap-2">
          <Compass className="h-4 w-4 text-navy" />
          <h3 className="font-bold text-navy">
            Career Recommendations (Grounded in Verified Resume)
          </h3>
        </div>
        <div className="grid gap-4 md:grid-cols-2">
          {career_recommendations.map((rec) => (
            <div
              key={rec.role}
              className={`rounded-xl border p-4 ${
                rec.role === output.target_role
                  ? "border-navy/20 bg-navy-tint/60"
                  : "border-navy/15"
              }`}
            >
              <div className="flex items-center justify-between gap-2">
                <div className="font-bold text-navy">{rec.role}</div>
                <span className="rounded-full bg-navy-tint px-2.5 py-0.5 text-xs font-bold text-navy">
                  {rec.fit_score}% match
                </span>
              </div>
              <p className="mt-2 text-xs leading-relaxed text-navy/70">
                {rec.reason}
              </p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
