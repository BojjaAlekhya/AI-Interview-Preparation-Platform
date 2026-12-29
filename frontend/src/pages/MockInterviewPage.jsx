import React, { useEffect, useRef, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import {
  Bot,
  Clock,
  History,
  Mic,
  MicOff,
  Pause,
  PhoneOff,
  Play,
  RotateCcw,
  Send,
  Sparkles,
  Square,
  Volume2,
  VolumeX,
} from "lucide-react";
import api, { extractErrorMessage } from "../api/client";
import MockInterviewReport from "../components/MockInterviewReport";
import { ErrorBanner, LoadingSpinner, ScoreBadge } from "../components/UIStates";
import { useVoiceInterview } from "../hooks/useVoiceInterview";

const JOB_ROLES = [
  "Python Developer",
  "Data Analyst",
  "Data Scientist",
  "Full Stack Developer",
  "Software Engineer",
];

const EXPERIENCE_LEVELS = ["Fresher", "Intermediate", "Experienced"];

const DURATIONS = [10, 15, 30, 45];

const SUGGESTED_SKILLS = [
  "Python",
  "SQL",
  "OOP",
  "Data Structures",
  "Algorithms",
  "C++",
  "Java",
  "React",
  "Machine Learning",
  "FastAPI",
];

export default function MockInterviewPage() {
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const [config, setConfig] = useState({
    session_type: "mixed",
    experience_level: "Fresher",
    job_role: "Python Developer",
    topic: "Mixed",
    technical_skills_input: "Python, SQL, OOP",
    use_ai_generation: true,
    difficulty: "medium",
    num_questions: 5,
    duration_minutes: 15,
  });

  const [session, setSession] = useState(null);
  const [currentTurn, setCurrentTurn] = useState(null);
  const [completedTurns, setCompletedTurns] = useState([]);
  const [remainingSeconds, setRemainingSeconds] = useState(0);
  const [lastFeedback, setLastFeedback] = useState(null);
  const [aiNotice, setAiNotice] = useState("");
  const [report, setReport] = useState(null);
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [autoSpeak, setAutoSpeak] = useState(true);
  const turnStartRef = useRef(Date.now());

  const voice = useVoiceInterview();

  const fetchHistory = async () => {
    try {
      const { data } = await api.get("/api/mock-interviews/history");
      setHistory(data);
    } catch {
      // non-blocking
    }
  };

  useEffect(() => {
    fetchHistory();
  }, []);

  // Reopen a completed session report if ?session=ID is in URL
  useEffect(() => {
    const sid = searchParams.get("session");
    if (!sid) return;
    const loadSavedReport = async () => {
      setLoading(true);
      setError("");
      try {
        const { data } = await api.get(`/api/mock-interviews/${sid}/result`);
        setReport(data);
      } catch (err) {
        setError(extractErrorMessage(err, "Unable to load that interview report."));
      } finally {
        setLoading(false);
      }
    };
    loadSavedReport();
  }, [searchParams]);

  // Countdown timer
  useEffect(() => {
    if (!session || report || remainingSeconds <= 0) return undefined;
    const timer = setInterval(() => {
      setRemainingSeconds((prev) => {
        if (prev <= 1) {
          clearInterval(timer);
          return 0;
        }
        return prev - 1;
      });
    }, 1000);
    return () => clearInterval(timer);
  }, [session, report, remainingSeconds]);

  // Auto-speak active question when it changes
  useEffect(() => {
    if (currentTurn?.question_text && autoSpeak && !report) {
      voice.speak(currentTurn.question_text, voice.selectedVoiceURI);
      turnStartRef.current = Date.now();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [currentTurn?.id]);

  const formatTimer = (sec) => {
    const m = Math.floor(sec / 60);
    const s = sec % 60;
    return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
  };

  const handleStartInterview = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    setAiNotice("");
    setReport(null);
    setLastFeedback(null);
    setCompletedTurns([]);
    voice.resetTranscript();
    setSearchParams({});

    try {
      const selectedVoiceObj = voice.voices.find((v) => v.voiceURI === voice.selectedVoiceURI);
      const parsedSkills = (config.technical_skills_input || "")
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean);
      const { data } = await api.post("/api/mock-interviews/start", {
        session_type: config.session_type,
        experience_level: config.experience_level,
        job_role: config.job_role,
        topic: config.topic,
        technical_skills: parsedSkills,
        use_ai_generation: config.use_ai_generation,
        difficulty: config.difficulty,
        num_questions: config.num_questions,
        duration_minutes: config.duration_minutes,
        voice_preference: selectedVoiceObj ? selectedVoiceObj.name : "Default Browser Voice",
      });
      setSession(data);
      if (data.ai_notice) setAiNotice(data.ai_notice);
      const firstTurn = data.turns?.[0] || null;
      setCurrentTurn(firstTurn);
      setRemainingSeconds(data.duration_seconds);
      turnStartRef.current = Date.now();
    } catch (err) {
      setError(extractErrorMessage(err, "Could not start AI mock interview."));
    } finally {
      setLoading(false);
    }
  };

  const handleSubmitTurn = async () => {
    if (!session || !currentTurn) return;
    const text = (voice.transcript || "").trim();
    if (text.length < 2) {
      setError("Please record your voice answer or type a response before submitting.");
      return;
    }

    voice.stopRecording();
    voice.stopSpeaking();
    setSubmitting(true);
    setError("");

    try {
      const elapsed = Math.max(1, Math.round((Date.now() - turnStartRef.current) / 1000));
      const { data } = await api.post(`/api/mock-interviews/${session.id}/turn`, {
        turn_id: currentTurn.id,
        transcript: text,
        answer_source: voice.answerSource,
        time_spent_seconds: elapsed,
      });

      setCompletedTurns((prev) => [...prev, data.evaluated_turn]);
      setLastFeedback(data.evaluated_turn);
      if (data.ai_notice) setAiNotice(data.ai_notice);
      setSession((prev) =>
        prev ? { ...prev, current_difficulty: data.current_difficulty } : prev
      );
      voice.resetTranscript();

      if (data.interview_completed || !data.next_turn) {
        await finalizeInterview(session.id);
      } else {
        setCurrentTurn(data.next_turn);
      }
    } catch (err) {
      setError(extractErrorMessage(err, "Failed to evaluate your answer."));
    } finally {
      setSubmitting(false);
    }
  };

  const finalizeInterview = async (targetSessionId = session?.id) => {
    if (!targetSessionId) return;
    voice.stopRecording();
    voice.stopSpeaking();
    setLoading(true);
    setError("");
    try {
      const timeTaken = Math.max(1, (session?.duration_seconds || 900) - remainingSeconds);
      const { data } = await api.post(`/api/mock-interviews/${targetSessionId}/complete`, {
        time_taken_seconds: timeTaken,
      });
      setReport(data);
      setCurrentTurn(null);
      fetchHistory();
    } catch (err) {
      setError(extractErrorMessage(err, "Failed to generate interview report."));
    } finally {
      setLoading(false);
    }
  };

  const resetToSetup = () => {
    voice.resetTranscript();
    voice.stopSpeaking();
    setSession(null);
    setCurrentTurn(null);
    setCompletedTurns([]);
    setLastFeedback(null);
    setReport(null);
    setSearchParams({});
  };

  if (loading && !session && !report) {
    return <LoadingSpinner label="Preparing AI Voice Interview Room..." />;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">AI Voice Mock Interview</h1>
          <p className="mt-1 text-sm text-slate-600">
            Realistic voice-based interview room with adaptive follow-up questions and NLP evaluation.
          </p>
        </div>
        <Link
          to="/history"
          className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 transition"
        >
          <History className="h-4 w-4 text-indigo-600" />
          Interview History
        </Link>
      </div>

      <ErrorBanner message={error} />

      {/* 1. FINAL PERFORMANCE REPORT */}
      {report ? (
        <MockInterviewReport
          report={report}
          onNewInterview={resetToSetup}
          onBackToHistory={() => navigate("/history")}
        />
      ) : session && currentTurn ? (
        /* 2. REAL-TIME AI INTERVIEW ROOM */
        <div className="rounded-3xl border border-indigo-500/30 bg-gradient-to-br from-slate-950 via-[#0f172a] to-[#1e1b4b] p-5 sm:p-8 text-slate-100 shadow-2xl space-y-6">
          {/* Top Room Bar */}
          <div className="flex flex-wrap items-center justify-between gap-4 border-b border-white/10 pb-4">
            <div className="flex flex-wrap items-center gap-2.5">
              <span className="rounded-full bg-indigo-500/20 border border-indigo-400/30 px-3 py-1 text-xs font-semibold text-indigo-200">
                PrepPulse AI Interviewer
              </span>
              <span className="rounded-full bg-white/10 px-3 py-1 text-xs font-medium text-slate-200">
                {session.job_role} • {session.experience_level}
              </span>
              <span className="rounded-full bg-purple-500/20 border border-purple-400/30 px-3 py-1 text-xs font-semibold capitalize text-purple-200">
                Adaptive Level: {session.current_difficulty}
              </span>
            </div>

            <div className="flex items-center gap-3">
              <div
                className={`inline-flex items-center gap-2 rounded-xl px-3.5 py-2 text-sm font-mono font-bold ${
                  remainingSeconds < 90
                    ? "bg-rose-500/20 text-rose-200 border border-rose-400/40"
                    : "bg-white/10 text-white border border-white/15"
                }`}
              >
                <Clock className="h-4 w-4" />
                {formatTimer(remainingSeconds)}
              </div>
              <button
                type="button"
                onClick={() => finalizeInterview(session.id)}
                disabled={loading || submitting}
                className="inline-flex items-center gap-1.5 rounded-xl bg-rose-600 px-4 py-2 text-xs font-semibold text-white hover:bg-rose-500 transition"
              >
                <PhoneOff className="h-4 w-4" />
                End Interview
              </button>
            </div>
          </div>

          {/* Progress Bar */}
          <div className="space-y-1.5">
            <div className="flex items-center justify-between text-xs text-slate-300">
              <span>
                Question {currentTurn.turn_number} of {session.total_questions}
                {currentTurn.is_follow_up ? " (Contextual Follow-Up)" : ""}
              </span>
              <span>
                {Math.round(((currentTurn.turn_number - 1) / Math.max(1, session.total_questions)) * 100)}% completed
              </span>
            </div>
            <div className="h-2 w-full rounded-full bg-white/10 overflow-hidden">
              <div
                className="h-full rounded-full bg-gradient-to-r from-indigo-500 via-purple-500 to-blue-400 transition-all duration-500"
                style={{
                  width: `${Math.min(100, (currentTurn.turn_number / Math.max(1, session.total_questions)) * 100)}%`,
                }}
              />
            </div>
          </div>

          {/* Main Split: AI Interviewer Avatar + Live Question | Mic & Live Transcript */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            {/* Left: AI Interviewer Avatar & Question Card */}
            <div className="lg:col-span-5 rounded-2xl border border-white/15 bg-white/5 backdrop-blur-md p-6 flex flex-col justify-between space-y-6">
              <div className="flex flex-col items-center text-center space-y-4">
                {/* Animated Avatar */}
                <div className="relative flex items-center justify-center">
                  <div
                    className={`absolute h-28 w-28 rounded-full bg-gradient-to-r from-indigo-500/40 to-purple-500/40 blur-md transition-transform duration-300 ${
                      voice.isSpeaking ? "scale-110 animate-pulse" : "scale-95 opacity-50"
                    }`}
                  />
                  <div
                    className={`relative flex h-24 w-24 items-center justify-center rounded-full border-2 bg-gradient-to-br from-indigo-600 to-purple-700 shadow-lg ${
                      voice.isSpeaking ? "border-blue-300" : "border-indigo-400/50"
                    }`}
                  >
                    <Bot className="h-11 w-11 text-white" />
                  </div>
                </div>

                {/* Speaking Sound Waves */}
                <div className="flex flex-col items-center gap-2">
                  <div className="flex items-end gap-1 h-6">
                    {[14, 24, 18, 26, 16, 22, 12].map((h, i) => (
                      <span
                        key={i}
                        className={`w-1.5 rounded-full bg-gradient-to-t from-indigo-400 to-blue-300 transition-all ${
                          voice.isSpeaking ? "animate-bounce" : "opacity-35"
                        }`}
                        style={{
                          height: voice.isSpeaking ? `${h}px` : "6px",
                          animationDelay: `${i * 90}ms`,
                        }}
                      />
                    ))}
                  </div>
                  <span className="text-xs font-semibold text-indigo-200">
                    {voice.isSpeaking ? "AI Interviewer is speaking..." : "Listening for your response"}
                  </span>
                </div>

                <div className="flex flex-wrap items-center justify-center gap-2">
                  <button
                    type="button"
                    onClick={() =>
                      voice.isSpeaking
                        ? voice.stopSpeaking()
                        : voice.speak(currentTurn.question_text, voice.selectedVoiceURI)
                    }
                    className="inline-flex items-center gap-1.5 rounded-xl border border-white/15 bg-white/10 px-3 py-1.5 text-xs font-semibold text-white hover:bg-white/20 transition"
                  >
                    {voice.isSpeaking ? <VolumeX className="h-3.5 w-3.5" /> : <Volume2 className="h-3.5 w-3.5" />}
                    {voice.isSpeaking ? "Mute Voice" : "Speak Question"}
                  </button>
                  <button
                    type="button"
                    onClick={() => setAutoSpeak((v) => !v)}
                    className={`rounded-xl px-3 py-1.5 text-xs font-medium border transition ${
                      autoSpeak
                        ? "border-indigo-400/40 bg-indigo-500/20 text-indigo-200"
                        : "border-white/10 bg-white/5 text-slate-400"
                    }`}
                  >
                    Auto-Voice: {autoSpeak ? "ON" : "OFF"}
                  </button>
                </div>
              </div>

              {/* Last Turn Quick Evaluation */}
              {lastFeedback && (
                <div className="rounded-xl border border-indigo-400/25 bg-indigo-950/60 p-4 space-y-2 text-xs">
                  <div className="flex items-center justify-between">
                    <span className="font-bold text-indigo-200">Previous Answer Evaluation</span>
                    <ScoreBadge score={lastFeedback.overall_score || 0} />
                  </div>
                  <p className="text-slate-300 leading-relaxed">{lastFeedback.feedback}</p>
                </div>
              )}
            </div>

            {/* Right: Live Question + Voice Controls + Editable Transcript */}
            <div className="lg:col-span-7 rounded-2xl border border-white/15 bg-white/5 backdrop-blur-md p-6 space-y-5">
              <div>
                <div className="flex flex-wrap items-center gap-2 mb-2">
                  <span className="rounded-lg bg-indigo-500/25 px-2.5 py-1 text-xs font-semibold text-indigo-200">
                    {currentTurn.topic}
                  </span>
                  <span className="rounded-lg bg-white/10 px-2.5 py-1 text-xs font-medium capitalize text-slate-200">
                    {currentTurn.category} • {currentTurn.difficulty}
                  </span>
                  {currentTurn.is_follow_up && (
                    <span className="inline-flex items-center gap-1 rounded-lg bg-purple-500/25 px-2.5 py-1 text-xs font-semibold text-purple-200">
                      <Sparkles className="h-3 w-3" /> Follow-Up
                    </span>
                  )}
                </div>
                <h2 className="text-lg sm:text-xl font-bold text-white leading-snug">
                  {currentTurn.question_text}
                </h2>
              </div>

              {/* Microphone Controls & Visualizer */}
              <div className="rounded-2xl border border-white/10 bg-slate-950/60 p-4 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div className="flex items-center gap-2.5">
                    <div
                      className={`flex h-10 w-10 items-center justify-center rounded-full transition ${
                        voice.recordingState === "recording"
                          ? "bg-rose-600 text-white animate-pulse"
                          : voice.recordingState === "paused"
                          ? "bg-amber-500 text-white"
                          : "bg-white/10 text-slate-300"
                      }`}
                    >
                      {voice.recordingState === "recording" ? (
                        <Mic className="h-5 w-5" />
                      ) : (
                        <MicOff className="h-5 w-5" />
                      )}
                    </div>
                    <div>
                      <p className="text-xs font-bold text-white">
                        {voice.recordingState === "recording"
                          ? "Recording Live Audio & Transcript..."
                          : voice.recordingState === "paused"
                          ? "Recording Paused"
                          : voice.micPermissionState === "denied"
                          ? "Microphone Permission Denied"
                          : "Microphone Ready"}
                      </p>
                      <p className="text-[11px] text-slate-400">
                        {voice.micPermissionState === "denied"
                          ? "Allow mic permission in browser settings, or type your answer in the text fallback below"
                          : voice.sttSupported
                          ? "Web Speech API active — speak clearly into your mic"
                          : "Browser STT unsupported — record audio or type your answer below"}
                      </p>
                    </div>
                  </div>

                  {/* Real Mic Level Bars */}
                  <div className="flex items-end gap-1 h-7 px-2" aria-label="Microphone audio meter">
                    {[0.25, 0.45, 0.7, 0.9, 0.6, 0.4].map((factor, idx) => {
                      const barHeight =
                        voice.recordingState === "recording"
                          ? Math.max(6, Math.round((voice.micLevel / 100) * 26 * factor + 4))
                          : 5;
                      return (
                        <span
                          key={idx}
                          className="w-1.5 rounded-full bg-gradient-to-t from-purple-500 to-blue-400 transition-all duration-75"
                          style={{ height: `${barHeight}px` }}
                        />
                      );
                    })}
                  </div>
                </div>

                {/* Action Buttons: Start / Stop / Pause / Resume / Replay */}
                <div className="flex flex-wrap gap-2">
                  {voice.recordingState === "idle" ? (
                    <button
                      type="button"
                      onClick={voice.startRecording}
                      className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-indigo-500 transition"
                    >
                      <Mic className="h-3.5 w-3.5" /> Start Recording
                    </button>
                  ) : (
                    <>
                      <button
                        type="button"
                        onClick={voice.stopRecording}
                        className="inline-flex items-center gap-1.5 rounded-xl bg-rose-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-rose-500 transition"
                      >
                        <Square className="h-3.5 w-3.5" /> Stop Recording
                      </button>

                      {voice.recordingState === "recording" ? (
                        <button
                          type="button"
                          onClick={voice.pauseRecording}
                          className="inline-flex items-center gap-1.5 rounded-xl border border-white/15 bg-white/10 px-3.5 py-2 text-xs font-semibold text-white hover:bg-white/20 transition"
                        >
                          <Pause className="h-3.5 w-3.5" /> Pause
                        </button>
                      ) : (
                        <button
                          type="button"
                          onClick={voice.resumeRecording}
                          className="inline-flex items-center gap-1.5 rounded-xl bg-amber-500 px-3.5 py-2 text-xs font-semibold text-slate-950 hover:bg-amber-400 transition"
                        >
                          <Play className="h-3.5 w-3.5" /> Resume
                        </button>
                      )}
                    </>
                  )}

                  {voice.audioUrl && (
                    <button
                      type="button"
                      onClick={voice.replayRecording}
                      className="inline-flex items-center gap-1.5 rounded-xl border border-white/15 bg-white/10 px-3.5 py-2 text-xs font-semibold text-white hover:bg-white/20 transition"
                    >
                      <RotateCcw className="h-3.5 w-3.5" />
                      {voice.isReplaying ? "Stop Replay" : "Replay Recording"}
                    </button>
                  )}
                </div>

                {voice.micError && (
                  <p className="rounded-xl border border-amber-400/30 bg-amber-500/10 px-3 py-2 text-xs text-amber-200">
                    {voice.micError}
                  </p>
                )}
                {aiNotice && (
                  <p className="rounded-xl border border-indigo-400/30 bg-indigo-500/10 px-3 py-2 text-xs text-indigo-200">
                    {aiNotice}
                  </p>
                )}
              </div>

              {/* Live Editable Transcript Panel */}
              <div className="space-y-2">
                <div className="flex items-center justify-between text-xs">
                  <label className="font-semibold uppercase tracking-wider text-indigo-200">
                    Live Transcription &amp; Text Fallback (Editable)
                  </label>
                  <span className="text-slate-400">
                    Mode: <strong className="text-slate-200">{voice.answerSource}</strong>
                  </span>
                </div>
                <textarea
                  rows={5}
                  value={voice.transcript}
                  onChange={(e) => voice.updateTranscriptManual(e.target.value)}
                  placeholder="Speak into your microphone to transcribe automatically, or type/edit your answer here..."
                  className="w-full rounded-2xl border border-white/15 bg-slate-950/75 p-4 text-sm text-white placeholder-slate-400 focus:border-indigo-400 focus:outline-none"
                />
                {voice.interimTranscript && (
                  <p className="text-xs italic text-indigo-300">
                    Listening: {voice.interimTranscript}
                  </p>
                )}
              </div>

              <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
                <span className="text-xs text-slate-400">
                  {completedTurns.length} answered so far •{" "}
                  {session.generation_mode === "openai_adaptive"
                    ? "OpenAI + Local NLP Engine"
                    : "Local Adaptive NLP Engine"}
                </span>
                <button
                  type="button"
                  onClick={handleSubmitTurn}
                  disabled={submitting}
                  className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-indigo-500 to-purple-600 px-6 py-3 text-sm font-semibold text-white shadow-lg shadow-indigo-600/25 hover:from-indigo-400 hover:to-purple-500 disabled:opacity-60 transition"
                >
                  <Send className="h-4 w-4" />
                  {submitting ? "Evaluating & Adapting..." : "Submit Answer"}
                </button>
              </div>
            </div>
          </div>
        </div>
      ) : (
        /* 3. INTERVIEW SETUP LOBBY */
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          <form
            onSubmit={handleStartInterview}
            className="lg:col-span-7 rounded-3xl border border-indigo-500/25 bg-gradient-to-br from-slate-950 via-slate-900 to-[#1e1b4b] p-6 sm:p-8 text-white shadow-xl space-y-6"
          >
            <div className="flex items-center gap-3">
              <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-indigo-600/30 border border-indigo-400/40 text-indigo-300">
                <Bot className="h-6 w-6" />
              </div>
              <div>
                <h2 className="text-lg font-bold">Configure Your AI Mock Interview</h2>
                <p className="text-xs text-slate-300">
                  Voice-enabled interviewer with real-time speech recognition and adaptive follow-ups
                </p>
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-indigo-200 mb-1.5">
                  Interview Type
                </label>
                <select
                  value={config.session_type}
                  onChange={(e) => setConfig({ ...config, session_type: e.target.value })}
                  className="w-full rounded-xl border border-white/15 bg-slate-900/90 px-3.5 py-2.5 text-sm text-white focus:border-indigo-400 focus:outline-none"
                >
                  <option value="mixed">Mixed (Technical + HR)</option>
                  <option value="technical">Technical Only</option>
                  <option value="hr">HR / Behavioral Only</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-indigo-200 mb-1.5">
                  Experience Level
                </label>
                <select
                  value={config.experience_level}
                  onChange={(e) => setConfig({ ...config, experience_level: e.target.value })}
                  className="w-full rounded-xl border border-white/15 bg-slate-900/90 px-3.5 py-2.5 text-sm text-white focus:border-indigo-400 focus:outline-none"
                >
                  {EXPERIENCE_LEVELS.map((lvl) => (
                    <option key={lvl} value={lvl}>
                      {lvl}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-indigo-200 mb-1.5">
                  Target Job Role
                </label>
                <select
                  value={config.job_role}
                  onChange={(e) => setConfig({ ...config, job_role: e.target.value })}
                  className="w-full rounded-xl border border-white/15 bg-slate-900/90 px-3.5 py-2.5 text-sm text-white focus:border-indigo-400 focus:outline-none"
                >
                  {JOB_ROLES.map((role) => (
                    <option key={role} value={role}>
                      {role}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-indigo-200 mb-1.5">
                  Interview Duration
                </label>
                <select
                  value={config.duration_minutes}
                  onChange={(e) =>
                    setConfig({ ...config, duration_minutes: Number(e.target.value) })
                  }
                  className="w-full rounded-xl border border-white/15 bg-slate-900/90 px-3.5 py-2.5 text-sm text-white focus:border-indigo-400 focus:outline-none"
                >
                  {DURATIONS.map((mins) => (
                    <option key={mins} value={mins}>
                      {mins} minutes
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-indigo-200 mb-1.5">
                  Difficulty
                </label>
                <select
                  value={config.difficulty}
                  onChange={(e) => setConfig({ ...config, difficulty: e.target.value })}
                  className="w-full rounded-xl border border-white/15 bg-slate-900/90 px-3.5 py-2.5 text-sm text-white focus:border-indigo-400 focus:outline-none"
                >
                  <option value="easy">Easy</option>
                  <option value="medium">Medium</option>
                  <option value="hard">Hard</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-indigo-200 mb-1.5">
                  Number of Questions
                </label>
                <select
                  value={config.num_questions}
                  onChange={(e) => setConfig({ ...config, num_questions: Number(e.target.value) })}
                  className="w-full rounded-xl border border-white/15 bg-slate-900/90 px-3.5 py-2.5 text-sm text-white focus:border-indigo-400 focus:outline-none"
                >
                  <option value={3}>3 Questions</option>
                  <option value={5}>5 Questions</option>
                  <option value={7}>7 Questions</option>
                  <option value={10}>10 Questions</option>
                </select>
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-indigo-200 mb-1.5">
                Technical Skills (comma-separated)
              </label>
              <input
                type="text"
                value={config.technical_skills_input}
                onChange={(e) => setConfig({ ...config, technical_skills_input: e.target.value })}
                placeholder="e.g., Python, SQL, OOP, Data Structures, React"
                className="w-full rounded-xl border border-white/15 bg-slate-900/90 px-3.5 py-2.5 text-sm text-white placeholder-slate-400 focus:border-indigo-400 focus:outline-none"
              />
              <div className="mt-2 flex flex-wrap gap-1.5">
                {SUGGESTED_SKILLS.map((skill) => {
                  const active = config.technical_skills_input
                    .toLowerCase()
                    .split(",")
                    .map((s) => s.trim())
                    .includes(skill.toLowerCase());
                  return (
                    <button
                      key={skill}
                      type="button"
                      onClick={() => {
                        const list = config.technical_skills_input
                          .split(",")
                          .map((s) => s.trim())
                          .filter(Boolean);
                        const next = active
                          ? list.filter((s) => s.toLowerCase() !== skill.toLowerCase())
                          : [...list, skill];
                        setConfig({ ...config, technical_skills_input: next.join(", ") });
                      }}
                      className={`rounded-lg px-2.5 py-1 text-[11px] font-medium border transition ${
                        active
                          ? "border-purple-400/60 bg-purple-500/25 text-purple-100"
                          : "border-white/10 bg-white/5 text-slate-300 hover:bg-white/10"
                      }`}
                    >
                      {active ? "✓ " : "+ "}
                      {skill}
                    </button>
                  );
                })}
              </div>
            </div>

            <div className="flex items-center justify-between rounded-2xl border border-white/10 bg-white/5 px-4 py-3">
              <div>
                <p className="text-xs font-semibold text-white">AI-Powered Dynamic Question Generation</p>
                <p className="text-[11px] text-slate-400">
                  Adapts fresh questions to your role, skills &amp; answers (uses backend AI if configured, else skill-matched bank)
                </p>
              </div>
              <input
                type="checkbox"
                checked={config.use_ai_generation}
                onChange={(e) => setConfig({ ...config, use_ai_generation: e.target.checked })}
                className="h-4 w-4 accent-purple-500 cursor-pointer"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-indigo-200 mb-1.5">
                Preferred Interviewer Voice {voice.ttsSupported ? "" : "(TTS Unsupported in Browser)"}
              </label>
              <select
                value={voice.selectedVoiceURI}
                onChange={(e) => voice.setSelectedVoiceURI(e.target.value)}
                disabled={!voice.ttsSupported || voice.voices.length === 0}
                className="w-full rounded-xl border border-white/15 bg-slate-900/90 px-3.5 py-2.5 text-sm text-white focus:border-indigo-400 focus:outline-none disabled:opacity-60"
              >
                {voice.voices.length > 0 ? (
                  voice.voices.map((v) => (
                    <option key={v.voiceURI} value={v.voiceURI}>
                      {v.name} ({v.lang})
                    </option>
                  ))
                ) : (
                  <option value="">Default System Voice</option>
                )}
              </select>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="inline-flex w-full items-center justify-center gap-2 rounded-2xl bg-gradient-to-r from-indigo-500 via-purple-600 to-blue-600 py-3.5 text-sm font-bold text-white shadow-lg shadow-indigo-600/25 hover:from-indigo-400 hover:to-blue-500 transition"
            >
              <Play className="h-4 w-4" />
              {loading ? "Launching Interview Room..." : "Start Interview"}
            </button>
          </form>

          {/* Recent Sessions Quick Panel */}
          <div className="lg:col-span-5 card-surface p-6 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-bold text-slate-900">Recent AI Interviews</h2>
              <Link to="/history" className="text-xs font-semibold text-indigo-600 hover:underline">
                View All
              </Link>
            </div>
            {history.length > 0 ? (
              <div className="space-y-3">
                {history.slice(0, 6).map((item) => (
                  <div
                    key={item.id}
                    className="flex items-center justify-between gap-3 rounded-xl border border-slate-200 p-3.5 hover:border-indigo-300 transition"
                  >
                    <div className="min-w-0">
                      <p className="truncate text-sm font-semibold text-slate-900">
                        {item.job_role || "Software Engineer"} • {item.session_type?.toUpperCase()}
                      </p>
                      <p className="text-xs text-slate-500">
                        {item.experience_level} • {item.answered_questions ?? item.total_questions}/{item.total_questions} Qs •{" "}
                        {item.performance_tier}
                      </p>
                    </div>
                    <div className="flex items-center gap-2 shrink-0">
                      <ScoreBadge score={item.overall_score} />
                      {item.status === "completed" && (
                        <button
                          type="button"
                          onClick={() => setSearchParams({ session: String(item.id) })}
                          className="rounded-lg bg-indigo-50 px-2.5 py-1 text-xs font-semibold text-indigo-700 hover:bg-indigo-100"
                        >
                          Report
                        </button>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-sm text-slate-500">
                No mock interviews yet. Configure your role and click Start Interview!
              </p>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
