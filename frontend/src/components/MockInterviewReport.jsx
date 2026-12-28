import React from "react";
import {
  Award,
  BookOpen,
  CheckCircle2,
  Clock,
  MessageSquare,
  Sparkles,
  TrendingUp,
  XCircle,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  PolarAngleAxis,
  PolarGrid,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { ScoreBadge } from "./UIStates";

export default function MockInterviewReport({ report, onNewInterview, onBackToHistory }) {
  if (!report) return null;

  const answeredTurns = (report.turns || []).filter((t) => t.answered_at);
  const dimensionRadar = [
    { metric: "Technical", score: report.technical_accuracy || 0 },
    { metric: "Communication", score: report.communication_score || 0 },
    { metric: "Relevance", score: report.relevance_score || 0 },
    { metric: "Overall", score: report.overall_score || 0 },
  ];

  const turnChartData = answeredTurns.map((t) => ({
    label: `Q${t.turn_number}${t.is_follow_up ? "*" : ""}`,
    overall: Number((t.overall_score || 0).toFixed(1)),
    relevance: Number((t.relevance_score || 0).toFixed(1)),
    communication: Number((t.communication_score || t.clarity_score || 0).toFixed(1)),
  }));

  const formatDuration = (sec) => {
    const mins = Math.floor((sec || 0) / 60);
    const rem = (sec || 0) % 60;
    return `${mins}m ${rem}s`;
  };

  return (
    <div className="space-y-6">
      {/* Header Summary Card */}
      <div className="rounded-3xl border border-indigo-500/30 bg-gradient-to-br from-slate-950 via-indigo-950 to-purple-950 p-6 sm:p-8 text-white shadow-lg">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="flex items-start gap-4">
            <div className="flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl bg-indigo-500/20 border border-indigo-400/40 text-indigo-300">
              <Award className="h-7 w-7" />
            </div>
            <div>
              <p className="text-xs font-semibold uppercase tracking-wider text-indigo-300">
                {report.job_role} • {report.experience_level} • {report.session_type?.toUpperCase()}
              </p>
              <h2 className="mt-1 text-2xl sm:text-3xl font-extrabold">{report.performance_tier}</h2>
              <p className="mt-2 max-w-2xl text-sm text-slate-300 leading-relaxed">
                {report.readiness_assessment}
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <div className="rounded-2xl border border-white/15 bg-white/10 px-4 py-2 text-center backdrop-blur">
              <p className="text-[11px] uppercase tracking-wider text-indigo-200">Final Score</p>
              <p className="text-2xl font-extrabold text-white">{report.overall_score.toFixed(1)}%</p>
            </div>
            {onBackToHistory && (
              <button
                onClick={onBackToHistory}
                className="rounded-xl border border-white/20 bg-white/10 px-4 py-2.5 text-xs font-semibold text-white hover:bg-white/20 transition"
              >
                Back to History
              </button>
            )}
            {onNewInterview && (
              <button
                onClick={onNewInterview}
                className="rounded-xl bg-indigo-500 px-4 py-2.5 text-xs font-semibold text-white hover:bg-indigo-400 transition"
              >
                New Mock Interview
              </button>
            )}
          </div>
        </div>

        <div className="mt-6 flex flex-wrap gap-4 text-xs text-indigo-200">
          <span className="inline-flex items-center gap-1.5">
            <Clock className="h-3.5 w-3.5" /> Duration Taken: {formatDuration(report.time_taken_seconds)}
          </span>
          <span className="inline-flex items-center gap-1.5">
            <MessageSquare className="h-3.5 w-3.5" /> Questions Answered: {report.answered_questions} / {report.total_questions}
          </span>
        </div>
      </div>

      {/* 4 Core Pillar Scores */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          { label: "Overall Interview Score", val: report.overall_score },
          { label: "Technical Knowledge", val: report.technical_accuracy },
          { label: "HR & Communication", val: report.communication_score },
          { label: "Answer Relevance", val: report.relevance_score },
        ].map((item) => (
          <div key={item.label} className="card-surface p-5">
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">{item.label}</p>
            <div className="mt-2 flex items-center justify-between">
              <p className="text-2xl font-bold text-slate-900">{Number(item.val || 0).toFixed(1)}%</p>
              <ScoreBadge score={item.val} />
            </div>
          </div>
        ))}
      </div>

      {/* Visual Analytics Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card-surface p-6">
          <h3 className="text-base font-bold text-slate-900">Interview Readiness Radar</h3>
          <p className="text-xs text-slate-500 mb-4">Balance across technical, communication, and relevance pillars</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <RadarChart data={dimensionRadar}>
                <PolarGrid />
                <PolarAngleAxis dataKey="metric" tick={{ fontSize: 12 }} />
                <Radar dataKey="score" stroke="#4f46e5" fill="#6366f1" fillOpacity={0.35} />
                <Tooltip />
              </RadarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card-surface p-6">
          <h3 className="text-base font-bold text-slate-900">Question-by-Question Scores</h3>
          <p className="text-xs text-slate-500 mb-4">* indicates an adaptive AI follow-up question</p>
          {turnChartData.length > 0 ? (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={turnChartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="label" tick={{ fontSize: 11 }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="overall" name="Overall (%)" fill="#4f46e5" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="communication" name="Communication (%)" fill="#8b5cf6" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="flex h-64 items-center justify-center text-sm text-slate-400">
              No answered questions recorded for this session.
            </div>
          )}
        </div>
      </div>

      {/* Strengths, Weaknesses, Study Topics */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5 text-sm">
        <div className="card-surface p-5 border-emerald-200 bg-emerald-50/40">
          <h3 className="font-bold text-emerald-900 flex items-center gap-2 mb-3">
            <CheckCircle2 className="h-4 w-4 text-emerald-600" /> Strong Areas
          </h3>
          <ul className="space-y-1.5 text-emerald-900 list-disc pl-4">
            {(report.strengths || []).map((s, idx) => (
              <li key={idx}>{s}</li>
            ))}
          </ul>
        </div>

        <div className="card-surface p-5 border-amber-200 bg-amber-50/40">
          <h3 className="font-bold text-amber-900 flex items-center gap-2 mb-3">
            <XCircle className="h-4 w-4 text-amber-600" /> Areas for Improvement
          </h3>
          <ul className="space-y-1.5 text-amber-900 list-disc pl-4">
            {(report.weaknesses?.length ? report.weaknesses : ["No major gaps flagged in answered questions."]).map(
              (w, idx) => (
                <li key={idx}>{w}</li>
              )
            )}
          </ul>
        </div>

        <div className="card-surface p-5 border-indigo-200 bg-indigo-50/40">
          <h3 className="font-bold text-indigo-900 flex items-center gap-2 mb-3">
            <BookOpen className="h-4 w-4 text-indigo-600" /> Recommended Study Plan
          </h3>
          {report.study_topics?.length > 0 && (
            <div className="flex flex-wrap gap-1.5 mb-3">
              {report.study_topics.map((t) => (
                <span key={t} className="rounded-full bg-white border border-indigo-200 px-2.5 py-0.5 text-xs font-semibold text-indigo-700">
                  {t}
                </span>
              ))}
            </div>
          )}
          <ul className="space-y-1.5 text-indigo-900 list-disc pl-4">
            {(report.recommendations || []).map((r, idx) => (
              <li key={idx}>{r}</li>
            ))}
          </ul>
        </div>
      </div>

      {/* Strong vs Weak Answer Highlights */}
      {(report.strong_answers?.length > 0 || report.weak_answers?.length > 0) && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {report.strong_answers?.length > 0 && (
            <div className="card-surface p-6 space-y-3">
              <h3 className="text-base font-bold text-slate-900 flex items-center gap-2">
                <TrendingUp className="h-4 w-4 text-emerald-600" /> Strongest Answers
              </h3>
              {report.strong_answers.map((item, idx) => (
                <div key={idx} className="rounded-xl border border-emerald-200 bg-emerald-50/50 p-4 space-y-1.5">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-bold text-emerald-800">
                      Q{item.turn_number} • {item.topic}
                    </span>
                    <ScoreBadge score={item.overall_score} />
                  </div>
                  <p className="text-sm font-semibold text-slate-900">{item.question_title}</p>
                  <p className="text-xs text-slate-600 italic">&ldquo;{item.candidate_transcript}&rdquo;</p>
                </div>
              ))}
            </div>
          )}

          {report.weak_answers?.length > 0 && (
            <div className="card-surface p-6 space-y-3">
              <h3 className="text-base font-bold text-slate-900 flex items-center gap-2">
                <Sparkles className="h-4 w-4 text-amber-600" /> Suggested Improvements &amp; Sample Answers
              </h3>
              {report.weak_answers.map((item, idx) => (
                <div key={idx} className="rounded-xl border border-amber-200 bg-amber-50/40 p-4 space-y-2">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-bold text-amber-800">
                      Q{item.turn_number} • {item.topic}
                    </span>
                    <ScoreBadge score={item.overall_score} />
                  </div>
                  <p className="text-sm font-semibold text-slate-900">{item.question_title}</p>
                  <p className="text-xs text-slate-600">{item.feedback}</p>
                  {item.suggested_answer && (
                    <div className="rounded-lg bg-white border border-amber-200/70 p-2.5 text-xs text-slate-700">
                      <span className="font-bold text-slate-900">Suggested Answer: </span>
                      {item.suggested_answer}
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Full Question-Wise Evaluation Transcript */}
      {answeredTurns.length > 0 && (
        <div className="card-surface p-6 space-y-4">
          <h3 className="text-base font-bold text-slate-900">Question-Wise Transcript &amp; Evaluation</h3>
          <div className="space-y-4">
            {answeredTurns.map((t) => (
              <div key={t.id} className="rounded-2xl border border-slate-200 p-4 sm:p-5 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="rounded-lg bg-indigo-50 px-2.5 py-1 text-xs font-bold text-indigo-700">
                      Q{t.turn_number}
                    </span>
                    {t.is_follow_up && (
                      <span className="rounded-lg bg-purple-50 px-2.5 py-1 text-xs font-semibold text-purple-700">
                        Adaptive Follow-Up
                      </span>
                    )}
                    <span className="text-xs font-semibold text-slate-500">
                      {t.topic} • {t.difficulty?.toUpperCase()} • {t.answer_source}
                    </span>
                  </div>
                  <ScoreBadge score={t.overall_score || 0} />
                </div>

                <div>
                  <p className="text-sm font-bold text-slate-900">{t.question_text}</p>
                  <p className="mt-2 rounded-xl bg-slate-50 p-3 text-xs text-slate-700 border border-slate-200/70">
                    <strong className="text-slate-900">Your Transcript: </strong>
                    {t.candidate_transcript}
                  </p>
                </div>

                <div className="grid grid-cols-2 sm:grid-cols-5 gap-2 text-center text-xs">
                  {[
                    { k: "Technical", v: t.technical_correctness_score },
                    { k: "Completeness", v: t.completeness_score },
                    { k: "Relevance", v: t.relevance_score },
                    { k: "Communication", v: t.communication_score },
                    { k: "Logic", v: t.logic_score },
                  ].map((m) => (
                    <div key={m.k} className="rounded-lg bg-slate-50 border border-slate-200/60 py-2 px-1">
                      <p className="text-[10px] font-semibold text-slate-500">{m.k}</p>
                      <p className="font-bold text-slate-900">{Number(m.v || 0).toFixed(0)}%</p>
                    </div>
                  ))}
                </div>

                <p className="text-xs text-slate-700 leading-relaxed">{t.feedback}</p>
                {t.reference_answer && (
                  <p className="text-xs text-slate-600 bg-indigo-50/50 border border-indigo-100 rounded-xl p-3">
                    <strong className="text-indigo-900">Model Reference Answer: </strong>
                    {t.reference_answer}
                  </p>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
