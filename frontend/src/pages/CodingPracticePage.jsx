import React, { useEffect, useState } from "react";
import { CheckCircle2, Code2, Lightbulb, Play, RotateCcw, XCircle } from "lucide-react";
import api, { extractErrorMessage } from "../api/client";
import { ErrorBanner, LoadingSpinner, ScoreBadge } from "../components/UIStates";

export default function CodingPracticePage() {
  const [problems, setProblems] = useState([]);
  const [languageFilter, setLanguageFilter] = useState("all");
  const [selectedProblem, setSelectedProblem] = useState(null);
  const [code, setCode] = useState("");
  const [showHint, setShowHint] = useState(false);
  const [submissionResult, setSubmissionResult] = useState(null);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState("");

  const fetchProblems = async () => {
    setLoading(true);
    setError("");
    try {
      const params = {};
      if (languageFilter !== "all") params.language = languageFilter;
      const { data } = await api.get("/api/coding/problems", { params });
      setProblems(data);
      if (data.length > 0) {
        loadProblemDetail(data[0].id);
      } else {
        setSelectedProblem(null);
      }
    } catch (err) {
      setError(extractErrorMessage(err, "Failed to load coding problems."));
    } finally {
      setLoading(false);
    }
  };

  const loadProblemDetail = async (problemId) => {
    setError("");
    setSubmissionResult(null);
    setShowHint(false);
    try {
      const { data } = await api.get(`/api/coding/problems/${problemId}`);
      setSelectedProblem(data);
      setCode(data.starter_code);
    } catch (err) {
      setError(extractErrorMessage(err, "Failed to load problem details."));
    }
  };

  useEffect(() => {
    fetchProblems();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [languageFilter]);

  const handleRunCode = async () => {
    if (!selectedProblem || !code.trim()) return;
    setRunning(true);
    setError("");
    try {
      const { data } = await api.post(`/api/coding/problems/${selectedProblem.id}/submit`, {
        code,
      });
      setSubmissionResult(data);
    } catch (err) {
      setError(extractErrorMessage(err, "Code execution failed."));
    } finally {
      setRunning(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Coding &amp; SQL Practice Sandbox</h1>
          <p className="mt-1 text-sm text-slate-600">
            Solve Python algorithm and SQL query challenges evaluated against live test cases.
          </p>
        </div>

        <div className="flex items-center gap-2">
          {["all", "python", "sql"].map((lang) => (
            <button
              key={lang}
              onClick={() => setLanguageFilter(lang)}
              className={`rounded-full px-4 py-1.5 text-xs font-semibold uppercase transition ${
                languageFilter === lang
                  ? "bg-indigo-600 text-white"
                  : "bg-white border border-slate-200 text-slate-700 hover:bg-slate-100"
              }`}
            >
              {lang}
            </button>
          ))}
        </div>
      </div>

      <ErrorBanner message={error} onRetry={fetchProblems} />

      {loading ? (
        <LoadingSpinner label="Loading coding challenges..." />
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          {/* Problem List */}
          <div className="lg:col-span-4 space-y-2.5 max-h-[700px] overflow-y-auto pr-1">
            {problems.map((p) => (
              <button
                key={p.id}
                onClick={() => loadProblemDetail(p.id)}
                className={`w-full text-left rounded-2xl border p-4 transition ${
                  selectedProblem?.id === p.id
                    ? "border-indigo-500 bg-indigo-50/50 shadow-sm"
                    : "border-slate-200 bg-white hover:border-slate-300"
                }`}
              >
                <div className="flex items-center justify-between mb-1">
                  <span className="rounded-md bg-slate-900 px-2 py-0.5 text-[10px] font-bold uppercase text-white">
                    {p.language}
                  </span>
                  <span
                    className={`text-[11px] font-semibold capitalize ${
                      p.difficulty === "easy" ? "text-emerald-600" : "text-amber-600"
                    }`}
                  >
                    {p.difficulty}
                  </span>
                </div>
                <p className="text-sm font-semibold text-slate-900">{p.title}</p>
                <p className="text-xs text-slate-500">{p.topic}</p>
              </button>
            ))}
          </div>

          {/* Editor & Test Runner */}
          <div className="lg:col-span-8 space-y-5">
            {selectedProblem ? (
              <>
                <div className="card-surface p-6 space-y-4">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <Code2 className="h-5 w-5 text-indigo-600" />
                      <h2 className="text-lg font-bold text-slate-900">{selectedProblem.title}</h2>
                    </div>
                    <button
                      onClick={() => setShowHint((h) => !h)}
                      className="inline-flex items-center gap-1.5 text-xs font-semibold text-indigo-600 hover:underline"
                    >
                      <Lightbulb className="h-4 w-4" />
                      {showHint ? "Hide Hint" : "Show Hint"}
                    </button>
                  </div>

                  <p className="whitespace-pre-line text-sm text-slate-700 leading-relaxed">
                    {selectedProblem.description}
                  </p>

                  {showHint && (
                    <div className="rounded-xl border border-amber-200 bg-amber-50 p-3.5 text-xs text-amber-900">
                      <strong>Hint:</strong> {selectedProblem.solution_hint}
                    </div>
                  )}

                  {selectedProblem.schema_sql && (
                    <div className="rounded-xl bg-slate-900 p-3.5 text-xs font-mono text-slate-200 overflow-x-auto">
                      <p className="text-[10px] uppercase tracking-wider text-slate-400 mb-1.5">
                        SQL Schema &amp; Sample Data
                      </p>
                      <pre>{selectedProblem.schema_sql}</pre>
                    </div>
                  )}

                  {selectedProblem.visible_test_cases?.length > 0 && (
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 text-xs">
                      {selectedProblem.visible_test_cases.map((tc, idx) => (
                        <div key={idx} className="rounded-xl border border-slate-200 bg-slate-50 p-3 font-mono">
                          <p className="font-sans font-semibold text-slate-700 mb-1">{tc.name}</p>
                          <p className="text-slate-600 truncate">Input: {tc.input_display}</p>
                          <p className="text-emerald-700 truncate">Expected: {tc.expected_display}</p>
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                <div className="card-surface p-5 space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-bold uppercase tracking-wider text-slate-500">
                      {selectedProblem.language.toUpperCase()} Editor
                    </span>
                    <button
                      onClick={() => setCode(selectedProblem.starter_code)}
                      className="inline-flex items-center gap-1 text-xs font-medium text-slate-500 hover:text-slate-900"
                    >
                      <RotateCcw className="h-3.5 w-3.5" /> Reset Starter Code
                    </button>
                  </div>

                  <textarea
                    rows={10}
                    value={code}
                    onChange={(e) => setCode(e.target.value)}
                    spellCheck={false}
                    className="w-full rounded-xl border border-slate-800 bg-slate-950 p-4 font-mono text-sm text-slate-100 focus:border-indigo-500 focus:outline-none"
                  />

                  <div className="flex justify-end">
                    <button
                      onClick={handleRunCode}
                      disabled={running}
                      className="inline-flex items-center gap-2 rounded-xl bg-emerald-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-emerald-700 disabled:opacity-60 transition"
                    >
                      <Play className="h-4 w-4" />
                      {running ? "Running Test Cases..." : "Run & Submit Code"}
                    </button>
                  </div>
                </div>

                {submissionResult && (
                  <div className="card-surface p-6 space-y-4">
                    <div className="flex items-center justify-between">
                      <div>
                        <h3 className="font-bold text-slate-900">Execution Results</h3>
                        <p className="text-xs text-slate-500">
                          Passed {submissionResult.passed_tests} of {submissionResult.total_tests} test cases
                        </p>
                      </div>
                      <ScoreBadge score={submissionResult.score} />
                    </div>

                    <div className="space-y-2.5">
                      {submissionResult.results.map((r, idx) => (
                        <div
                          key={idx}
                          className={`rounded-xl border p-3.5 text-xs ${
                            r.passed
                              ? "border-emerald-200 bg-emerald-50/70"
                              : "border-rose-200 bg-rose-50/70"
                          }`}
                        >
                          <div className="flex items-center justify-between font-semibold">
                            <span className="flex items-center gap-1.5 text-slate-900">
                              {r.passed ? (
                                <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                              ) : (
                                <XCircle className="h-4 w-4 text-rose-600" />
                              )}
                              {r.name} {r.is_hidden && "(Hidden)"}
                            </span>
                            <span className={r.passed ? "text-emerald-700" : "text-rose-700"}>
                              {r.passed ? "PASSED" : "FAILED"}
                            </span>
                          </div>
                          {!r.is_hidden && (
                            <div className="mt-2 font-mono text-[11px] text-slate-700 space-y-0.5">
                              <p>Input: {r.input_display}</p>
                              <p>Expected: {r.expected_display}</p>
                              <p>Actual: {r.actual_display}</p>
                            </div>
                          )}
                          {r.error && (
                            <p className="mt-1.5 font-mono text-[11px] text-rose-700">{r.error}</p>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </>
            ) : null}
          </div>
        </div>
      )}
    </div>
  );
}
