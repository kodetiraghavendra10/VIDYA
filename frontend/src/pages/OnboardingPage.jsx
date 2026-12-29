import { useEffect, useRef, useState } from "react";
import {
  FileText,
  Loader2,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  UploadCloud,
} from "lucide-react";
import { ErrorBanner } from "../components/ErrorBanner";

const OTHER_ROLE = "__other_role__";

export function OnboardingPage({
  streams,
  roles,
  activeStudent,
  defaultName = "",
  onAnalyze,
  loading,
  error,
  onClearError,
  onRetryRoles,
}) {
  const [name, setName] = useState(activeStudent?.name || defaultName || "");
  const [stream, setStream] = useState(activeStudent?.stream || "");
  const [course, setCourse] = useState(activeStudent?.course || "");
  const [year, setYear] = useState(activeStudent?.year || "");
  const [selectedRole, setSelectedRole] = useState(activeStudent?.target_role || "");
  const [customRole, setCustomRole] = useState("");
  const [file, setFile] = useState(null);
  const [dragActive, setDragActive] = useState(false);
  const [localError, setLocalError] = useState("");
  const fileRef = useRef(null);

  // Sync defaults once catalog loads from backend
  useEffect(() => {
    if (!streams || streams.length === 0) return;
    if (!stream || !streams.some((s) => s.name === stream)) {
      const firstStream = streams[0];
      const firstCourse = firstStream.courses[0];
      setStream(firstStream.name);
      setCourse(firstCourse?.name || "");
      setYear(firstCourse?.years?.[0] || "");
      setSelectedRole(firstCourse?.roles?.[0] || "");
    }
  }, [streams, stream]);

  const currentStreamObj = streams.find((s) => s.name === stream) || streams[0];
  const courseOptions = currentStreamObj?.courses || [];
  const currentCourseObj =
    courseOptions.find((c) => c.name === course) || courseOptions[0];
  const yearOptions = currentCourseObj?.years || [];
  const roleOptions = currentCourseObj?.roles || [];

  const handleStreamChange = (nextStream) => {
    setStream(nextStream);
    const sObj = streams.find((s) => s.name === nextStream);
    const firstCourse = sObj?.courses?.[0];
    setCourse(firstCourse?.name || "");
    setYear(firstCourse?.years?.[0] || "");
    setSelectedRole(firstCourse?.roles?.[0] || "");
    setCustomRole("");
  };

  const handleCourseChange = (nextCourse) => {
    setCourse(nextCourse);
    const cObj = courseOptions.find((c) => c.name === nextCourse);
    setYear(cObj?.years?.[0] || "");
    setSelectedRole(cObj?.roles?.[0] || "");
    setCustomRole("");
  };

  const effectiveRoleName =
    selectedRole === OTHER_ROLE ? customRole.trim() : selectedRole;
  const selectedRoleInfo = roles.find((r) => r.name === effectiveRoleName);

  const validateAndSetFile = (candidate) => {
    setLocalError("");
    if (!candidate) return;
    const ext = candidate.name.toLowerCase().split(".").pop();
    if (!["pdf", "docx"].includes(ext)) {
      setLocalError("Only PDF and DOCX files are supported.");
      return;
    }
    if (candidate.size > 5 * 1024 * 1024) {
      setLocalError("File is larger than 5 MB. Please upload a smaller resume.");
      return;
    }
    setFile(candidate);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLocalError("");
    if (!name.trim()) {
      setLocalError("Please enter your full name.");
      return;
    }
    if (!stream || !course || !year) {
      setLocalError("Please select your Stream, Course/Branch, and Year.");
      return;
    }
    if (!effectiveRoleName) {
      setLocalError("Please select a Target Role or type your custom role.");
      return;
    }
    if (!file) {
      setLocalError("Please upload your PDF or DOCX resume.");
      return;
    }
    await onAnalyze({
      file,
      name: name.trim(),
      stream,
      course,
      branch: course,
      year,
      targetRole: effectiveRoleName,
    });
  };

  return (
    <div className="mx-auto max-w-4xl space-y-6 animate-fade-in">
      <div className="rounded-3xl bg-gradient-to-br from-navy via-navy-soft to-navy-deep p-8 text-white shadow-lg">
        <h1 className="text-3xl font-extrabold tracking-tight sm:text-4xl">
          Turn your resume into a verified career plan.
        </h1>
        <p className="mt-2 max-w-2xl text-sm text-paper/80 leading-relaxed">
          Upload a PDF or DOCX resume. Every skill is checked against your exact
          resume lines, internships/training/lab work count like projects, and
          quizzes, roadmaps, and mock interviews strictly follow your chosen role.
        </p>
        <div className="mt-5 flex flex-wrap gap-4 text-xs text-paper/80">
          <span className="inline-flex items-center gap-1.5">
            <ShieldCheck className="h-4 w-4 text-paper/85" />
            Zero invented skills
          </span>
          <span className="inline-flex items-center gap-1.5">
            <ShieldCheck className="h-4 w-4 text-paper/85" />
            Non-coding roles stay non-coding
          </span>
          <span className="inline-flex items-center gap-1.5">
            <ShieldCheck className="h-4 w-4 text-paper/85" />
            Official licence & exam notes
          </span>
        </div>
      </div>

      <ErrorBanner
        message={localError || error}
        onDismiss={() => {
          setLocalError("");
          onClearError();
        }}
      />

      <form onSubmit={handleSubmit} className="card space-y-6 p-6 sm:p-8">
        <div>
          <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-navy/70">
            Full Name
          </label>
          <input
            type="text"
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="e.g., Priya Nair"
            className="w-full rounded-xl border border-navy/15 px-3.5 py-2.5 text-sm outline-none transition focus:border-navy/20 focus:ring-2 focus:ring-navy/15"
            required
          />
        </div>

        {/* Dependent Dropdowns: Stream > Course/Branch > Year > Target Role */}
        <div className="grid gap-5 sm:grid-cols-2">
          <div>
            <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-navy/70">
              1. Stream
            </label>
            <select
              value={stream}
              onChange={(e) => handleStreamChange(e.target.value)}
              disabled={streams.length === 0}
              className="w-full rounded-xl border border-navy/15 bg-white px-3.5 py-2.5 text-sm font-medium outline-none transition focus:border-navy/20 focus:ring-2 focus:ring-navy/15 disabled:bg-navy-tint/70 disabled:text-navy/60"
              required
            >
              {streams.length === 0 ? (
                <option value="">Loading streams...</option>
              ) : (
                streams.map((s) => (
                  <option key={s.name} value={s.name}>
                    {s.name}
                  </option>
                ))
              )}
            </select>
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-navy/70">
              2. Course / Branch
            </label>
            <select
              value={course}
              onChange={(e) => handleCourseChange(e.target.value)}
              disabled={courseOptions.length === 0}
              className="w-full rounded-xl border border-navy/15 bg-white px-3.5 py-2.5 text-sm outline-none transition focus:border-navy/20 focus:ring-2 focus:ring-navy/15 disabled:bg-navy-tint/70 disabled:text-navy/60"
              required
            >
              {courseOptions.map((c) => (
                <option key={c.name} value={c.name}>
                  {c.name} ({c.duration_years} yrs)
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-navy/70">
              3. Year of Study
            </label>
            <select
              value={year}
              onChange={(e) => setYear(e.target.value)}
              disabled={yearOptions.length === 0}
              className="w-full rounded-xl border border-navy/15 bg-white px-3.5 py-2.5 text-sm outline-none transition focus:border-navy/20 focus:ring-2 focus:ring-navy/15 disabled:bg-navy-tint/70 disabled:text-navy/60"
              required
            >
              {yearOptions.map((y) => (
                <option key={y} value={y}>
                  {y}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-navy/70">
              4. Target Role
            </label>
            <select
              value={selectedRole}
              onChange={(e) => setSelectedRole(e.target.value)}
              disabled={roleOptions.length === 0}
              className="w-full rounded-xl border border-navy/15 bg-white px-3.5 py-2.5 text-sm outline-none transition focus:border-navy/20 focus:ring-2 focus:ring-navy/15 disabled:bg-navy-tint/70 disabled:text-navy/60"
              required
            >
              {roleOptions.length === 0 ? (
                <option value="">No roles loaded — start backend & retry</option>
              ) : (
                <>
                  {roleOptions.map((r) => (
                    <option key={r} value={r}>
                      {r}
                    </option>
                  ))}
                  <option value={OTHER_ROLE}>Other role (Enter manually)</option>
                </>
              )}
            </select>
            {selectedRole === OTHER_ROLE && (
              <input
                type="text"
                value={customRole}
                onChange={(e) => setCustomRole(e.target.value)}
                placeholder="Type your target role (e.g., Hospital Sales, Formulation R&D)"
                className="mt-2 w-full rounded-xl border border-navy/20 px-3.5 py-2 text-sm outline-none transition focus:border-navy/20 focus:ring-2 focus:ring-navy/15 animate-fade-in"
                required
              />
            )}
            {streams.length === 0 && onRetryRoles && (
              <button
                type="button"
                onClick={onRetryRoles}
                className="mt-1.5 inline-flex items-center gap-1 text-xs font-semibold text-navy hover:text-navy"
              >
                <RefreshCw className="h-3 w-3" />
                Retry loading streams & roles
              </button>
            )}
          </div>
        </div>

        {selectedRoleInfo && (
          <div className="rounded-xl border border-navy/20 bg-navy-tint/60 px-4 py-3 text-xs text-navy/85 animate-fade-in">
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-semibold text-navy">
                {selectedRoleInfo.name} rubric:
              </span>
              <span>{selectedRoleInfo.core_skills.join(", ")}</span>
              {!selectedRoleInfo.requires_coding && (
                <span className="rounded-full bg-navy-tint px-2 py-0.5 text-[10px] font-bold text-navy">
                  Non-coding track
                </span>
              )}
            </div>
            {selectedRoleInfo.license_requirements?.length > 0 && (
              <p className="mt-1.5 text-[11px] text-navy">
                Licence / Exam note: {selectedRoleInfo.license_requirements[0].name} — verify with the official body.
              </p>
            )}
          </div>
        )}

        <div>
          <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-navy/70">
            Resume File (PDF or DOCX, max 5 MB)
          </label>
          <div
            onDragOver={(e) => {
              e.preventDefault();
              setDragActive(true);
            }}
            onDragLeave={() => setDragActive(false)}
            onDrop={(e) => {
              e.preventDefault();
              setDragActive(false);
              validateAndSetFile(e.dataTransfer.files?.[0]);
            }}
            onClick={() => fileRef.current?.click()}
            className={`flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed px-6 py-10 text-center transition ${
              dragActive
                ? "border-navy/20 bg-navy-tint/60"
                : file
                ? "border-navy/20 bg-navy-tint/60"
                : "border-navy/15 bg-paper hover:border-navy/20 hover:bg-navy-tint/60"
            }`}
          >
            <input
              ref={fileRef}
              type="file"
              accept=".pdf,.docx"
              className="hidden"
              onChange={(e) => validateAndSetFile(e.target.files?.[0])}
            />
            {file ? (
              <>
                <div className="mb-2 rounded-xl bg-navy-tint p-3 text-navy">
                  <FileText className="h-6 w-6" />
                </div>
                <p className="text-sm font-semibold text-navy">{file.name}</p>
                <p className="mt-1 text-xs text-navy/60">
                  {(file.size / 1024).toFixed(1)} KB — click to choose a different file
                </p>
              </>
            ) : (
              <>
                <div className="mb-2 rounded-xl bg-navy-tint p-3 text-navy">
                  <UploadCloud className="h-6 w-6" />
                </div>
                <p className="text-sm font-semibold text-navy">
                  Drag & drop your resume here, or click to browse
                </p>
                <p className="mt-1 text-xs text-navy/60">
                  Supports text-based PDF and DOCX resumes
                </p>
              </>
            )}
          </div>
        </div>

        <button
          type="submit"
          disabled={loading}
          className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-navy px-6 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-navy-soft disabled:cursor-not-allowed disabled:opacity-60"
        >
          {loading ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin" />
              Parsing, verifying evidence & scoring...
            </>
          ) : (
            <>
              <Sparkles className="h-4 w-4" />
              Analyze Resume & Build Plan
            </>
          )}
        </button>
      </form>
    </div>
  );
}
