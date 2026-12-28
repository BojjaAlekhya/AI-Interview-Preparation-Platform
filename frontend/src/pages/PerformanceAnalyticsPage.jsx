import React, { useEffect, useState } from "react";
import { Compass, Sparkles, TrendingUp } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  PolarAngleAxis,
  PolarGrid,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import api, { extractErrorMessage } from "../api/client";
import { ErrorBanner, LoadingSpinner, ScoreBadge } from "../components/UIStates";

export default function PerformanceAnalyticsPage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadAnalytics = async () => {
    setLoading(true);
    setError("");
    try {
      const res = await api.get("/api/analytics/performance");
      setData(res.data);
    } catch (err) {
      setError(extractErrorMessage(err, "Failed to load performance analytics."));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAnalytics();
  }, []);

  if (loading) return <LoadingSpinner label="Crunching your ML performance analytics..." />;
  if (error) return <ErrorBanner message={error} onRetry={loadAnalytics} />;
  if (!data) return null;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Performance Analytics</h1>
          <p className="mt-1 text-sm text-slate-600">
            Pandas &amp; Scikit-learn analysis of your answer quality, topic mastery, and personalized study roadmap.
          </p>
        </div>
        <div className="card-surface px-5 py-3 flex items-center gap-3">
          <TrendingUp className="h-5 w-5 text-indigo-600" />
          <div>
            <p className="text-[11px] font-semibold uppercase text-slate-500">Overall Readiness</p>
            <p className="text-xl font-bold text-slate-900">{data.readiness_score}%</p>
          </div>
        </div>
      </div>

      {/* Category Averages */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {Object.entries(data.category_averages).map(([key, val]) => (
          <div key={key} className="card-surface p-5">
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">{key}</p>
            <div className="mt-2 flex items-center justify-between">
              <p className="text-2xl font-bold text-slate-900">{Number(val).toFixed(1)}%</p>
              <ScoreBadge score={val} />
            </div>
          </div>
        ))}
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card-surface p-6">
          <h2 className="text-base font-bold text-slate-900">NLP Skill Dimensions</h2>
          <p className="text-xs text-slate-500 mb-4">Semantic similarity, concept coverage, relevance &amp; clarity</p>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <RadarChart data={data.skill_dimensions}>
                <PolarGrid />
                <PolarAngleAxis dataKey="dimension" tick={{ fontSize: 11 }} />
                <Radar
                  name="Score"
                  dataKey="score"
                  stroke="#4f46e5"
                  fill="#6366f1"
                  fillOpacity={0.35}
                />
                <Tooltip />
              </RadarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card-surface p-6">
          <h2 className="text-base font-bold text-slate-900">Topic Mastery Breakdown</h2>
          <p className="text-xs text-slate-500 mb-4">Average vs best score across practiced topics</p>
          {data.topic_breakdown.length > 0 ? (
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.topic_breakdown}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="topic" tick={{ fontSize: 11 }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="avg_score" name="Average (%)" fill="#4f46e5" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="best_score" name="Best (%)" fill="#10b981" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="flex h-72 items-center justify-center text-sm text-slate-400">
              Practice Technical or HR questions to populate topic analytics.
            </div>
          )}
        </div>
      </div>

      {/* Score Trend */}
      {data.score_trend.length > 0 && (
        <div className="card-surface p-6">
          <h2 className="text-base font-bold text-slate-900 mb-1">Attempt-by-Attempt Trend</h2>
          <p className="text-xs text-slate-500 mb-4">Overall score vs relevance score over recent answers</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data.score_trend}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="attempt" tick={{ fontSize: 11 }} />
                <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Line type="monotone" dataKey="score" name="Overall Score" stroke="#4f46e5" strokeWidth={2.5} />
                <Line type="monotone" dataKey="relevance" name="Relevance" stroke="#10b981" strokeWidth={2} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {/* Study Plan & Recommended Questions */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card-surface p-6 space-y-3">
          <div className="flex items-center gap-2">
            <Compass className="h-5 w-5 text-indigo-600" />
            <h2 className="text-base font-bold text-slate-900">AI Study Action Plan</h2>
          </div>
          <ul className="space-y-2.5 text-sm text-slate-700 list-disc pl-5">
            {data.study_plan.map((item, idx) => (
              <li key={idx}>{item}</li>
            ))}
          </ul>
        </div>

        <div className="card-surface p-6 space-y-3">
          <div className="flex items-center gap-2">
            <Sparkles className="h-5 w-5 text-indigo-600" />
            <h2 className="text-base font-bold text-slate-900">Recommended Next Questions</h2>
          </div>
          <div className="space-y-2.5">
            {data.recommended_questions.map((q) => (
              <div key={q.id} className="rounded-xl border border-slate-200 p-3">
                <div className="flex items-center justify-between text-xs mb-1">
                  <span className="font-semibold text-indigo-600">{q.topic}</span>
                  <span className="text-slate-500">{q.reason}</span>
                </div>
                <p className="text-sm font-semibold text-slate-900">{q.title}</p>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
