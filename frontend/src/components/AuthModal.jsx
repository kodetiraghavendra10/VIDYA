import { useEffect, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { Eye, EyeOff, GraduationCap, Loader2, X } from "lucide-react";
import { api, setStoredToken } from "../api/client";

const EASE_CLASSIC = [0.22, 1, 0.36, 1];

export function AuthModal({ isOpen, initialMode = "register", onClose, onAuthenticated }) {
  const [mode, setMode] = useState(initialMode);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPass, setShowPass] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (isOpen) {
      setMode(initialMode);
      setError("");
    }
  }, [isOpen, initialMode]);

  useEffect(() => {
    if (!isOpen) return;
    const onKey = (e) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [isOpen, onClose]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    if (mode === "register" && name.trim().length < 2) {
      setError("Please enter your full name.");
      return;
    }
    if (!email.trim().includes("@")) {
      setError("Please enter a valid email address.");
      return;
    }
    if (mode === "register" && password.length < 6) {
      setError("Password must be at least 6 characters.");
      return;
    }

    setLoading(true);
    try {
      const res =
        mode === "register"
          ? await api.register({
              name: name.trim(),
              email: email.trim(),
              password,
            })
          : await api.login({ email: email.trim(), password });
      setStoredToken(res.token);
      setName("");
      setPassword("");
      onAuthenticated(res.user);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <AnimatePresence>
      {isOpen && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.2 }}
          className="fixed inset-0 z-50 flex items-center justify-center bg-navy-deep/70 p-4 backdrop-blur-sm"
          onClick={onClose}
          role="dialog"
          aria-modal="true"
          aria-label={mode === "register" ? "Create your account" : "Sign in"}
        >
          <motion.div
            initial={{ opacity: 0, y: 18, scale: 0.97 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 12, scale: 0.98 }}
            transition={{ duration: 0.28, ease: EASE_CLASSIC }}
            onClick={(e) => e.stopPropagation()}
            className="relative max-h-[90vh] w-full max-w-md overflow-y-auto rounded-xl border border-brass/30 bg-paper p-6 text-navy shadow-2xl sm:p-7 dark:border-brass-soft/30 dark:bg-navy dark:text-paper"
          >
            <button
              type="button"
              onClick={onClose}
              className="absolute right-4 top-4 rounded-md p-1.5 text-navy/50 transition hover:bg-navy/5 hover:text-navy dark:text-paper/55 dark:hover:bg-paper/10 dark:hover:text-paper"
              aria-label="Close"
            >
              <X className="h-4 w-4" />
            </button>

            <div className="mb-5 flex items-center gap-3">
              <span className="flex h-10 w-10 items-center justify-center rounded-md bg-navy text-brass-soft dark:bg-navy-soft">
                <GraduationCap className="h-5 w-5" />
              </span>
              <div>
                <h2 className="font-serif text-2xl font-semibold leading-none">
                  {mode === "register" ? "Create account" : "Welcome back"}
                </h2>
                <p className="mt-1 text-xs text-navy/60 dark:text-paper/65">
                  {mode === "register"
                    ? "Sign up to save your resume, roadmap & progress."
                    : "Sign in to continue to your VidyaGuide workspace."}
                </p>
              </div>
            </div>

            {/* Animated Mode Switcher */}
            <div className="mb-5 grid grid-cols-2 gap-1 rounded-lg border border-navy/15 bg-white/70 p-1 dark:border-paper/15 dark:bg-navy-deep">
              {[
                { id: "login", label: "Sign in" },
                { id: "register", label: "Register" },
              ].map((tab) => {
                const active = mode === tab.id;
                return (
                  <button
                    key={tab.id}
                    type="button"
                    onClick={() => {
                      setMode(tab.id);
                      setError("");
                    }}
                    className={`relative rounded-md py-2 text-sm font-semibold transition-colors ${
                      active
                        ? "text-paper dark:text-navy-deep"
                        : "text-navy/70 hover:text-navy dark:text-paper/70 dark:hover:text-paper"
                    }`}
                  >
                    {active && (
                      <motion.span
                        layoutId="authModalTab"
                        transition={{ duration: 0.25, ease: EASE_CLASSIC }}
                        className="absolute inset-0 rounded-md bg-navy dark:bg-brass-soft"
                      />
                    )}
                    <span className="relative z-10">{tab.label}</span>
                  </button>
                );
              })}
            </div>

            {error && (
              <div className="mb-4 break-words rounded-lg border border-oxblood/30 bg-oxblood/10 px-3.5 py-2.5 text-xs font-medium leading-relaxed text-oxblood dark:border-oxblood-light/40 dark:bg-oxblood/25 dark:text-paper">
                {error}
              </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-4">
              {mode === "register" && (
                <div>
                  <label className="mb-1 block text-xs font-semibold uppercase tracking-[0.14em] text-navy/65 dark:text-paper/70">
                    Full Name
                  </label>
                  <input
                    type="text"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    placeholder="e.g., Priya Nair"
                    className="w-full rounded-md border border-navy/20 bg-white px-3.5 py-2.5 text-sm text-navy outline-none transition focus:border-brass focus:ring-2 focus:ring-brass/20 dark:border-paper/20 dark:bg-navy-deep dark:text-paper"
                    autoComplete="name"
                    required
                  />
                </div>
              )}

              <div>
                <label className="mb-1 block text-xs font-semibold uppercase tracking-[0.14em] text-navy/65 dark:text-paper/70">
                  Email Address
                </label>
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@college.edu"
                  className="w-full rounded-md border border-navy/20 bg-white px-3.5 py-2.5 text-sm text-navy outline-none transition focus:border-brass focus:ring-2 focus:ring-brass/20 dark:border-paper/20 dark:bg-navy-deep dark:text-paper"
                  autoComplete="email"
                  required
                />
              </div>

              <div>
                <label className="mb-1 block text-xs font-semibold uppercase tracking-[0.14em] text-navy/65 dark:text-paper/70">
                  Password
                </label>
                <div className="relative">
                  <input
                    type={showPass ? "text" : "password"}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder={mode === "register" ? "At least 6 characters" : "Enter your password"}
                    className="w-full rounded-md border border-navy/20 bg-white py-2.5 pl-3.5 pr-10 text-sm text-navy outline-none transition focus:border-brass focus:ring-2 focus:ring-brass/20 dark:border-paper/20 dark:bg-navy-deep dark:text-paper"
                    autoComplete={mode === "register" ? "new-password" : "current-password"}
                    required
                  />
                  <button
                    type="button"
                    onClick={() => setShowPass((v) => !v)}
                    className="absolute right-2.5 top-1/2 -translate-y-1/2 p-1 text-navy/50 hover:text-navy dark:text-paper/55 dark:hover:text-paper"
                    aria-label={showPass ? "Hide password" : "Show password"}
                  >
                    {showPass ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </button>
                </div>
              </div>

              <button
                type="submit"
                disabled={loading}
                className="inline-flex w-full items-center justify-center gap-2 rounded-md bg-oxblood px-5 py-3 text-sm font-semibold tracking-wide text-paper shadow-sm transition-colors hover:bg-oxblood-hover disabled:opacity-60 dark:bg-brass-soft dark:text-navy-deep dark:hover:bg-brass"
              >
                {loading && <Loader2 className="h-4 w-4 animate-spin" />}
                {mode === "register" ? "Create account & continue" : "Sign in"}
              </button>
            </form>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
