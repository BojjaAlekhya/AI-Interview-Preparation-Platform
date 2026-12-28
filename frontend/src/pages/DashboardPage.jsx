import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  BarChart3,
  BrainCircuit,
  CheckCircle2,
  Code2,
  FileText,
  Grid,
  MessageSquareHeart,
  Mic,
  Sparkles,
  Target,
  Timer,
  UserCircle2,
  XCircle,
} from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import api, { extractErrorMessage } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { ErrorBanner, LoadingSpinner, ScoreBadge } from "../components/UIStates";

const SIX_MODULE_LINKS = [
  { to: "/technical", title: "Technical Preparation", icon: BrainCircuit, sub: "Python, SQL, OOP, DSA & MCQs" },
  { to: "/hr", title: "HR Preparation", icon: MessageSquareHeart, sub: "STAR Behavioral & Communication" },
  { to: "/mock-interview", title: "AI Mock Interview", icon: Mic, sub: "Real-Time Voice Interviewer" },
  { to: "/resume", title: "Resume Analyzer", icon: FileText, sub: "Skill Gaps & JD Matching" },
  { to: "/coding", title: "Coding Practice", icon: Code2, sub: "Python & SQL Test Sandbox" },
  { to: "/analytics", title: "Performance Analytics", icon: BarChart3, sub: "History & Readiness Trends" },
];

