import { useEffect, useState } from "react";
import { AnimatePresence, MotionConfig, motion } from "framer-motion";
import {
  ArrowRight,
  Compass,
  FileText,
  GraduationCap,
  Map,
  Menu,
  MessageSquare,
  Mic,
  Moon,
  Sun,
  X,
} from "lucide-react";

const EASE_CLASSIC = [0.22, 1, 0.36, 1];

const STEPS = [
  {
    roman: "I",
    title: "Upload",
    description:
      "Share your PDF or DOCX resume. Education, internships, lab work, and projects are read accurately.",
  },
  {
    roman: "II",
    title: "Assess",
    description:
      "Take a concise, role-matched skill check designed strictly for your field — never generic templates.",
  },
  {
    roman: "III",
    title: "Compare",
    description:
      "See exactly where your profile aligns with your target role and where verifiable evidence is missing.",
  },
  {
    roman: "IV",
    title: "Learn",
    description:
      "Follow a structured week-by-week plan with milestones, mentor guidance, and interview practice.",
  },
];

const CAREER_TRACKS = {
  Pharmacy: {
    subtitle: "D.Pharm · B.Pharm · Pharm.D",
    roles: [
      { title: "Hospital Pharmacist", note: "Safe dispensing, counseling, and ward support" },
      { title: "QA", note: "GMP systems, SOP review, audits, and CAPA" },
      { title: "QC", note: "GLP testing, HPLC, spectroscopy, and assay checks" },
      { title: "Pharmacovigilance", note: "ADR reporting, ICSR processing, and drug safety" },
      { title: "Regulatory Affairs", note: "Dossiers, CTD/eCTD, labeling, and compliance" },
      { title: "Medical Coding", note: "ICD-10-CM, CPT, HCPCS, and clinical chart review" },
      { title: "Clinical Research", note: "ICH-GCP trials, consent workflows, and monitoring" },
    ],
  },
  Engineering: {
    subtitle: "CSE / IT · ECE · EEE · Mechanical · Civil",
    roles: [
      { title: "Frontend", note: "Responsive interfaces, accessibility, and web craft" },
      { title: "Data Analyst", note: "SQL, dashboards, statistics, and decision insights" },
      { title: "Embedded", note: "Microcontrollers, firmware, and serial protocols" },
      { title: "VLSI", note: "RTL design, Verilog, FSMs, and timing analysis" },
      { title: "Electrical Design", note: "Load schedules, SLDs, cable sizing, and AutoCAD" },
      { title: "CAD", note: "3D modeling, engineering drawings, and GD&T" },
      { title: "Site Engineer", note: "Execution, material quality, BBS, and site safety" },
    ],
  },
  Degree: {
    subtitle: "B.Com · BCA · B.Sc · BBA · BA",
    roles: [
      { title: "Accountant", note: "Ledgers, reconciliations, Tally, and financial closes" },
      { title: "Financial Analyst", note: "Statements, ratios, budgets, and forecasting" },
      { title: "Web Developer", note: "Clean, reliable websites built for real audiences" },
      { title: "Lab Analyst", note: "Wet chemistry, calibration, GLP, and lab safety" },
      { title: "HR", note: "Recruitment, onboarding, and employee coordination" },
      { title: "Digital Marketing", note: "Campaign strategy, SEO, content, and analytics" },
      { title: "Content Writer", note: "Research, editorial clarity, copywriting, and storytelling" },
    ],
  },
};

const TRACK_NAMES = Object.keys(CAREER_TRACKS);

