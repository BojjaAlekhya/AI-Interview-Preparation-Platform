import React, { useState } from "react";
import { CheckCircle2, Save, UserCircle2 } from "lucide-react";
import api, { extractErrorMessage } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { ErrorBanner } from "../components/UIStates";

export default function ProfilePage() {
  const { user, updateUserLocal } = useAuth();
  const [form, setForm] = useState({
    full_name: user?.full_name || "",
    target_role: user?.target_role || "Software Engineer",
    experience_level: user?.experience_level || "Entry Level",
    bio: user?.bio || "",
  });
  const [saving, setSaving] = useState(false);
  const [savedMsg, setSavedMsg] = useState("");
  const [error, setError] = useState("");

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError("");
    setSavedMsg("");
    try {
      const { data } = await api.put("/api/auth/profile", form);
      updateUserLocal(data);
      setSavedMsg("Profile updated successfully.");
    } catch (err) {
      setError(extractErrorMessage(err, "Failed to update profile."));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="max-w-2xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Candidate Profile</h1>
        <p className="mt-1 text-sm text-slate-600">
          Customize your target role and background so recommendations stay aligned with your goals.
        </p>
      </div>

      <ErrorBanner message={error} />

      {savedMsg && (
        <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">
          <CheckCircle2 className="h-4 w-4 text-emerald-600" />
          {savedMsg}
        </div>
      )}

      <form onSubmit={handleSave} className="card-surface p-6 space-y-5">
        <div className="flex items-center gap-3 pb-4 border-b border-slate-200">
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-indigo-50 text-indigo-600">
            <UserCircle2 className="h-7 w-7" />
          </div>
          <div>
            <p className="font-bold text-slate-900">{user?.full_name}</p>
            <p className="text-xs text-slate-500">{user?.email}</p>
          </div>
        </div>

        <div>
          <label className="block text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1.5">
            Full Name
          </label>
          <input
            type="text"
            required
            minLength={2}
            value={form.full_name}
            onChange={(e) => setForm({ ...form, full_name: e.target.value })}
            className="w-full rounded-xl border border-slate-200 px-3.5 py-2.5 text-sm focus:border-indigo-500 focus:outline-none"
          />
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1.5">
              Target Role
            </label>
            <input
              type="text"
              value={form.target_role}
              onChange={(e) => setForm({ ...form, target_role: e.target.value })}
              className="w-full rounded-xl border border-slate-200 px-3.5 py-2.5 text-sm focus:border-indigo-500 focus:outline-none"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1.5">
              Experience Level
            </label>
            <select
              value={form.experience_level}
              onChange={(e) => setForm({ ...form, experience_level: e.target.value })}
              className="w-full rounded-xl border border-slate-200 px-3.5 py-2.5 text-sm focus:border-indigo-500 focus:outline-none"
            >
              <option>Student / Intern</option>
              <option>Entry Level</option>
              <option>1-3 Years</option>
              <option>3+ Years</option>
            </select>
          </div>
        </div>

        <div>
          <label className="block text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1.5">
            Short Bio / Focus Areas
          </label>
          <textarea
            rows={4}
            value={form.bio}
            onChange={(e) => setForm({ ...form, bio: e.target.value })}
            placeholder="E.g., Final-year CS student preparing for Python Backend and ML Engineer interviews."
            className="w-full rounded-xl border border-slate-200 p-3.5 text-sm focus:border-indigo-500 focus:outline-none"
          />
        </div>

        <button
          type="submit"
          disabled={saving}
          className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60 transition"
        >
          <Save className="h-4 w-4" />
          {saving ? "Saving..." : "Save Changes"}
        </button>
      </form>
    </div>
  );
}
