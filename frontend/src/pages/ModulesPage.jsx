import React from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  BarChart3,
  BrainCircuit,
  CheckCircle2,
  Code2,
  FileText,
  LayoutDashboard,
  MessageSquareHeart,
  Mic,
  Sparkles,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";

const MODULES = [
  {
    number: "Module 1",
    title: "Technical Preparation",
    to: "/technical",
    icon: BrainCircuit,
    accent: "from-indigo-500/20 to-blue-500/10 border-indigo-500/35 text-indigo-300",
    features: [
      "Python, SQL & OOP Concepts",
      "Data Structures & Algorithms",
      "Technical MCQs",
      "NLP Answers & Explanations",
    ],
  },
  {
    number: "Module 2",
    title: "HR Preparation",
    to: "/hr",
    icon: MessageSquareHeart,
    accent: "from-purple-500/20 to-indigo-500/10 border-purple-500/35 text-purple-300",
    features: [
      "Common HR & Behavioral Questions",
      "STAR Method Practice",
      "Communication Practice",
      "AI-Powered Answer Feedback",
    ],
  },
  {
    number: "Module 3",
    title: "AI Mock Interview",
    to: "/mock-interview",
    icon: Mic,
    badge: "Voice AI",
    accent: "from-violet-600/30 to-indigo-600/20 border-violet-400/50 text-violet-200",
    features: [
      "Real-Time Voice (STT + TTS)",
      "Technical, HR & Mixed Tracks",
      "Job Role & Difficulty Selection",
      "AI Follow-Ups & Full Report",
    ],
  },
  {
    number: "Module 4",
    title: "Resume Analyzer",
    to: "/resume",
    icon: FileText,
    accent: "from-blue-500/20 to-cyan-500/10 border-blue-500/35 text-blue-300",
    features: [
      "PDF & DOCX Resume Upload",
      "Skill Extraction & Gap Analysis",
      "Job Description Matching",
      "Resume Readiness Evaluation",
    ],
  },
  {
    number: "Module 5",
    title: "Coding Practice",
    to: "/coding",
    icon: Code2,
    accent: "from-emerald-500/15 to-indigo-500/10 border-emerald-500/35 text-emerald-300",
    features: [
      "Python Coding Questions",
      "SQL Query Challenges",
      "Live Code Editor & Test Cases",
      "Automated Results & Hints",
    ],
  },
  {
    number: "Module 6",
    title: "Performance Analytics",
    to: "/analytics",
    icon: BarChart3,
    accent: "from-fuchsia-500/20 to-indigo-500/10 border-fuchsia-500/35 text-fuchsia-300",
    features: [
      "Interview History & Scores",
      "Strengths & Weaknesses",
      "Module-Wise Performance",
      "Overall Readiness Tracking",
    ],
  },
];

export default function ModulesPage() {
  const { user } = useAuth();

  return (
    <div className="space-y-6">
      {/* Dark Navy & Purple Hub Header */}
      <div className="rounded-3xl border border-indigo-500/30 bg-gradient-to-br from-[#060914] via-[#0e1530] to-[#1e1545] p-6 sm:p-8 text-white shadow-xl">
        <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-6">
          <div>
            <div className="inline-flex items-center gap-2 rounded-full border border-indigo-400/30 bg-indigo-500/15 px-3.5 py-1 text-xs font-semibold text-indigo-200 mb-3">
              <Sparkles className="h-3.5 w-3.5 text-indigo-300" />
              PrepPulse AI Learning Hub
            </div>
            <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight">
              Welcome, {user?.full_name || "Candidate"} — Choose Your Preparation Module
            </h1>
            <p className="mt-2 max-w-2xl text-sm text-slate-300">
              Target Role: <strong className="text-white">{user?.target_role || "Software Engineer"}</strong> •{" "}
              {user?.experience_level || "Entry Level"}. Select any of the six AI-powered modules below or open your
              analytics dashboard.
            </p>
          </div>

          <div className="flex flex-wrap gap-3 shrink-0">
            <Link
              to="/dashboard"
              className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-indigo-500 to-purple-600 px-5 py-3 text-sm font-semibold text-white shadow-lg shadow-indigo-600/25 hover:from-indigo-400 hover:to-purple-500 transition"
            >
              <LayoutDashboard className="h-4 w-4" />
              Go to Dashboard
            </Link>
          </div>
        </div>
      </div>

      {/* Six Clickable Module Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-6">
        {MODULES.map(({ number, title, to, icon: Icon, badge, accent, features }) => (
          <Link
            key={to}
            to={to}
            className="group relative flex flex-col justify-between rounded-2xl border border-slate-800/80 bg-[#0b1020] p-6 text-slate-100 shadow-lg hover:border-indigo-400/60 hover:-translate-y-0.5 transition duration-200"
          >
            <div>
              <div className="flex items-center justify-between gap-3">
                <div
                  className={`flex h-12 w-12 items-center justify-center rounded-2xl border bg-gradient-to-br ${accent}`}
                >
                  <Icon className="h-6 w-6" />
                </div>
                <div className="flex items-center gap-2">
                  {badge && (
                    <span className="rounded-full bg-indigo-500/25 border border-indigo-400/35 px-2.5 py-0.5 text-[10px] font-bold uppercase text-indigo-200">
                      {badge}
                    </span>
                  )}
                  <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                    {number}
                  </span>
                </div>
              </div>

              <h2 className="mt-4 text-lg font-bold text-white group-hover:text-indigo-300 transition">
                {title}
              </h2>

              <ul className="mt-3.5 space-y-2">
                {features.map((feat) => (
                  <li key={feat} className="flex items-center gap-2 text-xs text-slate-300">
                    <CheckCircle2 className="h-3.5 w-3.5 text-indigo-400 shrink-0" />
                    <span>{feat}</span>
                  </li>
                ))}
              </ul>
            </div>

            <div className="mt-6 flex items-center justify-between border-t border-white/10 pt-4 text-xs font-semibold text-indigo-300 group-hover:text-white transition">
              <span>Launch {title}</span>
              <ArrowRight className="h-4 w-4 group-hover:translate-x-0.5 transition" />
            </div>
          </Link>
        ))}
      </div>
    </div>
  );
}
