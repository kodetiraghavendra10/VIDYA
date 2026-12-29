import { useEffect, useRef, useState } from "react";
import { Bot, Loader2, Send, Sparkles, User } from "lucide-react";
import { api } from "../api/client";
import { ErrorBanner } from "../components/ErrorBanner";

export function ChatPage({ student, resumeScore, latestQuiz, onNavigate }) {
  const [messages, setMessages] = useState([]);
  const [starters, setStarters] = useState([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const bottomRef = useRef(null);

  useEffect(() => {
    if (!student) return;
    setLoading(true);
    api
      .getChatHistory(student.id)
      .then((data) => {
        setMessages(data.messages || []);
        setStarters(data.starter_prompts || []);
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [student?.id]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, sending]);

  if (!student) {
    return (
      <div className="card p-10 text-center">
        <p className="text-sm text-navy/70">
          Upload your resume first so the mentor chat knows your profile, gaps, and roadmap.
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

  const sendText = async (text) => {
    const clean = text.trim();
    if (!clean || sending) return;
    setError("");
    setInput("");
    const optimistic = {
      id: `tmp-${Date.now()}`,
      role: "user",
      content: clean,
    };
    setMessages((prev) => [...prev, optimistic]);
    setSending(true);
    try {
      const reply = await api.sendChatMessage(student.id, clean);
      setMessages((prev) => [...prev, reply]);
    } catch (err) {
      setMessages((prev) => prev.filter((m) => m.id !== optimistic.id));
      setError(err.message);
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="flex h-[calc(100vh-8rem)] min-h-[540px] flex-col gap-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h1 className="text-2xl font-bold text-navy">Mentor Chat</h1>
          <p className="text-sm text-navy/60">
            Grounded in {student.name}'s verified resume, skill gaps, separate quiz results, and roadmap.
          </p>
        </div>
        <div className="flex flex-wrap gap-2 text-xs font-medium">
          <span className="rounded-full bg-navy-tint/60 px-3 py-1 text-navy">
            Resume: {resumeScore ?? "—"}/100
          </span>
          <span className="rounded-full bg-navy-tint/60 px-3 py-1 text-navy">
            Quiz: {latestQuiz ? `${latestQuiz.quiz_score}/${latestQuiz.total_questions}` : "Not taken"}
          </span>
        </div>
      </div>

      <ErrorBanner message={error} onDismiss={() => setError("")} />

      <div className="card flex flex-1 flex-col overflow-hidden">
        <div className="flex-1 space-y-4 overflow-y-auto p-5">
          {loading ? (
            <div className="flex items-center justify-center py-12 text-sm text-navy/60">
              <Loader2 className="mr-2 h-4 w-4 animate-spin text-navy" />
              Loading conversation...
            </div>
          ) : messages.length === 0 ? (
            <div className="flex h-full flex-col items-center justify-center text-center">
              <div className="mb-3 rounded-2xl bg-navy-tint/60 p-4 text-navy">
                <Sparkles className="h-7 w-7" />
              </div>
              <h3 className="text-base font-bold text-navy">
                Ask VidyaGuide anything about your career path
              </h3>
              <p className="mt-1 max-w-md text-xs text-navy/60">
                I remember your exact resume lines, missing {student.target_role} skills,
                and current roadmap progress.
              </p>
              <div className="mt-5 flex max-w-xl flex-wrap justify-center gap-2">
                {starters.map((prompt, idx) => (
                  <button
                    key={idx}
                    onClick={() => sendText(prompt)}
                    className="rounded-xl border border-navy/20 bg-navy-tint/60 px-3.5 py-2 text-xs font-medium text-navy transition hover:bg-navy-tint"
                  >
                    {prompt}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            messages.map((msg) => {
              const isUser = msg.role === "user";
              return (
                <div
                  key={msg.id}
                  className={`flex gap-3 ${isUser ? "justify-end" : "justify-start"}`}
                >
                  {!isUser && (
                    <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-navy text-white">
                      <Bot className="h-4 w-4" />
                    </div>
                  )}
                  <div
                    className={`max-w-[78%] whitespace-pre-wrap rounded-2xl px-4 py-3 text-sm leading-relaxed ${
                      isUser
                        ? "bg-navy text-white"
                        : "border border-navy/15 bg-paper text-navy"
                    }`}
                  >
                    {msg.content}
                  </div>
                  {isUser && (
                    <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-navy/10 text-navy/85">
                      <User className="h-4 w-4" />
                    </div>
                  )}
                </div>
              );
            })
          )}
          {sending && (
            <div className="flex gap-3">
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-navy text-white">
                <Bot className="h-4 w-4" />
              </div>
              <div className="inline-flex items-center gap-2 rounded-2xl border border-navy/15 bg-paper px-4 py-3 text-xs text-navy/60">
                <Loader2 className="h-3.5 w-3.5 animate-spin text-navy" />
                Thinking with your resume & roadmap context...
              </div>
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            sendText(input);
          }}
          className="flex items-center gap-2 border-t border-navy/15 bg-white p-3"
        >
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask about a resume bullet, skill gap, or this week's roadmap..."
            className="flex-1 rounded-xl border border-navy/15 px-3.5 py-2.5 text-sm outline-none transition focus:border-navy/20 focus:ring-2 focus:ring-navy/15"
          />
          <button
            type="submit"
            disabled={!input.trim() || sending}
            className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-navy text-white transition hover:bg-navy-soft disabled:opacity-50"
            aria-label="Send message"
          >
            <Send className="h-4 w-4" />
          </button>
        </form>
      </div>
    </div>
  );
}
