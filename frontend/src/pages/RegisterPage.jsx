import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  BarChart2,
  Briefcase,
  ChevronDown,
  Eye,
  EyeOff,
  GraduationCap,
  Lock,
  Mail,
  User,
  UserPlus,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { extractErrorMessage } from "../api/client";
import { ErrorBanner } from "../components/UIStates";

const TARGET_ROLES = [
  "Software Engineer",
  "Python Developer",
  "Full Stack Developer",
  "Data Analyst",
  "Data Scientist",
  "Machine Learning Engineer",
];

const EXPERIENCE_LEVELS = [
  "Student / Intern",
  "Entry Level",
  "1-3 Years",
  "3+ Years",
];

export default function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({
    full_name: "",
    email: "",
    password: "",
    confirm_password: "",
    target_role: "",
    experience_level: "",
  });
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");

    if (form.full_name.trim().length < 2) {
      setError("Full name must be at least 2 characters.");
      return;
    }
    if (form.password.length < 8) {
      setError("Password must be at least 8 characters long.");
      return;
    }
    if (!/[a-zA-Z]/.test(form.password) || !/\d/.test(form.password)) {
      setError("Password must contain at least one letter and one number.");
      return;
    }
    if (form.password !== form.confirm_password) {
      setError("Password and Confirm Password do not match.");
      return;
    }

    setLoading(true);
    try {
      await register({
        full_name: form.full_name.trim(),
        email: form.email.trim(),
        password: form.password,
        target_role: form.target_role || "Software Engineer",
        experience_level: form.experience_level || "Entry Level",
      });
      navigate("/modules");
    } catch (err) {
      setError(extractErrorMessage(err, "Registration failed. Please check your details."));
    } finally {
      setLoading(false);
    }
  };

  const passwordsMismatch =
    form.confirm_password.length > 0 && form.password !== form.confirm_password;

  return (
    <div className="relative min-h-screen overflow-hidden bg-[#05030b] text-slate-100 flex flex-col">
      {/* Ambient Black & Purple Background Glows */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -top-32 -left-24 h-[420px] w-[420px] max-w-full rounded-full bg-purple-700/20 blur-[120px]"
      />
      <div
        aria-hidden="true"
        className="pointer-events-none absolute bottom-0 left-1/4 h-[360px] w-[520px] max-w-full rounded-full bg-violet-700/20 blur-[130px]"
      />
      <div
        aria-hidden="true"
        className="pointer-events-none absolute top-1/3 right-0 h-[440px] w-[440px] max-w-full rounded-full bg-purple-600/20 blur-[140px]"
      />

      {/* Top Header */}
      <header className="relative z-10 mx-auto flex w-full max-w-[1440px] items-center justify-between gap-2 px-4 sm:px-6 lg:px-12 pt-3.5 pb-1">
        <Link to="/" className="flex items-center gap-2 sm:gap-2.5 group min-w-0">
          <div className="flex h-8 w-8 sm:h-9 sm:w-9 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-violet-600 to-purple-700 text-white shadow-lg shadow-purple-700/35">
            <GraduationCap className="h-4 w-4 sm:h-5 sm:w-5" />
          </div>
          <div className="min-w-0">
            <p className="text-base sm:text-lg font-extrabold tracking-tight text-white leading-none truncate">
              PrepPulse <span className="text-purple-400">AI</span>
            </p>
            <p className="mt-0.5 text-[9px] sm:text-[10px] font-medium text-slate-300/85 truncate">
              AI Interview Preparation Platform
            </p>
          </div>
        </Link>

        <p className="text-[11px] sm:text-sm text-slate-300 text-right leading-tight shrink-0">
          <span className="hidden sm:inline">Already have an account? </span>
          <Link to="/login" className="font-semibold text-purple-400 hover:text-purple-300 transition whitespace-nowrap">
            Sign In
          </Link>
        </p>
      </header>

      {/* Main Wide 50/50 Two-Column Content */}
      <main className="relative z-10 mx-auto grid w-full max-w-[1440px] flex-1 grid-cols-1 lg:grid-cols-2 items-center gap-5 sm:gap-6 lg:gap-12 px-4 sm:px-6 lg:px-12 py-3 lg:py-4">
        {/* Left Section (~50%): Headline + AI Student & Robot Illustration */}
        <div className="min-w-0 w-full flex flex-col justify-center items-center lg:items-start text-center lg:text-left space-y-3.5">
          <div className="w-full">
            <h1 className="text-[26px] sm:text-4xl font-extrabold tracking-tight text-white leading-[1.15]">
              Build Your Career
              <br className="sm:hidden" />{" "}
              <span className="whitespace-nowrap">
                with{" "}
                <span className="relative inline-block italic bg-gradient-to-r from-violet-400 via-purple-400 to-fuchsia-400 bg-clip-text text-transparent pr-1">
                  PrepPulse AI
                  <svg
                    aria-hidden="true"
                    viewBox="0 0 260 18"
                    className="absolute -bottom-2 left-0 w-full h-2.5 text-purple-500"
                    fill="none"
                  >
                    <path
                      d="M4 12 C 70 3, 180 2, 256 9"
                      stroke="currentColor"
                      strokeWidth="3.5"
                      strokeLinecap="round"
                    />
                  </svg>
                </span>
              </span>
            </h1>
          </div>

          <div className="relative w-full max-w-[340px] sm:max-w-[460px] lg:max-w-[500px]">
            <div className="relative overflow-hidden rounded-3xl">
              <img
                src="/images/register-ai-illustration.jpg"
                alt="Student practicing coding and interview preparation with an AI robot coach"
                className="block w-full h-auto max-h-[370px] object-contain mx-auto select-none"
              />
              {/* Soft edge blend into black-purple background */}
              <div
                aria-hidden="true"
                className="pointer-events-none absolute inset-0 bg-gradient-to-t from-[#05030b]/65 via-transparent to-[#05030b]/55"
              />
              <div
                aria-hidden="true"
                className="pointer-events-none absolute inset-0 bg-gradient-to-r from-transparent via-transparent to-[#05030b]/70"
              />
            </div>
          </div>
        </div>

        {/* Right Section (~50%): Wider & Compact Registration Card */}
        <div className="min-w-0 w-full flex justify-center lg:justify-end">
          <div className="w-full max-w-[540px] rounded-3xl border border-purple-500/45 bg-[#0b0716]/90 p-5 sm:p-6 shadow-[0_0_50px_-12px_rgba(147,51,234,0.42)] backdrop-blur-xl space-y-3">
            {/* Card Header */}
            <div className="flex items-center gap-3.5">
              <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full border border-purple-500/50 bg-purple-950/60 text-purple-400 shadow-[0_0_20px_rgba(168,85,247,0.35)]">
                <UserPlus className="h-5 w-5" />
              </div>
              <div>
                <h2 className="text-xl sm:text-2xl font-extrabold tracking-tight text-white leading-tight">
                  Create <span className="text-purple-400">Account</span>
                </h2>
                <p className="mt-0.5 text-xs text-slate-300/80">
                  Start your journey towards a successful career
                </p>
              </div>
            </div>

            <ErrorBanner message={error} />

            <form onSubmit={handleSubmit} className="space-y-2.5">
              {/* 1. Full Name */}
              <div className="relative">
                <User className="pointer-events-none absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-300" />
                <input
                  type="text"
                  required
                  minLength={2}
                  aria-label="Full Name"
                  value={form.full_name}
                  onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                  placeholder="Full Name"
                  className="w-full rounded-xl border border-purple-500/25 bg-[#120d22]/95 py-2 pl-10 pr-4 text-sm text-white placeholder-slate-400 focus:border-purple-400 focus:outline-none focus:ring-1 focus:ring-purple-400/40 transition"
                />
              </div>

              {/* 2. Email Address */}
              <div className="relative">
                <Mail className="pointer-events-none absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-300" />
                <input
                  type="email"
                  required
                  aria-label="Email Address"
                  value={form.email}
                  onChange={(e) => setForm({ ...form, email: e.target.value })}
                  placeholder="Email Address"
                  className="w-full rounded-xl border border-purple-500/25 bg-[#120d22]/95 py-2 pl-10 pr-4 text-sm text-white placeholder-slate-400 focus:border-purple-400 focus:outline-none focus:ring-1 focus:ring-purple-400/40 transition"
                />
              </div>

              {/* 3. Password */}
              <div className="relative">
                <Lock className="pointer-events-none absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-300" />
                <input
                  type={showPassword ? "text" : "password"}
                  required
                  minLength={8}
                  aria-label="Password"
                  value={form.password}
                  onChange={(e) => setForm({ ...form, password: e.target.value })}
                  placeholder="Password"
                  className="w-full rounded-xl border border-purple-500/25 bg-[#120d22]/95 py-2 pl-10 pr-10 text-sm text-white placeholder-slate-400 focus:border-purple-400 focus:outline-none focus:ring-1 focus:ring-purple-400/40 transition"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((v) => !v)}
                  aria-label={showPassword ? "Hide password" : "Show password"}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-300 hover:text-white transition"
                >
                  {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>

              {/* 4. Confirm Password */}
              <div>
                <div className="relative">
                  <Lock className="pointer-events-none absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-300" />
                  <input
                    type={showConfirmPassword ? "text" : "password"}
                    required
                    minLength={8}
                    aria-label="Confirm Password"
                    value={form.confirm_password}
                    onChange={(e) => setForm({ ...form, confirm_password: e.target.value })}
                    placeholder="Confirm Password"
                    className={`w-full rounded-xl border bg-[#120d22]/95 py-2 pl-10 pr-10 text-sm text-white placeholder-slate-400 focus:outline-none transition ${
                      passwordsMismatch
                        ? "border-rose-500 focus:border-rose-400"
                        : "border-purple-500/25 focus:border-purple-400 focus:ring-1 focus:ring-purple-400/40"
                    }`}
                  />
                  <button
                    type="button"
                    onClick={() => setShowConfirmPassword((v) => !v)}
                    aria-label={showConfirmPassword ? "Hide confirm password" : "Show confirm password"}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-300 hover:text-white transition"
                  >
                    {showConfirmPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </button>
                </div>
                {passwordsMismatch && (
                  <p className="mt-1 text-[11px] font-medium text-rose-400">
                    Passwords do not match.
                  </p>
                )}
              </div>

              {/* 5 & 6. Target Role and Experience Level (side-by-side on desktop/tablet) */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-0.5">
                <div className="space-y-1">
                  <label
                    htmlFor="target-role-select"
                    className="flex items-center gap-1.5 text-xs font-semibold text-slate-200"
                  >
                    <Briefcase className="h-3.5 w-3.5 text-slate-300" />
                    Target Role
                  </label>
                  <div className="relative">
                    <select
                      id="target-role-select"
                      value={form.target_role}
                      onChange={(e) => setForm({ ...form, target_role: e.target.value })}
                      className={`w-full appearance-none rounded-xl border border-purple-500/25 bg-[#120d22]/95 py-2 pl-3.5 pr-9 text-[13px] focus:border-purple-400 focus:outline-none focus:ring-1 focus:ring-purple-400/40 transition ${
                        form.target_role ? "text-white" : "text-slate-400"
                      }`}
                    >
                      <option value="">Select Target Role</option>
                      {TARGET_ROLES.map((role) => (
                        <option key={role} value={role} className="bg-[#0e0a1b] text-white">
                          {role}
                        </option>
                      ))}
                    </select>
                    <ChevronDown className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-300" />
                  </div>
                </div>

                <div className="space-y-1">
                  <label
                    htmlFor="experience-level-select"
                    className="flex items-center gap-1.5 text-xs font-semibold text-slate-200"
                  >
                    <BarChart2 className="h-3.5 w-3.5 text-slate-300" />
                    Experience Level
                  </label>
                  <div className="relative">
                    <select
                      id="experience-level-select"
                      value={form.experience_level}
                      onChange={(e) => setForm({ ...form, experience_level: e.target.value })}
                      className={`w-full appearance-none rounded-xl border border-purple-500/25 bg-[#120d22]/95 py-2 pl-3.5 pr-9 text-[13px] focus:border-purple-400 focus:outline-none focus:ring-1 focus:ring-purple-400/40 transition ${
                        form.experience_level ? "text-white" : "text-slate-400"
                      }`}
                    >
                      <option value="">Select Experience Level</option>
                      {EXPERIENCE_LEVELS.map((level) => (
                        <option key={level} value={level} className="bg-[#0e0a1b] text-white">
                          {level}
                        </option>
                      ))}
                    </select>
                    <ChevronDown className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-300" />
                  </div>
                </div>
              </div>

              {/* Create Account Button */}
              <div className="pt-1.5">
                <button
                  type="submit"
                  disabled={loading}
                  className="flex w-full items-center justify-center gap-2 rounded-full bg-gradient-to-r from-[#7c3aed] via-[#8b5cf6] to-[#6d28d9] py-2.5 text-sm font-bold text-white shadow-[0_8px_24px_rgba(124,58,237,0.45)] hover:from-[#8b5cf6] hover:to-[#7c3aed] disabled:opacity-60 transition"
                >
                  <UserPlus className="h-4 w-4" />
                  {loading ? "Creating account..." : "Create Account"}
                </button>
              </div>
            </form>

            {/* OR Divider & Sign In Link */}
            <div className="space-y-2 pt-0.5">
              <div className="flex items-center gap-3">
                <span className="h-px flex-1 bg-purple-500/20" />
                <span className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">
                  OR
                </span>
                <span className="h-px flex-1 bg-purple-500/20" />
              </div>

              <p className="text-center text-xs text-slate-300">
                Already have an account?{" "}
                <Link to="/login" className="font-semibold text-purple-400 hover:text-purple-300 transition">
                  Sign In
                </Link>
              </p>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}
