import React, { useEffect, useState } from "react";
import { CheckCircle2, FileText, Sparkles, UploadCloud } from "lucide-react";
import api, { extractErrorMessage } from "../api/client";
import { ErrorBanner, LoadingSpinner, ScoreBadge } from "../components/UIStates";

export default function ResumeAnalysisPage() {
  const [selectedFile, setSelectedFile] = useState(null);
  const [jobDescription, setJobDescription] = useState("");
  const [analysis, setAnalysis] = useState(null);
  const [history, setHistory] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [loadingHistory, setLoadingHistory] = useState(true);
  const [error, setError] = useState("");

  const fetchHistory = async () => {
    setLoadingHistory(true);
    try {
      const { data } = await api.get("/api/resume/history");
      setHistory(data);
      if (data.length > 0 && !analysis) {
        setAnalysis(data[0]);
      }
    } catch (err) {
      setError(extractErrorMessage(err, "Failed to load resume history."));
    } finally {
      setLoadingHistory(false);
    }
  };

  useEffect(() => {
    fetchHistory();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleUpload = async (e) => {
    e.preventDefault();
    if (!selectedFile) {
      setError("Please select a PDF or DOCX resume file first.");
      return;
    }
    setUploading(true);
    setError("");
    try {
      const formData = new FormData();
      formData.append("file", selectedFile);
      if (jobDescription.trim()) {
        formData.append("job_description", jobDescription.trim());
      }
      const { data } = await api.post("/api/resume/upload", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setAnalysis(data);
      setSelectedFile(null);
      fetchHistory();
    } catch (err) {
      setError(extractErrorMessage(err, "Resume analysis failed."));
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">AI Resume Analysis</h1>
        <p className="mt-1 text-sm text-slate-600">
          Upload your PDF or DOCX resume to extract skills, TF-IDF keywords, readiness score, and tailored interview questions.
        </p>
      </div>

      <ErrorBanner message={error} />

      <form onSubmit={handleUpload} className="card-surface p-6 space-y-4">
        <div className="flex flex-col sm:flex-row items-center justify-between gap-4">
          <label className="flex flex-1 cursor-pointer items-center gap-4 rounded-xl border-2 border-dashed border-slate-300 bg-slate-50 px-5 py-4 hover:border-indigo-400 transition w-full">
            <UploadCloud className="h-8 w-8 text-indigo-600 shrink-0" />
            <div className="min-w-0">
              <p className="text-sm font-semibold text-slate-900 truncate">
                {selectedFile ? selectedFile.name : "Choose a PDF or DOCX resume (max 5 MB)"}
              </p>
              <p className="text-xs text-slate-500">
                Parsed locally with PyPDF2 / python-docx and analyzed using Scikit-learn TF-IDF
              </p>
            </div>
            <input
              type="file"
              accept=".pdf,.docx"
              className="hidden"
              onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
            />
          </label>
          <button
            type="submit"
            disabled={uploading}
            className="w-full sm:w-auto shrink-0 rounded-xl bg-indigo-600 px-6 py-3.5 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60 transition"
          >
            {uploading ? "Analyzing Resume..." : "Analyze Resume"}
          </button>
        </div>

        <div>
          <label className="block text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1.5">
            Target Job Description (Optional — for JD Matching &amp; Skill Gap Analysis)
          </label>
          <textarea
            rows={3}
            value={jobDescription}
            onChange={(e) => setJobDescription(e.target.value)}
            placeholder="Paste a target job description (skills, frameworks, responsibilities) to measure JD match score and missing skills..."
            className="w-full rounded-xl border border-slate-200 p-3 text-xs text-slate-800 focus:border-indigo-500 focus:outline-none"
          />
        </div>
      </form>

      {loadingHistory && !analysis ? (
        <LoadingSpinner label="Loading resume records..." />
      ) : analysis ? (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          <div className="lg:col-span-8 space-y-6">
            {/* Overview Score & Skills */}
            <div className="card-surface p-6 space-y-5">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-2.5">
                  <FileText className="h-5 w-5 text-indigo-600" />
                  <h2 className="text-lg font-bold text-slate-900">{analysis.filename}</h2>
                </div>
                <div className="flex flex-wrap items-center gap-3">
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-semibold text-slate-500">Resume Score:</span>
                    <ScoreBadge score={analysis.resume_score} />
                  </div>
                  {analysis.jd_match_score !== null && analysis.jd_match_score !== undefined && (
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-semibold text-slate-500">JD Match:</span>
                      <ScoreBadge score={analysis.jd_match_score} />
                    </div>
                  )}
                </div>
              </div>

              {analysis.missing_skills?.length > 0 && (
                <div className="rounded-xl border border-rose-200 bg-rose-50/60 p-4">
                  <h3 className="text-xs font-bold uppercase tracking-wider text-rose-800 mb-2">
                    Job Description Skill Gaps
                  </h3>
                  <div className="flex flex-wrap gap-1.5">
                    {analysis.missing_skills.map((skill) => (
                      <span
                        key={skill}
                        className="rounded-md bg-white px-2.5 py-0.5 text-xs font-semibold text-rose-700 border border-rose-200"
                      >
                        Missing: {skill}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              <div>
                <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-3">
                  Detected Skills by Category
                </h3>
                {Object.keys(analysis.detected_skills).length > 0 ? (
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    {Object.entries(analysis.detected_skills).map(([cat, skills]) => (
                      <div key={cat} className="rounded-xl border border-slate-200 bg-slate-50 p-3.5">
                        <p className="text-xs font-bold text-slate-700 mb-2">{cat}</p>
                        <div className="flex flex-wrap gap-1.5">
                          {skills.map((s) => (
                            <span
                              key={s}
                              className="rounded-md bg-white px-2.5 py-0.5 text-xs font-medium text-indigo-700 border border-indigo-200"
                            >
                              {s}
                            </span>
                          ))}
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-sm text-slate-500">No recognized technical skills detected.</p>
                )}
              </div>

              {/* TF-IDF Keywords */}
              <div>
                <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-2.5">
                  Top TF-IDF Extracted Keywords
                </h3>
                <div className="flex flex-wrap gap-2">
                  {analysis.top_keywords.map((kw) => (
                    <span
                      key={kw.keyword}
                      className="rounded-full bg-indigo-50 border border-indigo-200 px-3 py-1 text-xs font-semibold text-indigo-700"
                    >
                      {kw.keyword} ({kw.weight})
                    </span>
                  ))}
                </div>
              </div>
            </div>

            {/* Experience, Projects & Suggestions */}
            <div className="card-surface p-6 space-y-4">
              <h3 className="text-base font-bold text-slate-900">Section Analysis &amp; Suggestions</h3>
              <div className="grid grid-cols-1 gap-3 text-sm">
                <div className="rounded-xl bg-slate-50 p-4 border border-slate-200/70">
                  <p className="text-xs font-bold uppercase text-slate-500 mb-1">Experience Summary</p>
                  <p className="text-slate-700">{analysis.experience_summary}</p>
                </div>
                <div className="rounded-xl bg-slate-50 p-4 border border-slate-200/70">
                  <p className="text-xs font-bold uppercase text-slate-500 mb-1">Projects Summary</p>
                  <p className="text-slate-700">{analysis.projects_summary}</p>
                </div>
              </div>

              <div className="rounded-xl border border-amber-200 bg-amber-50/70 p-4">
                <p className="text-xs font-bold uppercase text-amber-900 mb-2">Improvement Suggestions</p>
                <ul className="space-y-1.5 text-sm text-amber-900">
                  {analysis.suggestions.map((s, idx) => (
                    <li key={idx} className="flex items-start gap-2">
                      <CheckCircle2 className="h-4 w-4 text-amber-600 shrink-0 mt-0.5" />
                      <span>{s}</span>
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          </div>

          {/* Generated Interview Questions & History */}
          <div className="lg:col-span-4 space-y-6">
            <div className="card-surface p-6 space-y-4">
              <div className="flex items-center gap-2">
                <Sparkles className="h-5 w-5 text-indigo-600" />
                <h3 className="text-base font-bold text-slate-900">Tailored Interview Questions</h3>
              </div>
              <div className="space-y-3">
                {analysis.generated_questions.map((q, idx) => (
                  <div key={idx} className="rounded-xl border border-slate-200 p-3.5 space-y-1">
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-[11px] font-bold text-indigo-600">{q.topic}</span>
                      <span className="text-[11px] font-semibold text-emerald-700">
                        {q.relevance_match}% match
                      </span>
                    </div>
                    <p className="text-sm font-semibold text-slate-900">{q.title}</p>
                    <p className="text-xs text-slate-600 leading-relaxed">{q.question_text}</p>
                  </div>
                ))}
              </div>
            </div>

            {history.length > 1 && (
              <div className="card-surface p-5 space-y-3">
                <h3 className="text-sm font-bold text-slate-900">Previous Uploads</h3>
                {history.map((item) => (
                  <button
                    key={item.id}
                    onClick={() => setAnalysis(item)}
                    className={`w-full text-left flex items-center justify-between rounded-xl border px-3 py-2 text-xs transition ${
                      analysis.id === item.id
                        ? "border-indigo-500 bg-indigo-50"
                        : "border-slate-200 hover:bg-slate-50"
                    }`}
                  >
                    <span className="truncate font-medium text-slate-800">{item.filename}</span>
                    <ScoreBadge score={item.resume_score} />
                  </button>
                ))}
              </div>
            )}
          </div>
        </div>
      ) : null}
    </div>
  );
}
