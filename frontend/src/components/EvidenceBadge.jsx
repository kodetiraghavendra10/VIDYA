import { CheckCircle2 } from "lucide-react";

export function EvidenceBadge({ skill, evidenceLine }) {
  return (
    <div className="group relative inline-flex">
      <span className="inline-flex cursor-help items-center gap-1.5 rounded-full border border-navy/20 bg-navy-tint/60 px-3 py-1 text-xs font-medium text-navy transition hover:border-navy/20 hover:bg-navy-tint">
        <CheckCircle2 className="h-3.5 w-3.5 text-navy" />
        {skill}
      </span>
      <div className="pointer-events-none absolute bottom-full left-1/2 z-30 mb-2 hidden w-72 -translate-x-1/2 rounded-xl border border-navy/15 bg-navy px-3 py-2 text-left text-xs text-slate-100 shadow-xl group-hover:block">
        <div className="mb-1 font-semibold uppercase tracking-wide text-paper/90">
          Verified Resume Line
        </div>
        <div className="font-mono leading-relaxed text-slate-200">
          "{evidenceLine}"
        </div>
      </div>
    </div>
  );
}
