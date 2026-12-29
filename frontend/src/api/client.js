const API_BASE = (import.meta.env.VITE_API_BASE_URL || "").trim().replace(/\/+$/, "");
export const AUTH_TOKEN_KEY = "vg_auth_token";

export function getStoredToken() {
  try {
    return window.localStorage.getItem(AUTH_TOKEN_KEY) || "";
  } catch {
    return "";
  }
}

export function setStoredToken(token) {
  try {
    if (token) window.localStorage.setItem(AUTH_TOKEN_KEY, token);
    else window.localStorage.removeItem(AUTH_TOKEN_KEY);
  } catch {
    // Ignore storage errors
  }
}

function isHtmlPayload(contentType, text) {
  if ((contentType || "").toLowerCase().includes("text/html")) return true;
  const head = (text || "").trimStart().slice(0, 120).toLowerCase();
  return head.startsWith("<!doctype") || head.startsWith("<html") || head.startsWith("<head") || head.startsWith("<style");
}

function getBackendUnreachableMessage() {
  const isLocalHost =
    typeof window !== "undefined" &&
    ["localhost", "127.0.0.1"].includes(window.location.hostname);
  if (!API_BASE && !isLocalHost) {
    return "The backend API is not connected on this live site yet. Deploy the FastAPI backend (Render/Railway/Cloud Run), set VITE_API_BASE_URL in Netlify Environment Variables, and redeploy.";
  }
  return "Cannot reach the VidyaGuide backend API on http://127.0.0.1:8000. Please start the backend (run `npm run dev` or `npm run backend` from the project root).";
}

function formatApiErrorDetail(detail, fallback) {
  if (!detail) return fallback;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    const parts = detail
      .map((item) => {
        if (typeof item === "string") return item;
        if (item && typeof item === "object") return item.msg || item.message || "";
        return "";
      })
      .filter(Boolean);
    if (parts.length > 0) return parts.join(" ");
  }
  if (typeof detail === "object" && detail.message) return String(detail.message);
  return fallback;
}

async function request(path, options = {}) {
  const token = getStoredToken();
  const headers = { ...(options.headers || {}) };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  let res;
  try {
    res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  } catch {
    const err = new Error(getBackendUnreachableMessage());
    err.status = 0;
    throw err;
  }

  const contentType = res.headers.get("content-type") || "";
  const text = await res.text();
  const looksHtml = isHtmlPayload(contentType, text);

  if (path.startsWith("/api/") && looksHtml) {
    const err = new Error(getBackendUnreachableMessage());
    err.status = res.status || 404;
    throw err;
  }

  let data = null;
  if (text && !looksHtml) {
    try {
      data = JSON.parse(text);
    } catch {
      data = { detail: text.slice(0, 300) };
    }
  }

  if (!res.ok) {
    const fallback = `Request failed with status ${res.status}`;
    let message = formatApiErrorDetail(
      data && (data.detail ?? data.message),
      fallback
    );
    if (!text && [500, 502, 503, 504].includes(res.status) && path.startsWith("/api/")) {
      message = getBackendUnreachableMessage();
    }
    const err = new Error(message);
    err.status = res.status;
    throw err;
  }
  return data;
}

export const api = {
  // Authentication
  register: ({ name, email, password }) =>
    request("/api/auth/register", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name, email, password }),
    }),
  login: ({ email, password }) =>
    request("/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password }),
    }),
  me: () => request("/api/auth/me"),
  logout: () => request("/api/auth/logout", { method: "POST" }),

  health: () => request("/api/health"),
  getCatalog: () => request("/api/catalog"),
  getRoles: () => request("/api/roles"),
  listStudents: () => request("/api/students"),
  getStudent: (id) => request(`/api/students/${id}`),

  analyzeResume: ({ file, name, stream, course, branch, year, targetRole, studentId }) => {
    const form = new FormData();
    form.append("file", file);
    form.append("name", name);
    form.append("stream", stream || "");
    form.append("course", course || branch || "");
    form.append("branch", branch);
    form.append("year", year);
    form.append("target_role", targetRole);
    if (studentId) form.append("student_id", String(studentId));
    return request("/api/resumes/analyze", { method: "POST", body: form });
  },
  getLatestAnalysis: (studentId) => request(`/api/resumes/latest/${studentId}`),

  getRecommendations: (studentId) => request(`/api/recommendations/${studentId}`),

  generateQuiz: (studentId, count = 6) =>
    request(`/api/quiz/generate/${studentId}?count=${count}`, { method: "POST" }),
  submitQuiz: (attemptId, answers) =>
    request("/api/quiz/submit", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ attempt_id: attemptId, answers }),
    }),
  getQuizHistory: (studentId) => request(`/api/quiz/history/${studentId}`),

  getRoadmap: (studentId) => request(`/api/roadmap/${studentId}`),
  generateRoadmap: (studentId, weeks = 6) =>
    request(`/api/roadmap/generate/${studentId}?weeks=${weeks}`, { method: "POST" }),
  updateRoadmapStatus: (roadmapId, status) =>
    request(`/api/roadmap/${roadmapId}/status`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ status }),
    }),

  getChatHistory: (studentId) => request(`/api/chat/${studentId}`),
  sendChatMessage: (studentId, message) =>
    request("/api/chat/send", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ student_id: studentId, message }),
    }),

  getInterviewQuestion: ({ studentId, roundNumber = 1, previousQuestions = [] }) =>
    request("/api/interview/question", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        student_id: studentId,
        round_number: roundNumber,
        previous_questions: previousQuestions,
      }),
    }),
  evaluateInterviewAnswer: ({ studentId, question, focusSkill, answer }) =>
    request("/api/interview/evaluate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        student_id: studentId,
        question,
        focus_skill: focusSkill,
        answer,
      }),
    }),
};
