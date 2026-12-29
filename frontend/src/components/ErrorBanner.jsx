import { AlertCircle, X } from "lucide-react";

export function ErrorBanner({ message, onDismiss }) {
  if (!message) return null;
  return (
    <div className="flex items-start gap-3 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
      <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
      <p className="min-w-0 flex-1 break-words leading-relaxed">{message}</p>
      {onDismiss && (
        <button
          onClick={onDismiss}
          className="rounded-md p-0.5 text-rose-500 transition hover:bg-rose-100 hover:text-rose-700"
          aria-label="Dismiss error"
        >
          <X className="h-4 w-4" />
        </button>
      )}
    </div>
  );
}
