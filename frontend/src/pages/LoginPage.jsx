import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Activity, Eye, EyeOff, Sparkles } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { extractErrorMessage } from "../api/client";
import { ErrorBanner } from "../components/UIStates";

export default function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [showForgotInfo, setShowForgotInfo] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      await login(email.trim(), password);
      navigate("/modules");
    } catch (err) {
      setError(extractErrorMessage(err, "Login failed. Check your email and password."));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen w-full overflow-x-hidden bg-[#070913] text-slate-100 grid grid-cols-1 lg:grid-cols-2">
      {/* Left Section: Branding, Glowing AI Robot Illustration & Welcome Copy */}
      <section className="relative flex flex-col justify-between overflow-hidden bg-gradient-to-br from-[#0b0d1e] via-[#0a0c1b] to-[#120d26] px-6 sm:px-10 lg:px-12 py-6 lg:py-8 lg:border-r lg:border-white/5">
        {/* Subtle Purple & Navy Ambient Glows */}
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -top-24 -left-24 h-72 w-72 rounded-full bg-indigo-600/15 blur-[110px]"
        />
        <div
          aria-hidden="true"
          className="pointer-events-none absolute bottom-0 right-0 h-80 w-80 rounded-full bg-purple-700/20 blur-[120px]"
        />

        {/* Top-Left Logo & Branding */}
        <div className="relative z-10">
          <Link to="/" className="inline-flex items-center gap-3 group">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-indigo-400/40 bg-gradient-to-br from-indigo-600/35 to-purple-600/35 text-indigo-200 shadow-[0_0_20px_rgba(99,102,241,0.3)]">
              <Activity className="h-5 w-5" />
            </div>
            <div>
              <p className="text-lg font-bold tracking-tight text-white leading-none">
                PrepPulse <span className="text-purple-400">AI</span>
              </p>
              <p className="mt-1 text-[10px] font-medium uppercase tracking-[0.14em] text-slate-400">
                AI Interview Preparation
              </p>
            </div>
          </Link>
        </div>

        {/* Center Glowing AI Robot Illustration */}
        <div className="relative z-10 my-4 lg:my-2 flex items-center justify-center">
          <div className="relative w-full max-w-[360px] sm:max-w-[440px] lg:max-w-[480px]">
            <div
              aria-hidden="true"
              className="pointer-events-none absolute inset-6 rounded-full bg-purple-600/20 blur-3xl"
            />
            <div className="relative overflow-hidden rounded-3xl">
              <img
                src="/images/login-ai-robot.jpg"
                alt="Glowing AI robot coach surrounded by floating interview analytics"
                className="block w-full h-auto max-h-[260px] lg:max-h-[340px] object-contain mx-auto select-none"
              />
              {/* Soft vignette edge blend into dark navy background */}
              <div
                aria-hidden="true"
                className="pointer-events-none absolute inset-0"
                style={{
                  background:
                    "radial-gradient(circle at 50% 50%, transparent 52%, rgba(11, 13, 30, 0.72) 86%, rgba(11, 13, 30, 0.96) 100%)",
                }}
              />
            </div>
          </div>
        </div>

        {/* Bottom-Left Heading & Description */}
        <div className="relative z-10 max-w-md space-y-2.5 text-center lg:text-left mx-auto lg:mx-0">
          <h2 className="text-2xl sm:text-3xl lg:text-[34px] font-extrabold tracking-tight text-white leading-[1.18]">
            Welcome back.
            <br />
            <span className="bg-gradient-to-r from-indigo-400 via-violet-400 to-purple-400 bg-clip-text text-transparent">
              Keep leveling up.
            </span>
          </h2>
          <p className="text-xs sm:text-sm text-slate-400 leading-relaxed">
            Pick up right where you left off with personalized AI feedback and progress tracking.
          </p>
        </div>
      </section>

      {/* Right Section: Sign-In Form */}
      <section className="relative flex flex-col justify-between bg-[#070913] px-5 sm:px-10 py-6 lg:py-8">
        {/* Top-Right Create Account Link */}
        <div className="flex justify-end">
          <p className="text-xs sm:text-sm text-slate-400">
            Don&apos;t have an account?{" "}
            <Link to="/register" className="font-semibold text-purple-400 hover:text-purple-300 transition">
              Create Account
            </Link>
          </p>
        </div>

        {/* Centered Login Card Container */}
        <div className="my-auto flex flex-col items-center justify-center py-6">
          <div className="text-center mb-6">
            <Link
              to="/"
              className="inline-flex items-center gap-2 text-sm font-bold text-slate-200 hover:text-white transition"
            >
              <Sparkles className="h-4 w-4 text-indigo-400" />
              <span>PrepPulse AI</span>
            </Link>
            <h1 className="mt-2.5 text-2xl sm:text-3xl font-extrabold tracking-tight text-white">
              Welcome Back
            </h1>
            <p className="mt-1.5 text-xs sm:text-sm text-slate-400">
              Sign in to continue your interview preparation.
            </p>
          </div>

          <div className="w-full max-w-[430px] rounded-2xl border border-white/10 bg-[#0d1020]/90 p-6 sm:p-7 shadow-[0_20px_60px_-15px_rgba(0,0,0,0.75)] backdrop-blur-xl space-y-4">
            <ErrorBanner message={error} />

            {showForgotInfo && (
              <div className="rounded-xl border border-indigo-500/30 bg-indigo-500/10 px-3.5 py-2.5 text-xs text-indigo-200">
                Email password reset is not enabled in local mode. If you forgot your credentials, create a new
                account or contact your administrator.
              </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-4">
              <div>
                <label
                  htmlFor="login-email"
                  className="block text-[11px] font-semibold uppercase tracking-wider text-slate-400 mb-1.5"
                >
                  Email Address
                </label>
                <input
                  id="login-email"
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@example.com"
                  className="w-full rounded-xl border border-white/10 bg-[#12162b] px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:border-purple-400 focus:outline-none focus:ring-1 focus:ring-purple-400/40 transition"
                />
              </div>

              <div>
                <div className="flex items-center justify-between mb-1.5">
                  <label
                    htmlFor="login-password"
                    className="block text-[11px] font-semibold uppercase tracking-wider text-slate-400"
                  >
                    Password
                  </label>
                  <button
                    type="button"
                    onClick={() => setShowForgotInfo((v) => !v)}
                    className="text-[11px] font-medium text-slate-400 hover:text-purple-300 transition"
                  >
                    Forgot password?
                  </button>
                </div>
                <div className="relative">
                  <input
                    id="login-password"
                    type={showPassword ? "text" : "password"}
                    required
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Enter your password"
                    className="w-full rounded-xl border border-white/10 bg-[#12162b] px-3.5 py-2.5 pr-11 text-sm text-white placeholder-slate-500 focus:border-purple-400 focus:outline-none focus:ring-1 focus:ring-purple-400/40 transition"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword((v) => !v)}
                    aria-label={showPassword ? "Hide password" : "Show password"}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-white transition"
                  >
                    {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </button>
                </div>
              </div>

              <button
                type="submit"
                disabled={loading}
                className="w-full rounded-xl bg-gradient-to-r from-[#6d5dfc] via-[#7c3aed] to-[#8b5cf6] py-2.5 text-sm font-semibold text-white shadow-[0_8px_24px_rgba(124,58,237,0.35)] hover:from-[#7c6ef8] hover:to-[#9b6bf9] disabled:opacity-60 transition"
              >
                {loading ? "Signing in..." : "Sign In"}
              </button>
            </form>

            <p className="pt-1 text-center text-xs sm:text-sm text-slate-400">
              Don&apos;t have an account?{" "}
              <Link to="/register" className="font-semibold text-purple-400 hover:text-purple-300 transition">
                Create Account
              </Link>
            </p>
          </div>
        </div>

        <div className="hidden lg:block h-4" aria-hidden="true" />
      </section>
    </div>
  );
}
