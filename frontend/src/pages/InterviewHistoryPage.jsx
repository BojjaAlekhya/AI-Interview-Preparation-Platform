import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Calendar, Clock, Eye, Mic, Plus } from "lucide-react";
import api, { extractErrorMessage } from "../api/client";
import MockInterviewReport from "../components/MockInterviewReport";
import { ErrorBanner, LoadingSpinner, ScoreBadge } from "../components/UIStates";

export default function InterviewHistoryPage() {
  const [sessions, setSessions] = useState([]);
  const [selectedReport, setSelectedReport] = useState(null);
  const [filterType, setFilterType] = useState("all");
  const [loading, setLoading] = useState(true);
  const [loadingReport, setLoadingReport] = useState(false);
  const [error, setError] = useState("");

  const fetchHistory = async () => {
    setLoading(true);
    setError("");
    try {
      const { data } = await api.get("/api/mock-interviews/history");
      setSessions(data);
    } catch (err) {
      setError(extractErrorMessage(err, "Failed to load interview history."));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchHistory();
  }, []);

  const handleOpenReport = async (sessionId) => {
    setLoadingReport(true);
    setError("");
    try {
      const { data } = await api.get(`/api/mock-interviews/${sessionId}/result`);
      setSelectedReport(data);
    } catch (err) {
      setError(extractErrorMessage(err, "Failed to open interview report."));
    } finally {
      setLoadingReport(false);
    }
  };

  const filtered = sessions.filter((s) =>
    filterType === "all" ? true : s.session_type === filterType
  );

  if (loadingReport) return <LoadingSpinner label="Loading detailed performance report..." />;
  if (selectedReport) {
    return (
      <div className="space-y-4">
        <MockInterviewReport
          report={selectedReport}
          onBackToHistory={() => setSelectedReport(null)}
        />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Interview History</h1>
          <p className="mt-1 text-sm text-slate-600">
            Review past AI Mock Interview sessions, transcripts, and detailed performance reports.
          </p>
        </div>

        <Link
          to="/mock-interview"
          className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700 transition"
        >
          <Plus className="h-4 w-4" /> New AI Mock Interview
        </Link>
      </div>

      <div className="flex flex-wrap gap-2">
        {["all", "mixed", "technical", "hr"].map((type) => (
          <button
            key={type}
            onClick={() => setFilterType(type)}
            className={`rounded-full px-4 py-1.5 text-xs font-semibold uppercase transition ${
              filterType === type
                ? "bg-indigo-600 text-white"
                : "bg-white border border-slate-200 text-slate-700 hover:bg-slate-100"
            }`}
          >
            {type}
          </button>
        ))}
      </div>

      <ErrorBanner message={error} onRetry={fetchHistory} />

      {loading ? (
        <LoadingSpinner label="Loading saved interview sessions..." />
      ) : filtered.length === 0 ? (
        <div className="card-surface p-10 text-center space-y-3">
          <Mic className="mx-auto h-10 w-10 text-indigo-500" />
          <h2 className="text-base font-bold text-slate-900">No interview sessions found</h2>
          <p className="text-sm text-slate-500">
            Start a voice-based AI Mock Interview to record transcripts and view detailed analytics here.
          </p>
          <Link
            to="/mock-interview"
            className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700"
          >
            Launch AI Mock Interview
          </Link>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {filtered.map((s) => (
            <div key={s.id} className="card-surface p-5 flex flex-col justify-between space-y-4">
              <div className="space-y-2">
                <div className="flex items-center justify-between gap-2">
                  <span className="rounded-lg bg-indigo-50 px-2.5 py-1 text-xs font-bold uppercase text-indigo-700">
                    {s.session_type} • {s.difficulty}
                  </span>
                  <ScoreBadge score={s.overall_score} />
                </div>

                <h3 className="text-base font-bold text-slate-900">
                  {s.job_role} ({s.experience_level})
                </h3>
                <p className="text-xs font-medium text-slate-600">{s.performance_tier}</p>

                <div className="flex flex-wrap gap-4 pt-1 text-xs text-slate-500">
                  <span className="inline-flex items-center gap-1">
                    <Calendar className="h-3.5 w-3.5" />
                    {s.started_at ? new Date(s.started_at).toLocaleDateString() : "Recent"}
                  </span>
                  <span className="inline-flex items-center gap-1">
                    <Clock className="h-3.5 w-3.5" />
                    {Math.round((s.time_taken_seconds || 0) / 60)}m / {Math.round((s.duration_seconds || 0) / 60)}m
                  </span>
                  <span>
                    Questions: {s.answered_questions ?? 0}/{s.total_questions}
                  </span>
                </div>
              </div>

              <div className="grid grid-cols-3 gap-2 rounded-xl bg-slate-50 p-3 text-center text-xs">
                <div>
                  <p className="text-[10px] text-slate-500">Technical</p>
                  <p className="font-bold text-slate-900">{Number(s.technical_accuracy || 0).toFixed(0)}%</p>
                </div>
                <div>
                  <p className="text-[10px] text-slate-500">Communication</p>
                  <p className="font-bold text-slate-900">{Number(s.communication_score || 0).toFixed(0)}%</p>
                </div>
                <div>
                  <p className="text-[10px] text-slate-500">Relevance</p>
                  <p className="font-bold text-slate-900">{Number(s.relevance_score || 0).toFixed(0)}%</p>
                </div>
              </div>

              <div className="flex justify-end">
                {s.status === "completed" ? (
                  <button
                    onClick={() => handleOpenReport(s.id)}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800 transition"
                  >
                    <Eye className="h-3.5 w-3.5" /> Reopen Full Report
                  </button>
                ) : (
                  <span className="text-xs font-medium text-amber-600">Session In Progress</span>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
