export function getResumeStrength(score) {
  if (score === null || score === undefined) {
    return {
      label: "Not analyzed",
      barColor: "bg-slate-300",
      badgeClass: "bg-navy-tint/70 text-navy/70",
      textClass: "text-navy/60",
      pct: 0,
    };
  }
  const safe = Math.max(0, Math.min(100, Number(score) || 0));
  if (safe >= 85) {
    return {
      label: "Excellent",
      barColor: "bg-navy",
      badgeClass: "bg-navy-tint/60 text-navy border border-navy/20",
      textClass: "text-navy",
      pct: safe,
    };
  }
  if (safe >= 70) {
    return {
      label: "Strong",
      barColor: "bg-navy",
      badgeClass: "bg-navy-tint/60 text-navy border border-navy/20",
      textClass: "text-navy",
      pct: safe,
    };
  }
  if (safe >= 50) {
    return {
      label: "Good",
      barColor: "bg-navy-soft",
      badgeClass: "bg-navy-tint/60 text-navy border border-navy/20",
      textClass: "text-navy",
      pct: safe,
    };
  }
  if (safe >= 30) {
    return {
      label: "Fair",
      barColor: "bg-navy-muted",
      badgeClass: "bg-navy-tint/70 text-navy border border-navy/20",
      textClass: "text-navy-soft",
      pct: safe,
    };
  }
  return {
    label: "Needs Work",
    barColor: "bg-rose-500",
    badgeClass: "bg-rose-50 text-rose-700 border border-rose-200",
    textClass: "text-rose-700",
    pct: safe,
  };
}
