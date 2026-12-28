import React from "react";
import { AlertCircle, Loader2 } from "lucide-react";

export function LoadingSpinner({ label = "Loading..." }) {
  return (
    <div className="flex flex-col items-center justify-center py-16 text-slate-500">
      <Loader2 className="h-8 w-8 animate-spin text-indigo-600 mb-3" />
      <p className="text-sm font-medium">{label}</p>
    </div>
  );
}

export function ErrorBanner({ message, onRetry }) {
  if (!message) return null;
  return (
    <div className="flex items-start justify-between gap-3 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-rose-800 text-sm">
      <div className="flex items-start gap-2.5">
        <AlertCircle className="h-5 w-5 text-rose-600 shrink-0 mt-0.5" />
        <span>{message}</span>
      </div>
      {onRetry && (
        <button
          onClick={onRetry}
          className="shrink-0 rounded-lg bg-rose-100 px-2.5 py-1 text-xs font-semibold text-rose-800 hover:bg-rose-200 transition"
        >
          Retry
        </button>
      )}
    </div>
  );
}

export function ScoreBadge({ score }) {
  const num = Number(score || 0);
  let cls = "bg-rose-50 text-rose-700 border-rose-200";
  if (num >= 75) cls = "bg-emerald-50 text-emerald-700 border-emerald-200";
  else if (num >= 50) cls = "bg-amber-50 text-amber-700 border-amber-200";
  return (
    <span className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold ${cls}`}>
      {num.toFixed(1)}%
    </span>
  );
}
