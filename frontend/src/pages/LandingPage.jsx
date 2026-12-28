import React from "react";
import { Link } from "react-router-dom";
import { ArrowRight, Sparkles } from "lucide-react";
import { useAuth } from "../context/AuthContext";

export default function LandingPage() {
  const { user } = useAuth();

  return (
    <div className="min-h-screen bg-[#060914] text-slate-100 overflow-x-hidden flex flex-col">
      {/* Existing Navbar */}
      <header className="relative z-20 mx-auto w-full max-w-7xl flex items-center justify-between gap-3 px-4 sm:px-6 py-4 border-b border-white/5 bg-[#060914]/80 backdrop-blur-md">
        <Link to="/" className="flex items-center gap-2.5 shrink-0">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-600 to-purple-600 text-white shadow-sm">
            <Sparkles className="h-5 w-5" />
          </div>
          <span className="whitespace-nowrap text-base sm:text-lg font-bold tracking-tight text-white">
            PrepPulse AI
          </span>
        </Link>
        <div className="flex items-center gap-2 sm:gap-3 shrink-0">
          {user ? (
            <>
              <Link
                to="/modules"
                className="whitespace-nowrap rounded-xl px-3 sm:px-4 py-2 text-xs sm:text-sm font-semibold text-slate-300 hover:text-white transition"
              >
                Modules
              </Link>
              <Link
                to="/dashboard"
                className="whitespace-nowrap rounded-xl bg-indigo-600 px-3.5 sm:px-4 py-2 text-xs sm:text-sm font-semibold text-white hover:bg-indigo-500 transition"
              >
                Go to Dashboard
              </Link>
            </>
          ) : (
            <>
              <Link
                to="/login"
                className="whitespace-nowrap rounded-xl px-3 sm:px-4 py-2 text-xs sm:text-sm font-semibold text-slate-300 hover:text-white transition"
              >
                Sign In
              </Link>
              <Link
                to="/register"
                className="whitespace-nowrap rounded-xl bg-indigo-600 px-3.5 sm:px-4 py-2 text-xs sm:text-sm font-semibold text-white hover:bg-indigo-500 transition"
              >
                Get Started
              </Link>
            </>
          )}
        </div>
      </header>

      {/* Full-Width Hero Background Section (Cards hidden per design requirement) */}
      <section className="relative w-full flex-1 flex items-center justify-center min-h-[calc(100vh-73px)]">
        {/* Background Image */}
        <div className="absolute inset-0 overflow-hidden pointer-events-none">
          <img
            src="/images/ai-interview-hero.jpg"
            alt="Human candidate interacting with an AI interviewer"
            className="h-full w-full object-cover object-center opacity-80"
          />
          {/* Subtle Dark Navy & Radial Readability Overlay */}
          <div className="absolute inset-0 bg-gradient-to-b from-[#060914]/75 via-[#070b1a]/45 to-[#060914]" />
          <div
            className="absolute inset-0"
            style={{
              background:
                "radial-gradient(circle at 50% 42%, rgba(6, 9, 20, 0.72) 0%, rgba(6, 9, 20, 0.35) 55%, rgba(6, 9, 20, 0.82) 100%)",
            }}
          />
          {/* Subtle Blue & Purple Center Glow */}
          <div className="absolute left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 h-72 w-[36rem] max-w-full rounded-full bg-gradient-to-r from-blue-600/20 via-indigo-500/20 to-purple-600/20 blur-3xl" />
        </div>

        {/* Centered Hero Content */}
        <div className="relative z-10 mx-auto max-w-5xl px-4 sm:px-6 py-16 sm:py-20 text-center animate-hero-fade-in">
          <div className="inline-flex items-center gap-2 rounded-full border border-indigo-400/25 bg-[#0c1224]/75 backdrop-blur-md px-4 py-1.5 text-xs font-medium text-indigo-200 shadow-sm mb-6">
            <Sparkles className="h-3.5 w-3.5 text-indigo-400" />
            PrepPulse AI
          </div>

          <h1 className="mx-auto max-w-4xl text-4xl sm:text-5xl lg:text-6xl font-extrabold tracking-tight text-white leading-[1.12] drop-shadow-sm">
            Your{" "}
            <span className="bg-gradient-to-r from-indigo-400 via-purple-400 to-blue-400 bg-clip-text text-transparent">
              AI Coach
            </span>{" "}
            for Career
            <br className="hidden sm:inline" /> Success
          </h1>

          <p className="mx-auto mt-5 max-w-xl text-base sm:text-xl font-normal text-slate-200/90 tracking-wide">
            Learn. Practice. Improve. Succeed.
          </p>

          <div className="mt-9 flex flex-wrap items-center justify-center gap-4">
            <Link
              to={user ? "/modules" : "/register"}
              className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-indigo-600 via-violet-600 to-indigo-500 px-6 py-3.5 text-sm font-semibold text-white shadow-lg shadow-indigo-600/35 hover:from-indigo-500 hover:to-purple-500 transition"
            >
              {user ? "Explore Modules" : "Create Free Account"}
              <ArrowRight className="h-4 w-4" />
            </Link>
            <Link
              to={user ? "/dashboard" : "/login"}
              className="inline-flex items-center gap-2 rounded-xl border border-slate-700/80 bg-[#0d1326]/75 backdrop-blur-md px-6 py-3.5 text-sm font-semibold text-slate-200 hover:bg-slate-800/80 hover:border-slate-600 transition"
            >
              {user ? "Open Dashboard" : "Sign In to Practice"}
            </Link>
          </div>
        </div>
      </section>
    </div>
  );
}
