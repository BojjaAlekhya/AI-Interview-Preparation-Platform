import React, { useEffect, useState } from "react";
import { AlertTriangle, Eye, EyeOff, Lightbulb, Plus, Search, Send, Sparkles } from "lucide-react";
import api, { extractErrorMessage } from "../api/client";
import { ErrorBanner, LoadingSpinner, ScoreBadge } from "./UIStates";

export default function QuestionPracticeWorkspace({
  category,
  title,
  subtitle,
  topics,
  tipsBanner,
}) {
  const [questions, setQuestions] = useState([]);
  const [selectedQuestion, setSelectedQuestion] = useState(null);
  const [topicFilter, setTopicFilter] = useState("all");
  const [difficultyFilter, setDifficultyFilter] = useState("all");
  const [searchQuery, setSearchQuery] = useState("");
  const [answerText, setAnswerText] = useState("");
  const [evaluation, setEvaluation] = useState(null);
  const [showSample, setShowSample] = useState(false);

  const [genTopic, setGenTopic] = useState(topics?.[0] || "all");
  const [genDifficulty, setGenDifficulty] = useState("medium");
  const [genSkill, setGenSkill] = useState("");
  const [genCount, setGenCount] = useState(2);
  const [generating, setGenerating] = useState(false);
  const [genError, setGenError] = useState("");
  const [aiNotice, setAiNotice] = useState("");

  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [startTime, setStartTime] = useState(Date.now());

  useEffect(() => {
    if (topics?.length > 0 && !topics.includes(genTopic)) {
      setGenTopic(topics[0]);
    }
  }, [topics, genTopic]);

  const fetchQuestions = async (preferId = null) => {
    setLoading(true);
    setError("");
    try {
      const params = { category };
      if (topicFilter !== "all") params.topic = topicFilter;
      if (difficultyFilter !== "all") params.difficulty = difficultyFilter;
      if (searchQuery.trim()) params.search = searchQuery.trim();
      const { data } = await api.get("/api/questions", { params });
      setQuestions(data);
      const target = preferId
        ? data.find((q) => q.id === preferId)
        : selectedQuestion && data.some((q) => q.id === selectedQuestion.id)
        ? data.find((q) => q.id === selectedQuestion.id)
        : data[0];
      if (target) {
        setSelectedQuestion(target);
        if (preferId || !selectedQuestion || selectedQuestion.id !== target.id) {
          setAnswerText("");
          setEvaluation(null);
          setShowSample(false);
          setStartTime(Date.now());
        }
      } else {
        setSelectedQuestion(null);
      }
    } catch (err) {
      setError(extractErrorMessage(err, "Failed to load interview questions."));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchQuestions();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [category, topicFilter, difficultyFilter]);

  const handleGenerateQuestions = async (e) => {
    if (e) e.preventDefault();
    setGenerating(true);
    setGenError("");
    setAiNotice("");
    try {
      const targetTopic = topicFilter !== "all" ? topicFilter : genTopic;
      const targetDiff = difficultyFilter !== "all" ? difficultyFilter : genDifficulty;
      const excludeTitles = questions.map((q) => q.title);
      const { data } = await api.post("/api/questions/generate", {
        category,
        topic: targetTopic,
        difficulty: targetDiff,
        skill: genSkill.trim() || null,
        count: genCount,
        exclude_titles: excludeTitles,
      });
      if (data.ai_notice) {
        setAiNotice(data.ai_notice);
      }
      const created = data.questions || [];
      if (created.length > 0) {
        await fetchQuestions(created[0].id);
      }
    } catch (err) {
      setGenError(
        extractErrorMessage(err, "Could not generate new questions. Please check backend AI configuration or retry.")
      );
    } finally {
      setGenerating(false);
    }
  };

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    fetchQuestions();
  };

  const handleSelectQuestion = (q) => {
    setSelectedQuestion(q);
    setAnswerText("");
    setEvaluation(null);
    setShowSample(false);
    setError("");
    setStartTime(Date.now());
  };

  const handleSubmitAnswer = async (e) => {
    e.preventDefault();
    if (!selectedQuestion || answerText.trim().length < 5) {
      setError("Please write a meaningful answer (at least 5 characters) before submitting.");
      return;
    }
    setSubmitting(true);
    setError("");
    try {
      const elapsed = Math.max(1, Math.round((Date.now() - startTime) / 1000));
      const { data } = await api.post("/api/questions/practice/submit", {
        question_id: selectedQuestion.id,
        answer_text: answerText,
        time_spent_seconds: elapsed,
      });
      setEvaluation(data);
    } catch (err) {
      setError(extractErrorMessage(err, "Failed to evaluate your answer."));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">{title}</h1>
        <p className="mt-1 text-sm text-slate-600">{subtitle}</p>
      </div>

      {tipsBanner && (
        <div className="flex items-start gap-3 rounded-2xl border border-indigo-200 bg-indigo-50/70 p-4 text-sm text-indigo-900">
          <Lightbulb className="h-5 w-5 text-indigo-600 shrink-0 mt-0.5" />
          <div>{tipsBanner}</div>
        </div>
      )}

      {/* Dynamic AI Question Generator */}
      <form
        onSubmit={handleGenerateQuestions}
        className="rounded-2xl border border-indigo-500/25 bg-gradient-to-r from-slate-950 via-[#0f172a] to-[#1e1b4b] p-4 sm:p-5 text-white shadow-lg space-y-3"
      >
        <div className="flex flex-wrap items-end gap-3">
          <div className="flex-1 min-w-[150px]">
            <label className="block text-[11px] font-semibold uppercase tracking-wider text-indigo-200 mb-1">
              Topic
            </label>
            <select
              value={genTopic}
              onChange={(e) => setGenTopic(e.target.value)}
              className="w-full rounded-xl border border-white/15 bg-slate-900/90 px-3 py-2 text-xs text-white focus:border-indigo-400 focus:outline-none"
            >
              {topics.map((t) => (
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

          <div className="flex-1 min-w-[150px]">
            <label className="block text-[11px] font-semibold uppercase tracking-wider text-indigo-200 mb-1">
              Focus Skill (Optional)
            </label>
            <input
              type="text"
              value={genSkill}
              onChange={(e) => setGenSkill(e.target.value)}
              placeholder={category === "hr" ? "e.g., Leadership, Ownership" : "e.g., Indexing, Asyncio"}
              className="w-full rounded-xl border border-white/15 bg-slate-900/90 px-3 py-2 text-xs text-white placeholder-slate-400 focus:border-indigo-400 focus:outline-none"
            />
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
            </select>
          </div>

          <button
            type="submit"
            disabled={generating}
            className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-indigo-500 to-purple-600 px-4 py-2.5 text-xs font-bold text-white shadow-md hover:from-indigo-400 hover:to-purple-500 disabled:opacity-60 transition"
          >
            <Sparkles className="h-3.5 w-3.5" />
            {generating ? "Generating..." : "Generate Questions"}
          </button>
        </div>

        {aiNotice && (
          <div className="flex items-center gap-2 rounded-xl border border-amber-400/30 bg-amber-500/10 px-3 py-2 text-xs text-amber-200">
            <AlertTriangle className="h-4 w-4 shrink-0" />
            <span>{aiNotice}</span>
          </div>
        )}
      </form>

      <ErrorBanner message={genError} onRetry={() => handleGenerateQuestions(null)} />

      {/* Filters */}
      <div className="card-surface p-4 space-y-4">
        <div className="flex flex-wrap items-center gap-2">
          <button
            onClick={() => setTopicFilter("all")}
            className={`rounded-full px-3.5 py-1.5 text-xs font-semibold transition ${
              topicFilter === "all"
                ? "bg-indigo-600 text-white"
                : "bg-slate-100 text-slate-700 hover:bg-slate-200"
            }`}
          >
            All Topics
          </button>
          {topics.map((t) => (
            <button
              key={t}
              onClick={() => setTopicFilter(t)}
              className={`rounded-full px-3.5 py-1.5 text-xs font-semibold transition ${
                topicFilter === t
                  ? "bg-indigo-600 text-white"
                  : "bg-slate-100 text-slate-700 hover:bg-slate-200"
              }`}
            >
              {t}
            </button>
          ))}
        </div>

        <div className="flex flex-col sm:flex-row gap-3">
          <form onSubmit={handleSearchSubmit} className="relative flex-1">
            <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search questions or concepts..."
              className="w-full rounded-xl border border-slate-200 pl-9 pr-20 py-2 text-sm focus:border-indigo-500 focus:outline-none"
            />
            <button
              type="submit"
              className="absolute right-1.5 top-1.5 rounded-lg bg-slate-900 px-3 py-1 text-xs font-medium text-white hover:bg-slate-800"
            >
              Search
            </button>
          </form>

          <select
            value={difficultyFilter}
            onChange={(e) => setDifficultyFilter(e.target.value)}
            className="rounded-xl border border-slate-200 px-3.5 py-2 text-sm font-medium text-slate-700 focus:border-indigo-500 focus:outline-none"
          >
            <option value="all">All Difficulties</option>
            <option value="easy">Easy</option>
            <option value="medium">Medium</option>
            <option value="hard">Hard</option>
          </select>
        </div>
      </div>

      <ErrorBanner message={error} onRetry={() => fetchQuestions()} />

      {loading ? (
        <LoadingSpinner label="Loading question bank..." />
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          {/* Question List */}
          <div className="lg:col-span-5 space-y-2.5">
            <div className="flex items-center justify-between px-1">
              <span className="text-xs font-bold uppercase tracking-wider text-slate-500">
                Questions ({questions.length})
              </span>
              <button
                type="button"
                disabled={generating}
                onClick={() => handleGenerateQuestions(null)}
                className="inline-flex items-center gap-1 rounded-lg bg-indigo-50 px-2.5 py-1 text-xs font-semibold text-indigo-700 hover:bg-indigo-100 disabled:opacity-50 transition"
              >
                <Plus className="h-3.5 w-3.5" />
                Generate More
              </button>
            </div>
            <div className="space-y-2.5 max-h-[680px] overflow-y-auto pr-1">
            {questions.length === 0 ? (
              <div className="card-surface p-8 text-center text-sm text-slate-500">
                No questions match the current filters.
              </div>
            ) : (
              questions.map((q) => {
                const active = selectedQuestion?.id === q.id;
                return (
                  <button
                    key={q.id}
                    onClick={() => handleSelectQuestion(q)}
                    className={`w-full text-left rounded-2xl border p-4 transition ${
                      active
                        ? "border-indigo-500 bg-indigo-50/50 shadow-sm"
                        : "border-slate-200 bg-white hover:border-slate-300"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2 mb-1.5">
                      <span className="text-xs font-semibold text-indigo-600">{q.topic}</span>
                      <span
                        className={`rounded-full px-2 py-0.5 text-[11px] font-semibold capitalize ${
                          q.difficulty === "easy"
                            ? "bg-emerald-50 text-emerald-700"
                            : q.difficulty === "hard"
                            ? "bg-rose-50 text-rose-700"
                            : "bg-amber-50 text-amber-700"
                        }`}
                      >
                        {q.difficulty}
                      </span>
                    </div>
                    <h3 className="text-sm font-semibold text-slate-900">{q.title}</h3>
                    <p className="mt-1 line-clamp-2 text-xs text-slate-500">{q.question_text}</p>
                  </button>
                );
              })
            )}
            </div>
          </div>

          {/* Practice Workspace */}
          <div className="lg:col-span-7">
            {selectedQuestion ? (
              <div className="card-surface p-6 space-y-5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span className="rounded-lg bg-indigo-50 px-2.5 py-1 text-xs font-semibold text-indigo-700">
                      {selectedQuestion.topic}
                    </span>
                    <span className="rounded-lg bg-slate-100 px-2.5 py-1 text-xs font-medium capitalize text-slate-700">
                      {selectedQuestion.difficulty}
                    </span>
                  </div>
                  <button
                    type="button"
                    onClick={() => setShowSample((v) => !v)}
                    className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-600 hover:text-indigo-600"
                  >
                    {showSample ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                    {showSample ? "Hide Reference Answer" : "Show Reference Answer"}
                  </button>
                </div>

                <div>
                  <h2 className="text-lg font-bold text-slate-900">{selectedQuestion.title}</h2>
                  <p className="mt-2 text-sm leading-relaxed text-slate-700">
                    {selectedQuestion.question_text}
                  </p>
                  {selectedQuestion.evaluation_rubric && (
                    <div className="mt-3 rounded-xl border border-indigo-100 bg-indigo-50/50 px-3.5 py-2.5 text-xs text-indigo-900">
                      <span className="font-bold">Evaluation Criteria: </span>
                      {selectedQuestion.evaluation_rubric}
                    </div>
                  )}
                  {selectedQuestion.key_concepts?.length > 0 && (
                    <div className="mt-2.5 flex flex-wrap items-center gap-1.5">
                      <span className="text-[11px] font-semibold text-slate-500 mr-1">Expected Concepts:</span>
                      {selectedQuestion.key_concepts.map((kc) => (
                        <span
                          key={kc}
                          className="rounded-md bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-700"
                        >
                          {kc}
                        </span>
                      ))}
                    </div>
                  )}
                </div>

                {showSample && selectedQuestion.sample_answer && (
                  <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 text-sm text-slate-700">
                    <p className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-1.5">
                      Reference Answer
                    </p>
                    <p className="leading-relaxed">{selectedQuestion.sample_answer}</p>
                  </div>
                )}

                <form onSubmit={handleSubmitAnswer} className="space-y-3">
                  <label className="block text-xs font-semibold uppercase tracking-wider text-slate-500">
                    Your Answer (Evaluated by NLP TF-IDF + Concept Coverage)
                  </label>
                  <textarea
                    rows={6}
                    value={answerText}
                    onChange={(e) => setAnswerText(e.target.value)}
                    placeholder="Write your detailed interview response here..."
                    className="w-full rounded-xl border border-slate-200 p-3.5 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/15"
                  />
                  <div className="flex items-center justify-between">
                    <span className="text-xs text-slate-400">
                      {answerText.trim().split(/\s+/).filter(Boolean).length} words
                    </span>
                    <button
                      type="submit"
                      disabled={submitting}
                      className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60 transition"
                    >
                      <Send className="h-4 w-4" />
                      {submitting ? "Evaluating with AI..." : "Evaluate Answer"}
                    </button>
                  </div>
                </form>

                {evaluation && (
                  <div className="rounded-2xl border border-slate-200 bg-slate-50/80 p-5 space-y-4">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <Sparkles className="h-5 w-5 text-indigo-600" />
                        <h3 className="font-bold text-slate-900">AI Evaluation Report</h3>
                      </div>
                      <ScoreBadge score={evaluation.overall_score} />
                    </div>

                    <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                      {[
                        { label: "Similarity", val: evaluation.similarity_score },
                        { label: "Concepts", val: evaluation.keyword_score },
                        { label: "Relevance", val: evaluation.relevance_score },
                        { label: "Clarity", val: evaluation.clarity_score },
                      ].map((m) => (
                        <div key={m.label} className="rounded-xl bg-white p-3 border border-slate-200/70">
                          <p className="text-[11px] font-medium text-slate-500">{m.label}</p>
                          <p className="mt-0.5 text-lg font-bold text-slate-900">{m.val.toFixed(1)}%</p>
                        </div>
                      ))}
                    </div>

                    <p className="text-sm text-slate-700 leading-relaxed">{evaluation.feedback}</p>

                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
                      <div className="rounded-xl bg-emerald-50/70 border border-emerald-200 p-3">
                        <p className="font-semibold text-emerald-800 mb-1.5 flex items-center gap-1">
                          <CheckCircle2 className="h-3.5 w-3.5" /> Covered Concepts
                        </p>
                        <div className="flex flex-wrap gap-1.5">
                          {evaluation.matched_keywords.length > 0 ? (
                            evaluation.matched_keywords.map((kw) => (
                              <span key={kw} className="rounded-md bg-white px-2 py-0.5 text-emerald-700 border border-emerald-200">
                                {kw}
                              </span>
                            ))
                          ) : (
                            <span className="text-emerald-700/80">None matched yet</span>
                          )}
                        </div>
                      </div>

                      <div className="rounded-xl bg-amber-50/70 border border-amber-200 p-3">
                        <p className="font-semibold text-amber-800 mb-1.5">Missing Key Concepts</p>
                        <div className="flex flex-wrap gap-1.5">
                          {evaluation.missing_keywords.length > 0 ? (
                            evaluation.missing_keywords.map((kw) => (
                              <span key={kw} className="rounded-md bg-white px-2 py-0.5 text-amber-800 border border-amber-200">
                                {kw}
                              </span>
                            ))
                          ) : (
                            <span className="text-amber-800">All key concepts covered!</span>
                          )}
                        </div>
                      </div>
                    </div>
                  </div>
                )}
              </div>
            ) : (
              <div className="card-surface p-10 text-center text-sm text-slate-500">
                Select a question from the list to begin practicing.
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