const FEATURES = [
  {
    icon: FileText,
    eyebrow: "01",
    title: "Resume Score",
    description:
      "A clear, rule-based score weighing role skill fit, practical projects or training, education, and measurable clarity — with line-by-line transparency.",
    featured: true,
  },
  {
    icon: Compass,
    eyebrow: "02",
    title: "Career Advice",
    description:
      "Grounded role comparisons and licensing checkpoints tailored to your degree, helping you verify requirements with official bodies early.",
  },
  {
    icon: Map,
    eyebrow: "03",
    title: "Roadmap",
    description:
      "A calm week-by-week learning plan prioritized around your real gaps, complete with concrete deliverables and status tracking.",
  },
  {
    icon: MessageSquare,
    eyebrow: "04",
    title: "Mentor Chat",
    description:
      "Ask thoughtful questions anytime. Conversations stay grounded in your verified resume, quiz performance, and active roadmap.",
  },
  {
    icon: Mic,
    eyebrow: "05",
    title: "Mock Interview",
    description:
      "Practice realistic, domain-accurate questions — with structured feedback, strengths, improvements, and sample answers.",
  },
];

function BrandLogo({ inverse = false }) {
  return (
    <a href="#top" className="group inline-flex items-center gap-3 focus:outline-none">
      <span
        className={`flex h-9 w-9 items-center justify-center rounded-md border transition-colors duration-300 ${
          inverse
            ? "border-brass-soft/50 bg-navy-soft text-brass-soft"
            : "border-navy/15 bg-navy text-brass-soft dark:border-brass-soft/40 dark:bg-navy-soft"
        }`}
      >
        <GraduationCap className="h-[19px] w-[19px]" strokeWidth={1.75} />
      </span>
      <span className="flex flex-col leading-none">
        <span
          className={`font-serif text-[22px] font-semibold tracking-tight ${
            inverse ? "text-paper" : "text-navy dark:text-paper"
          }`}
        >
          VidyaGuide
        </span>
        <span
          className={`mt-0.5 text-[10px] font-semibold uppercase tracking-[0.2em] ${
            inverse ? "text-brass-soft" : "text-brass dark:text-brass-soft"
          }`}
        >
          Career Guide
        </span>
      </span>
    </a>
  );
}