export default function DashboardPage() {
  const { user: authUser } = useAuth();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadDashboard = async () => {
    setLoading(true);
    setError("");
    try {
      const res = await api.get("/api/analytics/dashboard");
      setData(res.data);
    } catch (err) {
      setError(extractErrorMessage(err, "Failed to load dashboard."));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDashboard();
  }, []);

  if (loading) return <LoadingSpinner label="Loading your preparation dashboard..." />;
  if (error) return <ErrorBanner message={error} onRetry={loadDashboard} />;
  if (!data) return null;

  const { user, stats, charts, weak_topics, strong_topics, recommended_questions, recent_activities } = data;

  return (
    <div className="space-y-6">
      {/* Welcome & Profile Banner (Dark Navy & Purple) */}
      <div className="rounded-3xl border border-indigo-500/30 bg-gradient-to-r from-[#060914] via-[#121938] to-[#23164d] p-6 sm:p-8 text-white shadow-lg">
        <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-6">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-indigo-300">
              {user.target_role} • {user.experience_level}
            </p>
            <h1 className="mt-1 text-2xl sm:text-3xl font-extrabold">
              Welcome back, {user.full_name}
            </h1>
            <p className="mt-2 max-w-2xl text-sm text-slate-300">
              Your overall interview readiness score is{" "}
              <span className="font-bold text-white">{stats.readiness_score}%</span>. Track your progress, review
              strengths &amp; weaknesses, and jump into any preparation module.
            </p>
          </div>
          <div className="flex flex-wrap gap-3">
            <Link
              to="/modules"
              className="inline-flex items-center gap-2 rounded-xl border border-white/20 bg-white/10 px-4 py-2.5 text-sm font-semibold text-white hover:bg-white/20 transition"
            >
              <Grid className="h-4 w-4" /> All 6 Modules
            </Link>
            <Link
              to="/mock-interview"
              className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-indigo-500 to-purple-600 px-4 py-2.5 text-sm font-semibold text-white shadow-md hover:from-indigo-400 hover:to-purple-500 transition"
            >
              <Mic className="h-4 w-4" /> Start AI Mock Interview
            </Link>
          </div>
        </div>

        {/* Overall Preparation Progress Bar */}
        <div className="mt-6">
          <div className="flex items-center justify-between text-xs font-medium text-indigo-200 mb-1.5">
            <span>Overall Preparation Progress</span>
            <span>{stats.preparation_progress}%</span>
          </div>
          <div className="h-2.5 w-full rounded-full bg-white/15 overflow-hidden">
            <div
              className="h-full rounded-full bg-gradient-to-r from-indigo-400 via-purple-400 to-emerald-400 transition-all duration-500"
              style={{ width: `${Math.min(100, stats.preparation_progress)}%` }}
            />
          </div>
        </div>
      </div>

      {/* User Profile Card + Performance Summary Metrics */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        <div className="lg:col-span-4 rounded-2xl border border-slate-800 bg-[#0b1020] p-5 text-slate-100 flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-indigo-600/25 border border-indigo-400/30 text-indigo-300">
                  <UserCircle2 className="h-6 w-6" />
                </div>
                <div className="min-w-0">
                  <p className="truncate text-sm font-bold text-white">{user.full_name}</p>
                  <p className="truncate text-xs text-slate-400">{authUser?.email}</p>
                </div>
              </div>
              <Link to="/profile" className="text-xs font-semibold text-indigo-300 hover:underline">
                Edit
              </Link>
            </div>
            <div className="mt-4 grid grid-cols-2 gap-2 text-xs">
              <div className="rounded-xl bg-white/5 border border-white/10 p-2.5">
                <p className="text-[10px] uppercase text-slate-400">Target Role</p>
                <p className="mt-0.5 font-semibold text-white truncate">{user.target_role}</p>
              </div>
              <div className="rounded-xl bg-white/5 border border-white/10 p-2.5">
                <p className="text-[10px] uppercase text-slate-400">Level</p>
                <p className="mt-0.5 font-semibold text-white truncate">{user.experience_level}</p>
              </div>
            </div>
          </div>
          {authUser?.bio && (
            <p className="mt-3 text-xs text-slate-400 line-clamp-2">{authUser.bio}</p>
          )}
        </div>

        <div className="lg:col-span-8 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[
            {
              label: "Questions Practiced",
              value: `${stats.unique_questions_practiced} / ${stats.total_questions_bank}`,
              sub: `Avg Score: ${stats.avg_interview_score}%`,
              icon: BrainCircuit,
              color: "text-indigo-600 bg-indigo-50",
            },
            {
              label: "Mock Interviews",
              value: stats.mock_interviews_completed,
              sub: "Completed sessions",
              icon: Timer,
              color: "text-purple-600 bg-purple-50",
            },
            {
              label: "Coding Solved",
              value: `${stats.coding_problems_solved} / ${stats.total_coding_problems}`,
              sub: `Coding Avg: ${stats.coding_avg_score}%`,
              icon: Code2,
              color: "text-emerald-600 bg-emerald-50",
            },
            {
              label: "Resume Score",
              value: stats.resumes_analyzed > 0 ? `${stats.latest_resume_score}%` : "Pending",
              sub: `${stats.resumes_analyzed} resume(s)`,
              icon: Target,
              color: "text-blue-600 bg-blue-50",
            },
          ].map(({ label, value, sub, icon: Icon, color }) => (
            <div key={label} className="card-surface p-4 flex flex-col justify-between">
              <div className="flex items-center justify-between">
                <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">{label}</p>
                <div className={`rounded-xl p-2 ${color}`}>
                  <Icon className="h-4 w-4" />
                </div>
              </div>
              <div className="mt-3">
                <p className="text-xl font-bold text-slate-900">{value}</p>
                <p className="mt-1 text-xs text-slate-500">{sub}</p>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Quick Links to All Six Modules */}
      <div className="card-surface p-6 space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-base font-bold text-slate-900">Quick Links to All Six Modules</h2>
          <Link to="/modules" className="text-xs font-semibold text-indigo-600 hover:underline flex items-center gap-1">
            Open Modules Hub <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
          {SIX_MODULE_LINKS.map(({ to, title, icon: Icon, sub }) => (
            <Link
              key={to}
              to={to}
              className="flex items-center justify-between rounded-xl border border-slate-200 p-3.5 hover:border-indigo-400 hover:bg-indigo-50/40 transition group"
            >
              <div className="flex items-center gap-3 min-w-0">
                <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-indigo-50 text-indigo-600">
                  <Icon className="h-4 w-4" />
                </div>
                <div className="min-w-0">
                  <p className="truncate text-sm font-semibold text-slate-900">{title}</p>
                  <p className="truncate text-xs text-slate-500">{sub}</p>
                </div>
              </div>
              <ArrowRight className="h-4 w-4 text-slate-400 group-hover:text-indigo-600 shrink-0" />
            </Link>
          ))}
        </div>
      </div>

      {/* Strengths & Weaknesses + Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card-surface p-6 space-y-4">
          <h2 className="text-base font-bold text-slate-900">Strengths &amp; Weaknesses</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
            <div className="rounded-xl border border-emerald-200 bg-emerald-50/60 p-4 space-y-2">
              <p className="font-bold text-emerald-900 flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4 text-emerald-600" /> Strong Topics
              </p>
              {strong_topics?.length > 0 ? (
                <div className="flex flex-wrap gap-1.5">
                  {strong_topics.map((t) => (
                    <span key={t} className="rounded-md bg-white border border-emerald-200 px-2.5 py-1 font-semibold text-emerald-800">
                      {t}
                    </span>
                  ))}
                </div>
              ) : (
                <p className="text-emerald-800/80">Score 70%+ on topics to build your strengths list.</p>
              )}
            </div>

            <div className="rounded-xl border border-amber-200 bg-amber-50/60 p-4 space-y-2">
              <p className="font-bold text-amber-900 flex items-center gap-1.5">
                <XCircle className="h-4 w-4 text-amber-600" /> Focus Areas
              </p>
              {weak_topics?.length > 0 ? (
                <div className="flex flex-wrap gap-1.5">
                  {weak_topics.map((t) => (
                    <span key={t} className="rounded-md bg-white border border-amber-200 px-2.5 py-1 font-semibold text-amber-800">
                      {t}
                    </span>
                  ))}
                </div>
              ) : (
                <p className="text-amber-800/80">No weak topics detected yet.</p>
              )}
            </div>
          </div>

          <h3 className="text-sm font-bold text-slate-900 pt-2">Topic Performance</h3>
          {charts.topic_breakdown.length > 0 ? (
            <div className="h-52">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={charts.topic_breakdown}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="topic" tick={{ fontSize: 11 }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="avg_score" name="Avg Score (%)" fill="#4f46e5" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="flex h-40 items-center justify-center text-sm text-slate-400">
              Answer Technical or HR questions to view topic performance.
            </div>
          )}
        </div>

        <div className="card-surface p-6">
          <h2 className="text-base font-bold text-slate-900">Recent Score Progression</h2>
          <p className="text-xs text-slate-500 mb-4">Your evaluation scores across recent attempts</p>
          {charts.score_trend.length > 0 ? (
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={charts.score_trend}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="attempt" tick={{ fontSize: 11 }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Area
                    type="monotone"
                    dataKey="score"
                    name="Score (%)"
                    stroke="#4f46e5"
                    fill="#e0e7ff"
                    strokeWidth={2}
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="flex h-72 items-center justify-center text-sm text-slate-400">
              Complete practice questions to plot your score trend.
            </div>
          )}
        </div>
      </div>

      {/* Recommended Practice & Recent Interview Activity */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7 card-surface p-6 space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Sparkles className="h-5 w-5 text-indigo-600" />
              <h2 className="text-base font-bold text-slate-900">Recommended Practice</h2>
            </div>
            <Link to="/technical" className="text-xs font-semibold text-indigo-600 hover:underline flex items-center gap-1">
              Practice All <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
          <div className="space-y-3">
            {recommended_questions.map((item) => (
              <Link
                key={item.id}
                to={item.category === "hr" ? "/hr" : "/technical"}
                className="block rounded-xl border border-slate-200 p-4 hover:border-indigo-400 hover:bg-indigo-50/30 transition"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-semibold text-indigo-600">
                    {item.topic} • {item.category.toUpperCase()}
                  </span>
                  <span className="text-[11px] font-medium text-slate-500">{item.reason}</span>
                </div>
                <p className="mt-1 text-sm font-semibold text-slate-900">{item.title}</p>
                <p className="mt-1 line-clamp-1 text-xs text-slate-500">{item.question_text}</p>
              </Link>
            ))}
          </div>
        </div>

        <div className="lg:col-span-5 card-surface p-6 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-bold text-slate-900">Recent Interview &amp; Practice Activity</h2>
            <Link to="/history" className="text-xs font-semibold text-indigo-600 hover:underline">
              History
            </Link>
          </div>
          {recent_activities.length > 0 ? (
            <div className="space-y-3">
              {recent_activities.map((act) => (
                <div
                  key={act.id}
                  className="flex items-center justify-between gap-3 rounded-xl border border-slate-100 bg-slate-50/70 px-3.5 py-2.5"
                >
                  <div className="min-w-0">
                    <p className="truncate text-sm font-medium text-slate-900">{act.summary}</p>
                    <p className="text-xs text-slate-500 capitalize">
                      {act.activity_type.replace("_", " ")} • {act.topic}
                    </p>
                  </div>
                  {act.score !== null && act.score !== undefined && <ScoreBadge score={act.score} />}
                </div>
              ))}
            </div>
          ) : (
            <p className="text-sm text-slate-500">No activity recorded yet. Start a practice session!</p>
          )}
        </div>
      </div>
    </div>
  );
}
