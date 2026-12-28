import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { CheckCircle2, Code2, HelpCircle, ListChecks, XCircle } from "lucide-react";
import api, { extractErrorMessage } from "../api/client";
import QuestionPracticeWorkspace from "../components/QuestionPracticeWorkspace";
import { ErrorBanner, LoadingSpinner } from "../components/UIStates";

const TECHNICAL_TOPICS = [
  "Python",
  "SQL",
  "OOP",
  "Programming Fundamentals",
  "DSA",
  "Machine Learning",
  "Data Science",
];

function TechnicalMCQsTab() {
  const [mcqs, setMcqs] = useState([]);
  const [topicFilter, setTopicFilter] = useState("all");
  const [answers, setAnswers] = useState({});
  const [results, setResults] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const fetchMcqs = async () => {
    setLoading(true);
    setError("");
    try {
      const params = topicFilter !== "all" ? { topic: topicFilter } : {};
      const { data } = await api.get("/api/questions/mcqs", { params });
      setMcqs(data);
    } catch (err) {
      setError(extractErrorMessage(err, "Failed to load Technical MCQs."));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchMcqs();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [topicFilter]);

  const handleSubmitMcq = async (mcqId, selectedIndex) => {
    setAnswers((prev) => ({ ...prev, [mcqId]: selectedIndex }));
    try {
      const { data } = await api.post("/api/questions/mcqs/submit", {
        mcq_id: mcqId,
        selected_index: selectedIndex,
      });
      setResults((prev) => ({ ...prev, [mcqId]: data }));
    } catch (err) {
      setError(extractErrorMessage(err, "Failed to verify MCQ answer."));
    }
  };

  const correctCount = Object.values(results).filter((r) => r.is_correct).length;
  const attemptedCount = Object.keys(results).length;

  return (
    <div className="space-y-5">
      <div className="card-surface p-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap gap-2">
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
          {TECHNICAL_TOPICS.map((t) => (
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

        <span className="text-xs font-semibold text-slate-600">
          Score: {correctCount} / {attemptedCount} attempted
        </span>
      </div>

      <ErrorBanner message={error} onRetry={fetchMcqs} />

      {loading ? (
        <LoadingSpinner label="Loading Technical MCQs..." />
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          {mcqs.map((mcq, idx) => {
            const res = results[mcq.id];
            const selected = answers[mcq.id];
            return (
              <div key={mcq.id} className="card-surface p-5 space-y-3.5">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-semibold text-indigo-600">
                    MCQ #{idx + 1} • {mcq.topic}
                  </span>
                  <span className="rounded-full bg-slate-100 px-2.5 py-0.5 font-medium capitalize text-slate-700">
                    {mcq.difficulty}
                  </span>
                </div>
                <h3 className="text-sm font-bold text-slate-900">{mcq.question_text}</h3>

                <div className="space-y-2">
                  {mcq.options.map((opt, optIdx) => {
                    const isPicked = selected === optIdx;
                    const isCorrectOpt = res && res.correct_index === optIdx;
                    const isWrongPicked = res && isPicked && !res.is_correct;
                    return (
                      <button
                        key={optIdx}
                        type="button"
                        onClick={() => handleSubmitMcq(mcq.id, optIdx)}
                        className={`w-full text-left rounded-xl border px-3.5 py-2.5 text-xs font-medium transition flex items-center justify-between gap-2 ${
                          isCorrectOpt
                            ? "border-emerald-400 bg-emerald-50 text-emerald-900"
                            : isWrongPicked
                            ? "border-rose-400 bg-rose-50 text-rose-900"
                            : isPicked
                            ? "border-indigo-500 bg-indigo-50 text-indigo-900"
                            : "border-slate-200 hover:border-slate-300 text-slate-700"
                        }`}
                      >
                        <span>{opt}</span>
                        {isCorrectOpt && <CheckCircle2 className="h-4 w-4 text-emerald-600 shrink-0" />}
                        {isWrongPicked && <XCircle className="h-4 w-4 text-rose-600 shrink-0" />}
                      </button>
                    );
                  })}
                </div>

                {res && (
                  <div
                    className={`rounded-xl p-3 text-xs leading-relaxed ${
                      res.is_correct
                        ? "bg-emerald-50 text-emerald-900 border border-emerald-200"
                        : "bg-amber-50 text-amber-900 border border-amber-200"
                    }`}
                  >
                    <strong>{res.is_correct ? "Correct! " : "Explanation: "}</strong>
                    {res.explanation}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

export default function TechnicalInterviewPage() {
  const [activeTab, setActiveTab] = useState("qa");

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-200 pb-4">
        <div className="flex flex-wrap gap-2">
          <button
            onClick={() => setActiveTab("qa")}
            className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-sm font-semibold transition ${
              activeTab === "qa"
                ? "bg-indigo-600 text-white shadow-sm"
                : "bg-white border border-slate-200 text-slate-700 hover:bg-slate-50"
            }`}
          >
            <HelpCircle className="h-4 w-4" />
            Interview Questions (NLP Evaluation)
          </button>
          <button
            onClick={() => setActiveTab("mcq")}
            className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-sm font-semibold transition ${
              activeTab === "mcq"
                ? "bg-indigo-600 text-white shadow-sm"
                : "bg-white border border-slate-200 text-slate-700 hover:bg-slate-50"
            }`}
          >
            <ListChecks className="h-4 w-4" />
            Technical MCQs
          </button>
        </div>

        <Link
          to="/coding"
          className="inline-flex items-center gap-2 rounded-xl bg-slate-900 px-4 py-2 text-sm font-semibold text-white hover:bg-slate-800 transition"
        >
          <Code2 className="h-4 w-4" /> Open Coding Challenges
        </Link>
      </div>

      {activeTab === "qa" ? (
        <QuestionPracticeWorkspace
          category="technical"
          title="Technical Interview Preparation"
          subtitle="Master Python, SQL, OOPs, Programming Fundamentals, DSA, ML, and Data Science with real NLP evaluation."
          topics={TECHNICAL_TOPICS}
          tipsBanner={
            <span>
              <strong>Pro Tip:</strong> Include concrete terminology, time/space complexity or trade-offs, and a brief
              practical example to maximize concept coverage and semantic similarity.
            </span>
          }
        />
      ) : (
        <TechnicalMCQsTab />
      )}
    </div>
  );
}