export default function App() {
  const [dark, setDark] = useState(() => {
    if (typeof window === "undefined") return false;
    const saved = window.localStorage.getItem("vg-theme");
    if (saved) return saved === "dark";
    return window.matchMedia?.("(prefers-color-scheme: dark)").matches ?? false;
  });
  const [activeTrack, setActiveTrack] = useState("Pharmacy");
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  useEffect(() => {
    const root = document.documentElement;
    root.classList.toggle("dark", dark);
    window.localStorage.setItem("vg-theme", dark ? "dark" : "light");
  }, [dark]);

  return (
    <MotionConfig reducedMotion="user">
      <div
        id="top"
        className="min-h-screen bg-paper text-navy transition-colors duration-300 dark:bg-navy-deep dark:text-paper"
      >
        {/* ---------------------------------------------------------------- */}
        {/* 1. Navbar                                                        */}
        {/* ---------------------------------------------------------------- */}
        <header className="sticky top-0 z-40 border-b border-navy/10 bg-paper/90 backdrop-blur-md transition-colors duration-300 dark:border-paper/10 dark:bg-navy-deep/90">
          <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4 lg:px-10">
            <BrandLogo />

            <nav className="hidden items-center gap-8 md:flex" aria-label="Primary">
              <a
                href="#how-it-works"
                className="text-sm font-medium text-navy/75 transition-colors hover:text-oxblood dark:text-paper/75 dark:hover:text-brass-soft"
              >
                How it works
              </a>
              <a
                href="#careers"
                className="text-sm font-medium text-navy/75 transition-colors hover:text-oxblood dark:text-paper/75 dark:hover:text-brass-soft"
              >
                Careers
              </a>
              <span className="h-4 w-px bg-navy/15 dark:bg-paper/20" aria-hidden="true" />
              <button
                type="button"
                onClick={() => setDark((prev) => !prev)}
                className="inline-flex h-9 w-9 items-center justify-center rounded-md border border-navy/15 text-navy/75 transition-colors hover:border-brass hover:text-navy dark:border-paper/20 dark:text-paper/80 dark:hover:border-brass-soft dark:hover:text-paper"
                aria-label={dark ? "Switch to light mode" : "Switch to dark mode"}
              >
                {dark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
              </button>
              <a
                href="#cta"
                className="text-sm font-semibold text-navy transition-colors hover:text-oxblood dark:text-paper dark:hover:text-brass-soft"
              >
                Sign in
              </a>
              <a
                href="#cta"
                className="rounded-md bg-oxblood px-4 py-2 text-sm font-semibold text-paper shadow-sm transition-colors hover:bg-oxblood-hover dark:bg-brass-soft dark:text-navy-deep dark:hover:bg-brass"
              >
                Register
              </a>
            </nav>

            <div className="flex items-center gap-2 md:hidden">
              <button
                type="button"
                onClick={() => setDark((prev) => !prev)}
                className="inline-flex h-9 w-9 items-center justify-center rounded-md border border-navy/15 text-navy/80 dark:border-paper/20 dark:text-paper/80"
                aria-label={dark ? "Switch to light mode" : "Switch to dark mode"}
              >
                {dark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
              </button>
              <button
                type="button"
                onClick={() => setMobileMenuOpen((prev) => !prev)}
                className="inline-flex h-9 w-9 items-center justify-center rounded-md border border-navy/15 text-navy dark:border-paper/20 dark:text-paper"
                aria-label="Toggle navigation menu"
                aria-expanded={mobileMenuOpen}
              >
                {mobileMenuOpen ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
              </button>
            </div>
          </div>

          <AnimatePresence>
            {mobileMenuOpen && (
              <motion.div
                initial={{ opacity: 0, height: 0 }}
                animate={{ opacity: 1, height: "auto" }}
                exit={{ opacity: 0, height: 0 }}
                transition={{ duration: 0.25, ease: EASE_CLASSIC }}
                className="overflow-hidden border-t border-navy/10 bg-paper md:hidden dark:border-paper/10 dark:bg-navy-deep"
              >
                <div className="flex flex-col gap-1 px-6 py-4">
                  <a
                    href="#how-it-works"
                    onClick={() => setMobileMenuOpen(false)}
                    className="rounded-md px-2 py-2.5 text-sm font-medium text-navy/85 hover:bg-navy/5 dark:text-paper/85 dark:hover:bg-paper/10"
                  >
                    How it works
                  </a>
                  <a
                    href="#careers"
                    onClick={() => setMobileMenuOpen(false)}
                    className="rounded-md px-2 py-2.5 text-sm font-medium text-navy/85 hover:bg-navy/5 dark:text-paper/85 dark:hover:bg-paper/10"
                  >
                    Careers
                  </a>
                  <div className="mt-2 flex items-center gap-3 border-t border-navy/10 pt-3 dark:border-paper/10">
                    <a
                      href="#cta"
                      onClick={() => setMobileMenuOpen(false)}
                      className="flex-1 rounded-md border border-navy/20 py-2 text-center text-sm font-semibold text-navy dark:border-paper/25 dark:text-paper"
                    >
                      Sign in
                    </a>
                    <a
                      href="#cta"
                      onClick={() => setMobileMenuOpen(false)}
                      className="flex-1 rounded-md bg-oxblood py-2 text-center text-sm font-semibold text-paper dark:bg-brass-soft dark:text-navy-deep"
                    >
                      Register
                    </a>
                  </div>
                </div>
              </motion.div>
            )}
          </AnimatePresence>
        </header>

        <main>
          {/* -------------------------------------------------------------- */}
          {/* 2. Hero                                                        */}
          {/* -------------------------------------------------------------- */}
          <section className="relative overflow-hidden">
            {/* Subtle architectural brass hairline grid */}
            <div
              className="pointer-events-none absolute inset-x-0 top-0 h-px paper-rule"
              aria-hidden="true"
            />
            <div className="mx-auto max-w-4xl px-6 py-24 text-center sm:py-32 lg:px-10 lg:py-36">
              <motion.div
                initial={{ opacity: 0, y: 12 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.55, ease: EASE_CLASSIC }}
                className="mb-7 inline-flex items-center gap-3 text-xs font-semibold uppercase tracking-[0.24em] text-brass dark:text-brass-soft"
              >
                <span className="h-px w-8 bg-brass/70 dark:bg-brass-soft/60" aria-hidden="true" />
                Academic & Career Mentorship
                <span className="h-px w-8 bg-brass/70 dark:bg-brass-soft/60" aria-hidden="true" />
              </motion.div>

              <motion.h1
                initial={{ opacity: 0, y: 18 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.7, delay: 0.08, ease: EASE_CLASSIC }}
                className="font-serif text-[2.9rem] font-semibold leading-[1.06] tracking-[-0.02em] text-navy sm:text-6xl lg:text-[4.75rem] dark:text-paper"
              >
                Your resume today.
                <br />
                <span className="italic text-oxblood dark:text-brass-soft">
                  Your dream role next.
                </span>
              </motion.h1>

              <motion.p
                initial={{ opacity: 0, y: 14 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.65, delay: 0.2, ease: EASE_CLASSIC }}
                className="mx-auto mt-7 max-w-xl text-base leading-relaxed text-navy/70 sm:text-lg dark:text-paper/70"
              >
                Structured career guidance, clear skill gaps, and calm interview
                preparation built for Pharmacy, Engineering, and Degree students.
              </motion.p>

              <motion.div
                initial={{ opacity: 0, y: 14 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.65, delay: 0.32, ease: EASE_CLASSIC }}
                className="mt-10 flex flex-col items-center justify-center gap-4 sm:flex-row"
              >
                <a
                  href="#cta"
                  className="group inline-flex items-center gap-2.5 rounded-md bg-oxblood px-7 py-3.5 text-sm font-semibold tracking-wide text-paper shadow-sm transition-all duration-200 hover:bg-oxblood-hover dark:bg-brass-soft dark:text-navy-deep dark:hover:bg-brass"
                >
                  Get started
                  <ArrowRight className="h-4 w-4 transition-transform duration-200 group-hover:translate-x-0.5" />
                </a>
                <a
                  href="#how-it-works"
                  className="inline-flex items-center gap-1.5 border-b border-navy/25 pb-0.5 text-sm font-medium text-navy/80 transition-colors hover:border-brass hover:text-navy dark:border-paper/30 dark:text-paper/80 dark:hover:border-brass-soft dark:hover:text-paper"
                >
                  See how it works
                </a>
              </motion.div>
            </div>
            <div className="mx-auto h-px max-w-5xl paper-rule" aria-hidden="true" />
          </section>

          {/* -------------------------------------------------------------- */}
          {/* 3. How it works (Upload > Assess > Compare > Learn)            */}
          {/* -------------------------------------------------------------- */}
          <section id="how-it-works" className="scroll-mt-20 py-20 sm:py-28">
            <div className="mx-auto max-w-6xl px-6 lg:px-10">
              <motion.div
                initial={{ opacity: 0, y: 16 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true, amount: 0.3 }}
                transition={{ duration: 0.55, ease: EASE_CLASSIC }}
                className="mx-auto max-w-2xl text-center"
              >
                <p className="text-xs font-semibold uppercase tracking-[0.22em] text-brass dark:text-brass-soft">
                  The Method
                </p>
                <h2 className="mt-3 font-serif text-4xl font-semibold tracking-tight text-navy sm:text-5xl dark:text-paper">
                  How it works
                </h2>
                <p className="mt-3 text-sm text-navy/65 sm:text-base dark:text-paper/65">
                  Four deliberate stages that turn classroom effort into role readiness.
                </p>
              </motion.div>

              <div className="relative mt-16 grid gap-8 md:grid-cols-2 lg:grid-cols-4 lg:gap-6">
                {/* Subtle connecting rule on desktop */}
                <div
                  className="pointer-events-none absolute left-10 right-10 top-6 hidden h-px bg-navy/15 lg:block dark:bg-paper/15"
                  aria-hidden="true"
                />

                {STEPS.map((step, index) => (
                  <motion.div
                    key={step.title}
                    initial={{ opacity: 0, y: 20 }}
                    whileInView={{ opacity: 1, y: 0 }}
                    viewport={{ once: true, amount: 0.25 }}
                    transition={{
                      duration: 0.5,
                      delay: index * 0.08,
                      ease: EASE_CLASSIC,
                    }}
                    className="relative flex flex-col"
                  >
                    <div className="mb-5 flex items-center gap-3">
                      <span className="relative z-10 inline-flex h-12 w-12 items-center justify-center rounded-full border border-brass/50 bg-paper font-serif text-lg font-semibold text-oxblood dark:border-brass-soft/50 dark:bg-navy-deep dark:text-brass-soft">
                        {step.roman}
                      </span>
                      {index < STEPS.length - 1 && (
                        <ArrowRight
                          className="h-4 w-4 text-brass/60 lg:hidden dark:text-brass-soft/50"
                          aria-hidden="true"
                        />
                      )}
                    </div>
                    <h3 className="font-serif text-2xl font-semibold text-navy dark:text-paper">
                      {step.title}
                    </h3>
                    <p className="mt-2.5 text-sm leading-relaxed text-navy/70 dark:text-paper/70">
                      {step.description}
                    </p>
                  </motion.div>
                ))}
              </div>
            </div>
          </section>

          {/* -------------------------------------------------------------- */}
          {/* 4. Careers (animated tabs)                                     */}
          {/* -------------------------------------------------------------- */}
          <section
            id="careers"
            className="scroll-mt-20 border-y border-navy/10 bg-[#F0F1EC]/70 py-20 sm:py-28 dark:border-paper/10 dark:bg-navy/50"
          >
            <div className="mx-auto max-w-6xl px-6 lg:px-10">
              <motion.div
                initial={{ opacity: 0, y: 16 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true, amount: 0.3 }}
                transition={{ duration: 0.55, ease: EASE_CLASSIC }}
                className="mx-auto max-w-2xl text-center"
              >
                <p className="text-xs font-semibold uppercase tracking-[0.22em] text-brass dark:text-brass-soft">
                  Disciplines & Roles
                </p>
                <h2 className="mt-3 font-serif text-4xl font-semibold tracking-tight text-navy sm:text-5xl dark:text-paper">
                  Built for every stream
                </h2>
                <p className="mt-3 text-sm text-navy/65 sm:text-base dark:text-paper/65">
                  Assessments, advice, and roadmaps follow your chosen career track.
                </p>
              </motion.div>

              {/* Animated tab bar */}
              <div
                role="tablist"
                aria-label="Career streams"
                className="mx-auto mt-11 flex w-fit flex-wrap items-center justify-center gap-1 rounded-lg border border-navy/15 bg-paper p-1.5 shadow-sm dark:border-paper/15 dark:bg-navy-deep"
              >
                {TRACK_NAMES.map((track) => {
                  const isActive = activeTrack === track;
                  return (
                    <button
                      key={track}
                      role="tab"
                      type="button"
                      aria-selected={isActive}
                      onClick={() => setActiveTrack(track)}
                      className={`relative rounded-md px-5 py-2.5 text-sm font-semibold transition-colors duration-200 focus:outline-none focus-visible:ring-2 focus-visible:ring-brass ${
                        isActive
                          ? "text-paper dark:text-navy-deep"
                          : "text-navy/70 hover:text-navy dark:text-paper/70 dark:hover:text-paper"
                      }`}
                    >
                      {isActive && (
                        <motion.span
                          layoutId="activeCareerTab"
                          transition={{ duration: 0.32, ease: EASE_CLASSIC }}
                          className="absolute inset-0 rounded-md bg-navy dark:bg-brass-soft"
                        />
                      )}
                      <span className="relative z-10">{track}</span>
                    </button>
                  );
                })}
              </div>

              <div className="mt-10 min-h-[270px]">
                <AnimatePresence mode="wait">
                  <motion.div
                    key={activeTrack}
                    role="tabpanel"
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, y: -8 }}
                    transition={{ duration: 0.28, ease: EASE_CLASSIC }}
                  >
                    <p className="mb-7 text-center text-xs font-semibold uppercase tracking-[0.2em] text-oxblood dark:text-brass-soft">
                      {CAREER_TRACKS[activeTrack].subtitle}
                    </p>
                    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                      {CAREER_TRACKS[activeTrack].roles.map((role, i) => (
                        <div
                          key={role.title}
                          className={`group rounded-lg border border-navy/10 bg-paper p-5 transition-all duration-200 hover:-translate-y-0.5 hover:border-brass/60 hover:shadow-sm dark:border-paper/10 dark:bg-navy-deep dark:hover:border-brass-soft/50 ${
                            i === 6 ? "sm:col-span-2 lg:col-span-1" : ""
                          }`}
                        >
                          <div className="flex items-baseline justify-between gap-2">
                            <h3 className="font-serif text-[22px] font-semibold text-navy dark:text-paper">
                              {role.title}
                            </h3>
                            <span className="font-serif text-sm italic text-brass dark:text-brass-soft">
                              0{i + 1}
                            </span>
                          </div>
                          <p className="mt-1.5 text-sm leading-relaxed text-navy/65 dark:text-paper/65">
                            {role.note}
                          </p>
                        </div>
                      ))}
                    </div>
                  </motion.div>
                </AnimatePresence>
              </div>
            </div>
          </section>

          {/* -------------------------------------------------------------- */}
          {/* 5. Features                                                    */}
          {/* -------------------------------------------------------------- */}
          <section id="features" className="scroll-mt-20 py-20 sm:py-28">
            <div className="mx-auto max-w-6xl px-6 lg:px-10">
              <motion.div
                initial={{ opacity: 0, y: 16 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true, amount: 0.3 }}
                transition={{ duration: 0.55, ease: EASE_CLASSIC }}
                className="max-w-2xl"
              >
                <p className="text-xs font-semibold uppercase tracking-[0.22em] text-brass dark:text-brass-soft">
                  What You Receive
                </p>
                <h2 className="mt-3 font-serif text-4xl font-semibold tracking-tight text-navy sm:text-5xl dark:text-paper">
                  Thoughtful tools, no guesswork.
                </h2>
              </motion.div>

              <div className="mt-14 grid gap-5 md:grid-cols-2 lg:grid-cols-3">
                {FEATURES.map((feat, idx) => {
                  const Icon = feat.icon;
                  return (
                    <motion.article
                      key={feat.title}
                      initial={{ opacity: 0, y: 18 }}
                      whileInView={{ opacity: 1, y: 0 }}
                      viewport={{ once: true, amount: 0.2 }}
                      transition={{
                        duration: 0.48,
                        delay: idx * 0.06,
                        ease: EASE_CLASSIC,
                      }}
                      className={`flex flex-col justify-between rounded-lg border p-7 transition-colors duration-200 ${
                        feat.featured
                          ? "border-navy bg-navy text-paper md:col-span-2 lg:col-span-1 lg:row-span-1 dark:border-brass-soft/40 dark:bg-navy"
                          : "border-navy/12 bg-white/80 text-navy hover:border-brass/60 dark:border-paper/12 dark:bg-navy/60 dark:text-paper dark:hover:border-brass-soft/50"
                      }`}
                    >
                      <div>
                        <div className="flex items-center justify-between">
                          <span
                            className={`inline-flex h-10 w-10 items-center justify-center rounded-md border ${
                              feat.featured
                                ? "border-brass-soft/40 bg-navy-soft text-brass-soft"
                                : "border-navy/10 bg-paper text-oxblood dark:border-paper/15 dark:bg-navy-deep dark:text-brass-soft"
                            }`}
                          >
                            <Icon className="h-[18px] w-[18px]" strokeWidth={1.75} />
                          </span>
                          <span
                            className={`font-serif text-sm italic ${
                              feat.featured
                                ? "text-brass-soft"
                                : "text-brass dark:text-brass-soft"
                            }`}
                          >
                            {feat.eyebrow}
                          </span>
                        </div>
                        <h3 className="mt-6 font-serif text-2xl font-semibold">
                          {feat.title}
                        </h3>
                        <p
                          className={`mt-2.5 text-sm leading-relaxed ${
                            feat.featured
                              ? "text-paper/80"
                              : "text-navy/70 dark:text-paper/70"
                          }`}
                        >
                          {feat.description}
                        </p>
                      </div>
                    </motion.article>
                  );
                })}
              </div>
            </div>
          </section>

          {/* -------------------------------------------------------------- */}
          {/* 6. Final Call to Action                                        */}
          {/* -------------------------------------------------------------- */}
          <section
            id="cta"
            className="scroll-mt-20 border-t border-brass/30 bg-navy text-paper dark:bg-[#090F1C]"
          >
            <div className="mx-auto max-w-4xl px-6 py-20 text-center sm:py-24 lg:px-10">
              <motion.div
                initial={{ opacity: 0, y: 16 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true, amount: 0.3 }}
                transition={{ duration: 0.55, ease: EASE_CLASSIC }}
              >
                <p className="text-xs font-semibold uppercase tracking-[0.24em] text-brass-soft">
                  Ready When You Are
                </p>
                <h2 className="mt-4 font-serif text-4xl font-semibold leading-tight tracking-tight sm:text-5xl">
                  Begin with where you are.
                  <br />
                  <span className="italic text-brass-soft">
                    Walk forward with clarity.
                  </span>
                </h2>
                <p className="mx-auto mt-5 max-w-lg text-sm leading-relaxed text-paper/75 sm:text-base">
                  Create your free student profile to map your strengths, close
                  the right gaps, and prepare with confidence.
                </p>
                <div className="mt-9 flex flex-col items-center justify-center gap-3 sm:flex-row">
                  <a
                    href="#top"
                    className="group inline-flex items-center gap-2 rounded-md bg-oxblood px-7 py-3.5 text-sm font-semibold text-paper transition-colors hover:bg-oxblood-hover dark:bg-brass-soft dark:text-navy-deep dark:hover:bg-brass"
                  >
                    Get started
                    <ArrowRight className="h-4 w-4 transition-transform duration-200 group-hover:translate-x-0.5" />
                  </a>
                  <a
                    href="#careers"
                    className="rounded-md border border-paper/25 px-6 py-3.5 text-sm font-semibold text-paper/90 transition-colors hover:border-brass-soft hover:text-brass-soft"
                  >
                    Explore careers
                  </a>
                </div>
              </motion.div>
            </div>
          </section>
        </main>

        {/* ---------------------------------------------------------------- */}
        {/* Footer                                                           */}
        {/* ---------------------------------------------------------------- */}
        <footer className="border-t border-paper/10 bg-navy text-paper/75 dark:bg-[#090F1C]">
          <div className="mx-auto flex max-w-6xl flex-col items-center justify-between gap-6 px-6 py-10 sm:flex-row lg:px-10">
            <BrandLogo inverse />
            <div className="flex flex-wrap items-center justify-center gap-6 text-xs font-medium uppercase tracking-[0.14em]">
              <a href="#how-it-works" className="transition-colors hover:text-brass-soft">
                How it works
              </a>
              <a href="#careers" className="transition-colors hover:text-brass-soft">
                Careers
              </a>
              <a href="#features" className="transition-colors hover:text-brass-soft">
                Features
              </a>
            </div>
            <p className="text-xs text-paper/55">
              © {new Date().getFullYear()} VidyaGuide
            </p>
          </div>
        </footer>
      </div>
    </MotionConfig>
  );
}
