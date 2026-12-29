import React, { useEffect, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Code2,
  Database,
  History,
  Lightbulb,
  Play,
  Plus,
  RotateCcw,
  Send,
  Sparkles,
  Terminal,
  XCircle,
} from "lucide-react";
import api, { extractErrorMessage } from "../api/client";
import { ErrorBanner, LoadingSpinner, ScoreBadge } from "../components/UIStates";

const LANGUAGES = [
  { id: "all", label: "All Languages" },
  { id: "c", label: "C" },
  { id: "cpp", label: "C++" },
  { id: "java", label: "Java" },
  { id: "python", label: "Python" },
  { id: "sql", label: "SQL" },
];

const PROGRAMMING_TOPICS = [
  "Arrays",
  "Strings",
  "Loops",
  "Functions",
  "OOP",
  "Data Structures",
  "Algorithms",
];

const SQL_TOPICS = [
  "Database Queries",
  "Joins",
  "Subqueries",
  "Aggregations",
];

export default function CodingPracticePage() {
  const [langFilter, setLangFilter] = useState("python");
  const [problems, setProblems] = useState([]);
  const [selectedProblem, setSelectedProblem] = useState(null);
  const [code, setCode] = useState("");
  const [executionResult, setExecutionResult] = useState(null);
  const [executionMode, setExecutionMode] = useState(""); // "run" | "submit"
  const [submissions, setSubmissions] = useState([]);
  const [showHint, setShowHint] = useState(false);

  const [genLanguage, setGenLanguage] = useState("python");
  const [genTopic, setGenTopic] = useState("Arrays");
  const [genDifficulty, setGenDifficulty] = useState("medium");
  const [genCount, setGenCount] = useState(2);
  const [aiNotice, setAiNotice] = useState("");
  const [genError, setGenError] = useState("");
  const [generating, setGenerating] = useState(false);

  const [loadingList, setLoadingList] = useState(true);
  const [loadingDetail, setLoadingDetail] = useState(false);
  const [running, setRunning] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  const availableTopics = genLanguage === "sql" ? SQL_TOPICS : PROGRAMMING_TOPICS;

  useEffect(() => {
    if (genLanguage === "sql" && !SQL_TOPICS.includes(genTopic)) {
      setGenTopic(SQL_TOPICS[0]);
    } else if (genLanguage !== "sql" && !PROGRAMMING_TOPICS.includes(genTopic)) {
      setGenTopic(PROGRAMMING_TOPICS[0]);
    }
  }, [genLanguage, genTopic]);

  const loadProblemDetail = async (id) => {
    setLoadingDetail(true);
    setExecutionResult(null);
    setExecutionMode("");
    setShowHint(false);
    setError("");
    try {
      const { data } = await api.get(`/api/coding/problems/${id}`);
      setSelectedProblem(data);
      setCode(data.starter_code || "");
    } catch (err) {
      setError(extractErrorMessage(err, "Failed to load coding problem details."));
    } finally {
      setLoadingDetail(false);
    }
  };

  const fetchProblems = async (filterLang = langFilter, preferId = null) => {
    setLoadingList(true);
    setError("");
    try {
      const params = filterLang !== "all" ? { language: filterLang } : {};
      const [probRes, subRes] = await Promise.all([
        api.get("/api/coding/problems", { params }),
        api.get("/api/coding/submissions"),
      ]);
      setProblems(probRes.data);
      setSubmissions(subRes.data);

      const targetId = preferId || probRes.data?.[0]?.id;
      if (targetId && probRes.data.some((p) => p.id === targetId)) {
        await loadProblemDetail(targetId);
      } else if (probRes.data.length > 0) {
        await loadProblemDetail(probRes.data[0].id);
      } else {
        setSelectedProblem(null);
        setCode("");
      }
    } catch (err) {
      setError(extractErrorMessage(err, "Unable to load coding problems."));
    } finally {
      setLoadingList(false);
    }
  };

  useEffect(() => {
    if (langFilter !== "all") {
      setGenLanguage(langFilter);
    }
    fetchProblems(langFilter);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [langFilter]);

  const handleGenerateQuestions = async (e, appendMode = false) => {
    if (e) e.preventDefault();
    setGenerating(true);
    setError("");
    setGenError("");
    setAiNotice("");
    try {
      const targetLang = langFilter !== "all" && appendMode ? langFilter : genLanguage;
      const excludeTitles = problems.map((p) => p.title);
      const { data } = await api.post("/api/coding/generate", {
        language: targetLang,
        topic: genTopic,
        difficulty: genDifficulty,
        count: genCount,
        exclude_titles: excludeTitles,
      });

      if (data.ai_notice) {
        setAiNotice(data.ai_notice);
      }
      const created = data.problems || [];
      if (created.length > 0) {
        if (langFilter !== targetLang && langFilter !== "all") {
          setLangFilter(targetLang);
        } else {
          await fetchProblems(langFilter, created[0].id);
        }
      }
    } catch (err) {
      setGenError(
        extractErrorMessage(
          err,
          "Could not generate dynamic coding questions. Check AI configuration and retry."
        )
      );
    } finally {
      setGenerating(false);
    }
  };

  const handleResetCode = () => {
    if (!selectedProblem) return;
    setCode(selectedProblem.starter_code || "");
    setExecutionResult(null);
    setExecutionMode("");
  };

  const handleRunSample = async () => {
    if (!selectedProblem) return;
    if (!code.trim()) {
      setError("Please write your solution before running code.");
      return;
    }
    setRunning(true);
    setError("");
    setExecutionResult(null);
    setExecutionMode("run");
    try {
      const { data } = await api.post(`/api/coding/problems/${selectedProblem.id}/run`, { code });
      setExecutionResult(data);
    } catch (err) {
      setError(extractErrorMessage(err, "Code execution failed."));
    } finally {
      setRunning(false);
    }
  };

  const handleSubmit = async () => {
    if (!selectedProblem) return;
    if (!code.trim()) {
      setError("Please enter code or SQL query before submitting.");
      return;
    }
    setSubmitting(true);
    setError("");
    setExecutionResult(null);
    setExecutionMode("submit");
    try {
      const { data } = await api.post(`/api/coding/problems/${selectedProblem.id}/submit`, { code });
      setExecutionResult(data);
      const subRes = await api.get("/api/coding/submissions");
      setSubmissions(subRes.data);
    } catch (err) {
      setError(extractErrorMessage(err, "Code submission failed."));
    } finally {
      setSubmitting(false);
    }
  };

  const handleEditorKeyDown = (e) => {
    if (e.key === "Tab") {
      e.preventDefault();
      const target = e.target;
      const start = target.selectionStart;
      const end = target.selectionEnd;
      const updated = `${code.slice(0, start)}    ${code.slice(end)}`;
      setCode(updated);
      requestAnimationFrame(() => {
        target.selectionStart = target.selectionEnd = start + 4;
      });
    }
  };

  const formatLangLabel = (lang) => {
    if (lang === "cpp") return "C++";
    return (lang || "").toUpperCase();
  };

  return (
    <div className="space-y-6">
      {/* Header & Language Selector */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Multi-Language Coding Practice</h1>
          <p className="mt-1 text-sm text-slate-600">
            Practice C, C++, Java, Python, and SQL with sandboxed test-case evaluation and dynamic AI question generation.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-1.5 rounded-2xl border border-slate-200 bg-white p-1.5 shadow-sm">
          {LANGUAGES.map((lang) => (
            <button
              key={lang.id}
              type="button"
              onClick={() => setLangFilter(lang.id)}
              className={`rounded-xl px-3.5 py-2 text-xs font-semibold transition ${
                langFilter === lang.id
                  ? "bg-gradient-to-r from-indigo-600 to-purple-600 text-white shadow-sm"
                  : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
              }`}
            >
              {lang.label}
            </button>
          ))}
        </div>
      </div>

      {/* Dynamic AI Coding Question Generator Bar */}
      <form
        onSubmit={(e) => handleGenerateQuestions(e, false)}
        className="rounded-2xl border border-indigo-500/25 bg-gradient-to-r from-slate-950 via-[#0f172a] to-[#1e1b4b] p-4 sm:p-5 text-white shadow-lg"
      >
        <div className="flex flex-wrap items-end gap-3">
          <div className="flex-1 min-w-[130px]">
            <label className="block text-[11px] font-semibold uppercase tracking-wider text-indigo-200 mb-1">
              Language
            </label>
            <select
              value={genLanguage}
              onChange={(e) => setGenLanguage(e.target.value)}
              className="w-full rounded-xl border border-white/15 bg-slate-900/90 px-3 py-2 text-xs text-white focus:border-indigo-400 focus:outline-none"
            >
              <option value="c">C</option>
              <option value="cpp">C++</option>
              <option value="java">Java</option>
              <option value="python">Python</option>
              <option value="sql">SQL</option>
            </select>
          </div>

          <div className="flex-1 min-w-[160px]">
            <label className="block text-[11px] font-semibold uppercase tracking-wider text-indigo-200 mb-1">
              Topic
            </label>
            <select
              value={genTopic}
              onChange={(e) => setGenTopic(e.target.value)}
              className="w-full rounded-xl border border-white/15 bg-slate-900/90 px-3 py-2 text-xs text-white focus:border-indigo-400 focus:outline-none"
            >
              {availableTopics.map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </select>
          </div>

          <div className="w-32">
            <label className="block text-[11px] font-semibold uppercase tracking-wider text-indigo-200 mb-1">
              Difficulty
            </label>
            <select
              value={genDifficulty}
              onChange={(e) => setGenDifficulty(e.target.value)}
              className="w-full rounded-xl border border-white/15 bg-slate-900/90 px-3 py-2 text-xs text-white focus:border-indigo-400 focus:outline-none"
            >
              <option value="easy">Easy</option>
              <option value="medium">Medium</option>
              <option value="hard">Hard</option>
            </select>
          </div>

          <div className="w-28">
            <label className="block text-[11px] font-semibold uppercase tracking-wider text-indigo-200 mb-1">
              Count
            </label>
            <select
              value={genCount}
              onChange={(e) => setGenCount(Number(e.target.value))}
              className="w-full rounded-xl border border-white/15 bg-slate-900/90 px-3 py-2 text-xs text-white focus:border-indigo-400 focus:outline-none"
            >
              <option value={1}>1 Question</option>
              <option value={2}>2 Questions</option>
              <option value={3}>3 Questions</option>
              <option value={5}>5 Questions</option>
            </select>
          </div>

          <button
            type="submit"
            disabled={generating}
            className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-indigo-500 to-purple-600 px-4 py-2.5 text-xs font-bold text-white shadow-md shadow-indigo-600/25 hover:from-indigo-400 hover:to-purple-500 disabled:opacity-60 transition"
          >
            <Sparkles className="h-3.5 w-3.5" />
            {generating ? "Generating..." : "Generate Questions"}
          </button>
        </div>

        {aiNotice && (
          <div className="mt-3 flex items-center gap-2 rounded-xl border border-amber-400/30 bg-amber-500/10 px-3 py-2 text-xs text-amber-200">
            <AlertTriangle className="h-4 w-4 shrink-0" />
            <span>{aiNotice}</span>
          </div>
        )}
      </form>

      <ErrorBanner
        message={genError}
        onRetry={() => handleGenerateQuestions(null, false)}
      />
      <ErrorBanner message={error} onRetry={() => fetchProblems(langFilter)} />

      {loadingList ? (
        <LoadingSpinner label="Loading coding problems..." />
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          {/* Left: Problem List + Generate More */}
          <div className="lg:col-span-4 space-y-3">
            <div className="flex items-center justify-between px-1">
              <span className="text-xs font-bold uppercase tracking-wider text-slate-500">
                Problems ({problems.length})
              </span>
              <button
                type="button"
                disabled={generating}
                onClick={() => handleGenerateQuestions(null, true)}
                className="inline-flex items-center gap-1 rounded-lg bg-indigo-50 px-2.5 py-1 text-xs font-semibold text-indigo-700 hover:bg-indigo-100 disabled:opacity-50 transition"
              >
                <Plus className="h-3.5 w-3.5" />
                Generate More
              </button>
            </div>

            <div className="space-y-2.5 max-h-[640px] overflow-y-auto pr-1">
              {problems.length === 0 ? (
                <div className="card-surface p-5 text-center text-xs text-slate-500">
                  No problems found for this language yet. Use the generator above to create fresh questions!
                </div>
              ) : (
                problems.map((p) => {
                  const active = selectedProblem?.id === p.id;
                  return (
                    <button
                      key={p.id}
                      type="button"
                      onClick={() => loadProblemDetail(p.id)}
                      className={`w-full text-left rounded-2xl border p-4 transition ${
                        active
                          ? "border-indigo-500 bg-indigo-50/70 shadow-sm"
                          : "border-slate-200 bg-white hover:border-slate-300"
                      }`}
                    >
                      <div className="flex items-center justify-between gap-2">
                        <div className="flex items-center gap-1.5">
                          <span className="inline-flex items-center gap-1 text-[11px] font-bold uppercase tracking-wider text-indigo-600">
                            {p.language === "sql" ? (
                              <Database className="h-3.5 w-3.5" />
                            ) : (
                              <Code2 className="h-3.5 w-3.5" />
                            )}
                            {formatLangLabel(p.language)}
                          </span>
                          {p.is_ai_generated && (
                            <span className="rounded-md bg-purple-100 px-1.5 py-0.5 text-[10px] font-semibold text-purple-700">
                              AI
                            </span>
                          )}
                        </div>
                        <span
                          className={`rounded-full px-2 py-0.5 text-[10px] font-semibold uppercase ${
                            p.difficulty === "easy"
                              ? "bg-emerald-100 text-emerald-700"
                              : p.difficulty === "hard"
                              ? "bg-rose-100 text-rose-700"
                              : "bg-amber-100 text-amber-700"
                          }`}
                        >
                          {p.difficulty}
                        </span>
                      </div>
                      <h3 className="mt-1.5 text-sm font-bold text-slate-900">{p.title}</h3>
                      <p className="mt-0.5 text-xs text-slate-500">{p.topic}</p>
                    </button>
                  );
                })
              )}
            </div>
          </div>

          {/* Right: Workspace */}
          <div className="lg:col-span-8 space-y-5">
            {loadingDetail ? (
              <LoadingSpinner label="Loading workspace..." />
            ) : selectedProblem ? (
              <>
                <div className="card-surface p-6 space-y-4">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="rounded-lg bg-indigo-50 px-2.5 py-0.5 text-xs font-bold text-indigo-700">
                          {formatLangLabel(selectedProblem.language)}
                        </span>
                        <span className="text-xs font-medium text-slate-500">
                          {selectedProblem.topic} • {selectedProblem.difficulty}
                        </span>
                      </div>
                      <h2 className="mt-1 text-lg font-bold text-slate-900">
                        {selectedProblem.title}
                      </h2>
                    </div>

                    <button
                      type="button"
                      onClick={() => setShowHint((v) => !v)}
                      className="inline-flex items-center gap-1.5 rounded-xl border border-amber-200 bg-amber-50 px-3 py-1.5 text-xs font-medium text-amber-700 hover:bg-amber-100"
                    >
                      <Lightbulb className="h-3.5 w-3.5" />
                      {showHint ? "Hide Hint" : "Show Hint"}
                    </button>
                  </div>

                  <p className="text-sm text-slate-700 whitespace-pre-line leading-relaxed">
                    {selectedProblem.description}
                  </p>

                  {selectedProblem.constraints && (
                    <div className="rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-xs text-slate-700">
                      <span className="font-bold text-slate-900">Constraints: </span>
                      <span className="font-mono">{selectedProblem.constraints}</span>
                    </div>
                  )}

                  {selectedProblem.examples?.length > 0 && (
                    <div className="space-y-2">
                      <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                        Examples
                      </p>
                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                        {selectedProblem.examples.map((ex, idx) => (
                          <div key={idx} className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs space-y-1">
                            <p className="text-slate-500">
                              Input: <code className="font-mono text-slate-800 whitespace-pre-wrap">{ex.input}</code>
                            </p>
                            <p className="text-slate-500">
                              Output: <code className="font-mono text-indigo-700 whitespace-pre-wrap">{ex.output}</code>
                            </p>
                            {ex.explanation && (
                              <p className="text-[11px] text-slate-500">{ex.explanation}</p>
                            )}
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {showHint && (
                    <div className="rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-800">
                      <strong>Hint:</strong> {selectedProblem.solution_hint}
                    </div>
                  )}

                  {selectedProblem.schema_sql && (
                    <div className="rounded-xl bg-slate-900 p-3.5 text-xs text-emerald-300 font-mono overflow-x-auto">
                      <p className="mb-1 text-[10px] uppercase tracking-wider text-slate-400">
                        Database Schema &amp; Seed Data (Isolated SQLite)
                      </p>
                      <pre className="whitespace-pre-wrap">{selectedProblem.schema_sql}</pre>
                    </div>
                  )}

                  <div>
                    <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-500">
                      Sample Test Cases
                    </p>
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                      {selectedProblem.visible_test_cases.map((tc, idx) => (
                        <div key={idx} className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs space-y-1">
                          <p className="font-semibold text-slate-700">{tc.name}</p>
                          <p className="font-mono text-slate-600 whitespace-pre-wrap">
                            In: {tc.input_display}
                          </p>
                          <p className="font-mono text-indigo-700 whitespace-pre-wrap">
                            Out: {tc.expected_display}
                          </p>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>

                {/* Code Editor */}
                <div className="card-surface overflow-hidden">
                  <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 bg-slate-950 px-4 py-3">
                    <div className="flex items-center gap-2 text-xs font-semibold text-slate-200">
                      <Terminal className="h-4 w-4 text-purple-400" />
                      <span>
                        {selectedProblem.language === "sql"
                          ? "SQL Query Editor (Read-Only Sandbox)"
                          : `${formatLangLabel(selectedProblem.language)} Editor (Isolated Sandbox)`}
                      </span>
                    </div>

                    <button
                      type="button"
                      onClick={handleResetCode}
                      className="inline-flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1 text-xs font-medium text-slate-300 hover:text-white transition"
                    >
                      <RotateCcw className="h-3.5 w-3.5" /> Reset Code
                    </button>
                  </div>

                  <textarea
                    rows={12}
                    value={code}
                    onChange={(e) => setCode(e.target.value)}
                    onKeyDown={handleEditorKeyDown}
                    spellCheck={false}
                    className="w-full bg-slate-950 p-4 font-mono text-xs sm:text-sm text-slate-100 focus:outline-none leading-relaxed"
                  />

                  <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-200 bg-slate-50 px-4 py-3">
                    <span className="text-xs text-slate-500">
                      Run Code tests sample cases; Submit evaluates all cases &amp; saves your score.
                    </span>
                    <div className="flex flex-wrap items-center gap-2.5">
                      <button
                        type="button"
                        onClick={handleRunSample}
                        disabled={running || submitting}
                        className="inline-flex items-center gap-1.5 rounded-xl border border-indigo-300 bg-white px-4 py-2 text-xs font-semibold text-indigo-700 hover:bg-indigo-50 disabled:opacity-60 transition"
                      >
                        <Play className="h-3.5 w-3.5" />
                        {running ? "Running..." : "Run Code"}
                      </button>
                      <button
                        type="button"
                        onClick={handleSubmit}
                        disabled={submitting || running}
                        className="inline-flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-indigo-600 to-purple-600 px-5 py-2 text-xs font-bold text-white shadow-sm hover:from-indigo-500 hover:to-purple-500 disabled:opacity-60 transition"
                      >
                        <Send className="h-3.5 w-3.5" />
                        {submitting ? "Submitting..." : "Submit"}
                      </button>
                    </div>
                  </div>
                </div>

                {/* Output & Test Case Results */}
                {executionResult && (
                  <div className="card-surface p-6 space-y-4">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div>
                        <h3 className="text-base font-bold text-slate-900">
                          {executionMode === "run" ? "Sample Run Output" : "Submission Evaluation"}
                        </h3>
                        <p className="text-xs text-slate-500">
                          Passed {executionResult.passed_tests} of {executionResult.total_tests} test cases •{" "}
                          <span className="uppercase font-semibold">{executionResult.status.replace("_", " ")}</span>
                        </p>
                      </div>
                      <ScoreBadge score={executionResult.score} />
                    </div>

                    {executionResult.compilation_error && (
                      <div className="rounded-xl border border-rose-300 bg-rose-50 p-3.5 text-xs text-rose-800 space-y-1">
                        <p className="font-bold">Compilation Error</p>
                        <pre className="font-mono whitespace-pre-wrap overflow-x-auto">
                          {executionResult.compilation_error}
                        </pre>
                      </div>
                    )}

                    {executionResult.runtime_error && (
                      <div className="rounded-xl border border-amber-300 bg-amber-50 p-3.5 text-xs text-amber-900 space-y-1">
                        <p className="font-bold">Runtime / Sandbox Notice</p>
                        <pre className="font-mono whitespace-pre-wrap overflow-x-auto">
                          {executionResult.runtime_error}
                        </pre>
                      </div>
                    )}

                    {executionResult.stdout && (
                      <div className="rounded-xl border border-slate-200 bg-slate-950 p-3.5 text-xs text-emerald-300 space-y-1">
                        <p className="font-semibold text-slate-400 uppercase text-[10px]">Program Output (stdout)</p>
                        <pre className="font-mono whitespace-pre-wrap overflow-x-auto">
                          {executionResult.stdout}
                        </pre>
                      </div>
                    )}

                    <div className="space-y-2.5">
                      {executionResult.results.map((r, idx) => (
                        <div
                          key={idx}
                          className={`rounded-xl border p-3.5 text-xs ${
                            r.passed
                              ? "border-emerald-200 bg-emerald-50/70"
                              : "border-rose-200 bg-rose-50/70"
                          }`}
                        >
                          <div className="flex items-center justify-between">
                            <span className="inline-flex items-center gap-1.5 font-bold text-slate-800">
                              {r.passed ? (
                                <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                              ) : (
                                <XCircle className="h-4 w-4 text-rose-600" />
                              )}
                              {r.name}
                              {r.is_hidden && (
                                <span className="rounded bg-slate-200 px-1.5 py-0.5 text-[10px] font-medium text-slate-600">
                                  Hidden
                                </span>
                              )}
                            </span>
                            <span className={r.passed ? "font-semibold text-emerald-700" : "font-semibold text-rose-700"}>
                              {r.passed ? "Passed" : "Failed"}
                            </span>
                          </div>
                          <div className="mt-2 grid grid-cols-1 sm:grid-cols-3 gap-2 font-mono text-[11px] text-slate-700">
                            <div>
                              <span className="text-slate-500">Input: </span>
                              {r.input_display}
                            </div>
                            <div>
                              <span className="text-slate-500">Expected: </span>
                              {r.expected_display}
                            </div>
                            <div>
                              <span className="text-slate-500">Actual: </span>
                              {r.actual_display}
                            </div>
                          </div>
                          {r.error && <p className="mt-1.5 text-rose-700">{r.error}</p>}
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

      {/* Submission History */}
      <div className="card-surface p-6">
        <div className="flex items-center gap-2 mb-4">
          <History className="h-4 w-4 text-indigo-600" />
          <h2 className="text-base font-bold text-slate-900">Recent Coding Submissions</h2>
        </div>
        {submissions.length === 0 ? (
          <p className="text-xs text-slate-500">No submissions recorded yet.</p>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            {submissions.slice(0, 9).map((s) => (
              <div key={s.id} className="rounded-xl border border-slate-200 p-3 text-xs space-y-1">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-bold text-slate-800 truncate">{s.problem_title}</span>
                  <ScoreBadge score={s.score} />
                </div>
                <p className="text-slate-500">
                  {formatLangLabel(s.language)} • {s.passed_tests}/{s.total_tests} passed •{" "}
                  <span className="uppercase">{s.status}</span>
                </p>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
