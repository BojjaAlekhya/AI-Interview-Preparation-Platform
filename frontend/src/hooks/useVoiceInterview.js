import { useCallback, useEffect, useRef, useState } from "react";

/**
 * Real-time Voice Interview hook using Web Speech API (STT),
 * Web SpeechSynthesis (TTS), MediaRecorder (replay), and AnalyserNode (mic meter).
 * Falls back cleanly to editable text mode if speech/mic APIs are unavailable or denied.
 */
export function useVoiceInterview() {
  const SpeechRecognitionAPI =
    typeof window !== "undefined"
      ? window.SpeechRecognition || window.webkitSpeechRecognition
      : null;

  const ttsSupported =
    typeof window !== "undefined" && "speechSynthesis" in window;
  const sttSupported = Boolean(SpeechRecognitionAPI);
  const micSupported =
    typeof navigator !== "undefined" &&
    Boolean(navigator.mediaDevices && navigator.mediaDevices.getUserMedia);

  const [voices, setVoices] = useState([]);
  const [selectedVoiceURI, setSelectedVoiceURI] = useState("");
  const [isSpeaking, setIsSpeaking] = useState(false);

  const [recordingState, setRecordingState] = useState("idle"); // idle | recording | paused
  const [micPermissionState, setMicPermissionState] = useState("prompt"); // prompt | granted | denied | unsupported
  const [transcript, setTranscript] = useState("");
  const [interimTranscript, setInterimTranscript] = useState("");
  const [answerSource, setAnswerSource] = useState("text"); // voice | text | edited_voice
  const [micError, setMicError] = useState("");
  const [micLevel, setMicLevel] = useState(0);
  const [audioUrl, setAudioUrl] = useState("");
  const [isReplaying, setIsReplaying] = useState(false);

  const recognitionRef = useRef(null);
  const mediaRecorderRef = useRef(null);
  const mediaStreamRef = useRef(null);
  const audioChunksRef = useRef([]);
  const audioCtxRef = useRef(null);
  const rafRef = useRef(null);
  const replayAudioRef = useRef(null);
  const manualStopRef = useRef(false);
  const recordingStateRef = useRef("idle");
  const finalTranscriptRef = useRef("");
  const voiceUsedRef = useRef(false);

  useEffect(() => {
    recordingStateRef.current = recordingState;
  }, [recordingState]);

  // Query browser microphone permission status where supported
  useEffect(() => {
    if (!micSupported) {
      setMicPermissionState("unsupported");
      return undefined;
    }
    let permObj = null;
    let cancelled = false;
    if (navigator.permissions && navigator.permissions.query) {
      navigator.permissions
        .query({ name: "microphone" })
        .then((status) => {
          if (cancelled) return;
          permObj = status;
          setMicPermissionState(status.state);
          status.onchange = () => setMicPermissionState(status.state);
        })
        .catch(() => {
          // Safari/Firefox may not support querying 'microphone' permission
        });
    }
    return () => {
      cancelled = true;
      if (permObj) permObj.onchange = null;
    };
  }, [micSupported]);

  // Load TTS voices cleanly
  useEffect(() => {
    if (!ttsSupported) return undefined;
    const loadVoices = () => {
      const list = window.speechSynthesis.getVoices() || [];
      setVoices(list);
      if (list.length > 0 && !selectedVoiceURI) {
        const preferred =
          list.find((v) => /en[-_](US|GB|IN)/i.test(v.lang) && /natural|google|aria|guy|samantha/i.test(v.name)) ||
          list.find((v) => v.lang.startsWith("en")) ||
          list[0];
        if (preferred) setSelectedVoiceURI(preferred.voiceURI);
      }
    };
    loadVoices();
    window.speechSynthesis.onvoiceschanged = loadVoices;
    return () => {
      window.speechSynthesis.onvoiceschanged = null;
    };
  }, [ttsSupported, selectedVoiceURI]);

  const stopMeter = useCallback(() => {
    if (rafRef.current) {
      cancelAnimationFrame(rafRef.current);
      rafRef.current = null;
    }
    if (audioCtxRef.current) {
      audioCtxRef.current.close().catch(() => {});
      audioCtxRef.current = null;
    }
    setMicLevel(0);
  }, []);

  const stopMediaStream = useCallback(() => {
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== "inactive") {
      try {
        mediaRecorderRef.current.stop();
      } catch {
        // ignore
      }
    }
    if (mediaStreamRef.current) {
      mediaStreamRef.current.getTracks().forEach((track) => track.stop());
      mediaStreamRef.current = null;
    }
    stopMeter();
  }, [stopMeter]);

  const stopSpeechRecognition = useCallback(() => {
    manualStopRef.current = true;
    if (recognitionRef.current) {
      try {
        recognitionRef.current.onresult = null;
        recognitionRef.current.onerror = null;
        recognitionRef.current.onend = null;
        recognitionRef.current.stop();
      } catch {
        // ignore
      }
      recognitionRef.current = null;
    }
    setInterimTranscript("");
  }, []);

  const stopSpeaking = useCallback(() => {
    if (!ttsSupported) return;
    window.speechSynthesis.cancel();
    setIsSpeaking(false);
  }, [ttsSupported]);

  const speakQuestion = useCallback(
    (text) => {
      if (!ttsSupported || !text) return;
      window.speechSynthesis.cancel();
      const utterance = new SpeechSynthesisUtterance(text);
      const chosen = voices.find((v) => v.voiceURI === selectedVoiceURI);
      if (chosen) utterance.voice = chosen;
      utterance.rate = 0.98;
      utterance.pitch = 1.0;
      utterance.onstart = () => setIsSpeaking(true);
      utterance.onend = () => setIsSpeaking(false);
      utterance.onerror = () => setIsSpeaking(false);
      window.speechSynthesis.speak(utterance);
    },
    [ttsSupported, voices, selectedVoiceURI]
  );

  const createRecognitionInstance = useCallback(() => {
    if (!SpeechRecognitionAPI) return null;
    const recognition = new SpeechRecognitionAPI();
    recognition.continuous = true;
    recognition.interimResults = true;
    recognition.lang = "en-US";

    recognition.onresult = (event) => {
      let interim = "";
      let appended = "";
      for (let i = event.resultIndex; i < event.results.length; i += 1) {
        const chunk = event.results[i][0].transcript;
        if (event.results[i].isFinal) {
          appended += `${chunk} `;
        } else {
          interim += chunk;
        }
      }
      if (appended) {
        const base = finalTranscriptRef.current.trim();
        const combined = base ? `${base} ${appended.trim()}` : appended.trim();
        finalTranscriptRef.current = combined;
        setTranscript(combined);
        voiceUsedRef.current = true;
        setAnswerSource((prev) => (prev === "edited_voice" ? "edited_voice" : "voice"));
      }
      setInterimTranscript(interim.trim());
    };

    recognition.onerror = (event) => {
      if (event.error === "no-speech" || event.error === "aborted") return;
      if (event.error === "not-allowed" || event.error === "service-not-allowed") {
        manualStopRef.current = true;
        stopMediaStream();
        setRecordingState("idle");
        setMicPermissionState("denied");
        setMicError(
          "Microphone access was blocked by the browser. Allow microphone access in site settings or type your answer in the box below."
        );
      } else if (event.error === "audio-capture") {
        manualStopRef.current = true;
        stopMediaStream();
        setRecordingState("idle");
        setMicError(
          "No active microphone input detected. Check your audio device or use the editable text box below."
        );
      } else if (event.error === "network") {
        setMicError(
          "Browser speech-to-text service encountered a network issue. Audio recording remains active; you can also type/edit your answer below."
        );
      } else {
        setMicError(`Speech recognition notice (${event.error}). You can continue typing your answer below.`);
      }
    };

    recognition.onend = () => {
      if (!manualStopRef.current && recordingStateRef.current === "recording") {
        try {
          recognition.start();
        } catch {
          // ignore restart collision
        }
      }
    };

    return recognition;
  }, [SpeechRecognitionAPI, stopMediaStream]);

  const startRecording = useCallback(async () => {
    setMicError("");
    stopSpeaking();

    if (typeof window !== "undefined" && window.isSecureContext === false) {
      setRecordingState("idle");
      setMicError(
        "Microphone capture requires a secure context (HTTPS or localhost). Use the editable text fallback below."
      );
      return;
    }

    if (!micSupported) {
      setRecordingState("idle");
      setMicPermissionState("unsupported");
      setMicError(
        "This browser does not support microphone capture. Type your response directly in the text area below."
      );
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true },
      });
      setMicPermissionState("granted");
      mediaStreamRef.current = stream;

      // Setup live mic meter via Web Audio AnalyserNode
      try {
        const AudioCtx = window.AudioContext || window.webkitAudioContext;
        if (AudioCtx) {
          const ctx = new AudioCtx();
          const src = ctx.createMediaStreamSource(stream);
          const analyser = ctx.createAnalyser();
          analyser.fftSize = 64;
          src.connect(analyser);
          audioCtxRef.current = ctx;
          const dataArr = new Uint8Array(analyser.frequencyBinCount);
          const tick = () => {
            analyser.getByteFrequencyData(dataArr);
            const avg = dataArr.reduce((acc, v) => acc + v, 0) / Math.max(1, dataArr.length);
            setMicLevel(Math.min(100, Math.round((avg / 128) * 100)));
            rafRef.current = requestAnimationFrame(tick);
          };
          rafRef.current = requestAnimationFrame(tick);
        }
      } catch {
        // Analyser optional
      }

      // Setup MediaRecorder for local answer replay
      if (typeof MediaRecorder !== "undefined") {
        audioChunksRef.current = [];
        if (audioUrl) {
          URL.revokeObjectURL(audioUrl);
          setAudioUrl("");
        }
        const recorder = new MediaRecorder(stream);
        recorder.ondataavailable = (ev) => {
          if (ev.data && ev.data.size > 0) audioChunksRef.current.push(ev.data);
        };
        recorder.onstop = () => {
          if (audioChunksRef.current.length > 0) {
            const blob = new Blob(audioChunksRef.current, { type: recorder.mimeType || "audio/webm" });
            setAudioUrl(URL.createObjectURL(blob));
          }
        };
        recorder.start(250);
        mediaRecorderRef.current = recorder;
      }

      // Start Speech-to-Text if supported
      if (sttSupported) {
        manualStopRef.current = false;
        const recognition = createRecognitionInstance();
        recognitionRef.current = recognition;
        try {
          recognition.start();
        } catch (err) {
          stopMediaStream();
          setRecordingState("idle");
          setMicError(
            `Unable to start browser speech recognition (${err?.message || "start failed"}). Please check permissions or type below.`
          );
          return;
        }
      } else {
        setMicError(
          "Audio recording started, but this browser lacks Web Speech API transcription. Speak or type your response in the text box below."
        );
      }

      recordingStateRef.current = "recording";
      setRecordingState("recording");
    } catch (err) {
      stopMediaStream();
      stopSpeechRecognition();
      recordingStateRef.current = "idle";
      setRecordingState("idle");

      const name = err?.name || "";
      if (name === "NotAllowedError" || name === "PermissionDeniedError" || name === "SecurityError") {
        setMicPermissionState("denied");
        setMicError(
          "Microphone permission denied. Click the lock/site-settings icon in your browser address bar, set Microphone to 'Allow', and click Start Recording again—or type your answer below."
        );
      } else if (name === "NotFoundError" || name === "DevicesNotFoundError") {
        setMicError("No microphone device detected. Connect a mic or type your answer in the text area below.");
      } else if (name === "NotReadableError" || name === "TrackStartError") {
        setMicError(
          "Your microphone is busy in another application or tab. Close the other audio stream and retry, or use text input."
        );
      } else {
        setMicError(
          `Could not access microphone (${err?.message || "unknown error"}). Please type your answer in the text fallback below.`
        );
      }
    }
  }, [
    audioUrl,
    createRecognitionInstance,
    micSupported,
    stopMediaStream,
    stopSpeaking,
    stopSpeechRecognition,
    sttSupported,
  ]);

  const stopRecording = useCallback(() => {
    stopSpeechRecognition();
    stopMediaStream();
    recordingStateRef.current = "idle";
    setRecordingState("idle");
  }, [stopSpeechRecognition, stopMediaStream]);

  const pauseRecording = useCallback(() => {
    if (recordingStateRef.current !== "recording") return;
    manualStopRef.current = true;
    if (recognitionRef.current) {
      try {
        recognitionRef.current.stop();
      } catch {
        // ignore
      }
    }
    if (mediaRecorderRef.current && mediaRecorderRef.current.state === "recording") {
      try {
        mediaRecorderRef.current.pause();
      } catch {
        // ignore
      }
    }
    recordingStateRef.current = "paused";
    setRecordingState("paused");
    setInterimTranscript("");
  }, []);

  const resumeRecording = useCallback(() => {
    if (recordingStateRef.current !== "paused") return;
    setMicError("");
    if (mediaRecorderRef.current && mediaRecorderRef.current.state === "paused") {
      try {
        mediaRecorderRef.current.resume();
      } catch {
        // ignore
      }
    }
    if (sttSupported) {
      manualStopRef.current = false;
      if (!recognitionRef.current) {
        recognitionRef.current = createRecognitionInstance();
      }
      try {
        recognitionRef.current.start();
      } catch {
        recognitionRef.current = createRecognitionInstance();
        try {
          recognitionRef.current.start();
        } catch (err) {
          setMicError(`Could not resume speech recognition: ${err?.message || "error"}`);
        }
      }
    }
    recordingStateRef.current = "recording";
    setRecordingState("recording");
  }, [createRecognitionInstance, sttSupported]);

  const replayRecording = useCallback(() => {
    if (!audioUrl) return;
    if (replayAudioRef.current) {
      replayAudioRef.current.pause();
      replayAudioRef.current = null;
      setIsReplaying(false);
      return;
    }
    const audio = new Audio(audioUrl);
    replayAudioRef.current = audio;
    setIsReplaying(true);
    audio.onended = () => {
      setIsReplaying(false);
      replayAudioRef.current = null;
    };
    audio.onerror = () => {
      setIsReplaying(false);
      replayAudioRef.current = null;
    };
    audio.play().catch(() => setIsReplaying(false));
  }, [audioUrl]);

  const updateTranscriptManual = useCallback((nextText) => {
    finalTranscriptRef.current = nextText;
    setTranscript(nextText);
    setAnswerSource(voiceUsedRef.current ? "edited_voice" : "text");
  }, []);

  const resetTranscript = useCallback(() => {
    stopRecording();
    if (replayAudioRef.current) {
      replayAudioRef.current.pause();
      replayAudioRef.current = null;
    }
    if (audioUrl) {
      URL.revokeObjectURL(audioUrl);
    }
    finalTranscriptRef.current = "";
    voiceUsedRef.current = false;
    setTranscript("");
    setInterimTranscript("");
    setAudioUrl("");
    setMicError("");
    setIsReplaying(false);
    setAnswerSource("text");
  }, [audioUrl, stopRecording]);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      stopSpeaking();
      stopSpeechRecognition();
      stopMediaStream();
      if (replayAudioRef.current) replayAudioRef.current.pause();
    };
  }, [stopMediaStream, stopSpeaking, stopSpeechRecognition]);

  return {
    ttsSupported,
    sttSupported,
    micSupported,
    voices,
    selectedVoiceURI,
    setSelectedVoiceURI,
    isSpeaking,
    recordingState,
    micPermissionState,
    transcript,
    interimTranscript,
    answerSource,
    micError,
    micLevel,
    audioUrl,
    isReplaying,
    speak: speakQuestion,
    speakQuestion,
    stopSpeaking,
    startRecording,
    stopRecording,
    pauseRecording,
    resumeRecording,
    replayRecording,
    updateTranscriptManual,
    resetTranscript,
  };
}
