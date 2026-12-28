import { useCallback, useEffect, useRef, useState } from "react";

export function useVoiceInterview() {
  const SpeechRecognitionAPI =
    typeof window !== "undefined"
      ? window.SpeechRecognition || window.webkitSpeechRecognition
      : null;

  const ttsSupported = typeof window !== "undefined" && "speechSynthesis" in window;
  const sttSupported = Boolean(SpeechRecognitionAPI);

  const [voices, setVoices] = useState([]);
  const [selectedVoiceURI, setSelectedVoiceURI] = useState("");
  const [isSpeaking, setIsSpeaking] = useState(false);

  const [recordingState, setRecordingState] = useState("idle"); // idle | recording | paused
  const [transcript, setTranscript] = useState("");
  const [interimTranscript, setInterimTranscript] = useState("");
  const [answerSource, setAnswerSource] = useState("text"); // voice | edited_voice | text
  const [micLevel, setMicLevel] = useState(0);
  const [micError, setMicError] = useState("");
  const [audioUrl, setAudioUrl] = useState(null);
  const [isReplaying, setIsReplaying] = useState(false);

  const recognitionRef = useRef(null);
  const mediaStreamRef = useRef(null);
  const mediaRecorderRef = useRef(null);
  const audioChunksRef = useRef([]);
  const audioCtxRef = useRef(null);
  const rafRef = useRef(null);
  const replayAudioRef = useRef(null);
  const manualStopRef = useRef(false);
  const recordingStateRef = useRef("idle");

  useEffect(() => {
    recordingStateRef.current = recordingState;
  }, [recordingState]);

  // Load TTS voices
  useEffect(() => {
    if (!ttsSupported) return undefined;
    const loadVoices = () => {
      const all = window.speechSynthesis.getVoices() || [];
      const english = all.filter((v) => v.lang && v.lang.toLowerCase().startsWith("en"));
      const list = english.length > 0 ? english : all;
      setVoices(list);
      if (list.length > 0 && !selectedVoiceURI) {
        const preferred =
          list.find((v) => /natural|google|aria|samantha|daniel/i.test(v.name)) || list[0];
        setSelectedVoiceURI(preferred.voiceURI);
      }
    };
    loadVoices();
    window.speechSynthesis.addEventListener?.("voiceschanged", loadVoices);
    return () => {
      window.speechSynthesis.removeEventListener?.("voiceschanged", loadVoices);
      window.speechSynthesis.cancel();
    };
  }, [ttsSupported, selectedVoiceURI]);

  const stopAudioMeter = useCallback(() => {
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
    stopAudioMeter();
    if (mediaStreamRef.current) {
      mediaStreamRef.current.getTracks().forEach((t) => t.stop());
      mediaStreamRef.current = null;
    }
  }, [stopAudioMeter]);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      manualStopRef.current = true;
      try {
        recognitionRef.current?.stop();
      } catch {
        // ignore
      }
      stopMediaStream();
      if (ttsSupported) window.speechSynthesis.cancel();
    };
  }, [stopMediaStream, ttsSupported]);

  const stopSpeaking = useCallback(() => {
    if (!ttsSupported) return;
    window.speechSynthesis.cancel();
    setIsSpeaking(false);
  }, [ttsSupported]);

  const speak = useCallback(
    (text, voiceOverrideURI) => {
      if (!ttsSupported || !text) return;
      window.speechSynthesis.cancel();
      const utterance = new SpeechSynthesisUtterance(text);
      const targetURI = voiceOverrideURI || selectedVoiceURI;
      const matchedVoice = voices.find((v) => v.voiceURI === targetURI);
      if (matchedVoice) utterance.voice = matchedVoice;
      utterance.rate = 0.98;
      utterance.pitch = 1.0;
      utterance.onstart = () => setIsSpeaking(true);
      utterance.onend = () => setIsSpeaking(false);
      utterance.onerror = () => setIsSpeaking(false);
      setIsSpeaking(true);
      window.speechSynthesis.speak(utterance);
    },
    [ttsSupported, selectedVoiceURI, voices]
  );

  const startAudioMeter = (stream) => {
    try {
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      if (!AudioCtx) return;
      const ctx = new AudioCtx();
      const analyser = ctx.createAnalyser();
      analyser.fftSize = 256;
      const source = ctx.createMediaStreamSource(stream);
      source.connect(analyser);
      audioCtxRef.current = ctx;
      const dataArray = new Uint8Array(analyser.frequencyBinCount);

      const tick = () => {
        if (recordingStateRef.current === "idle") return;
        analyser.getByteFrequencyData(dataArray);
        let sum = 0;
        for (let i = 0; i < dataArray.length; i += 1) sum += dataArray[i];
        const avg = sum / dataArray.length;
        setMicLevel(recordingStateRef.current === "paused" ? 0 : Math.min(100, Math.round((avg / 90) * 100)));
        rafRef.current = requestAnimationFrame(tick);
      };
      rafRef.current = requestAnimationFrame(tick);
    } catch {
      // Non-blocking audio visualizer
    }
  };

  const startRecording = useCallback(async () => {
    setMicError("");
    stopSpeaking();

    if (!navigator.mediaDevices?.getUserMedia) {
      setMicError("Microphone capture is unavailable in this browser. Please type your answer below.");
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      mediaStreamRef.current = stream;

      // Real audio recording for Replay feature
      if (typeof MediaRecorder !== "undefined") {
        audioChunksRef.current = [];
        const recorder = new MediaRecorder(stream);
        recorder.ondataavailable = (evt) => {
          if (evt.data && evt.data.size > 0) audioChunksRef.current.push(evt.data);
        };
        recorder.onstop = () => {
          if (audioChunksRef.current.length > 0) {
            const blob = new Blob(audioChunksRef.current, { type: recorder.mimeType || "audio/webm" });
            const url = URL.createObjectURL(blob);
            setAudioUrl((prev) => {
              if (prev) URL.revokeObjectURL(prev);
              return url;
            });
          }
        };
        recorder.start();
        mediaRecorderRef.current = recorder;
      }

      startAudioMeter(stream);
      setRecordingState("recording");
      recordingStateRef.current = "recording";

      if (sttSupported) {
        manualStopRef.current = false;
        const recognition = new SpeechRecognitionAPI();
        recognition.continuous = true;
        recognition.interimResults = true;
        recognition.lang = "en-US";

        recognition.onresult = (event) => {
          let finalAddition = "";
          let interim = "";
          for (let i = event.resultIndex; i < event.results.length; i += 1) {
            const piece = event.results[i][0].transcript;
            if (event.results[i].isFinal) {
              finalAddition += piece + " ";
            } else {
              interim += piece;
            }
          }
          if (finalAddition) {
            setTranscript((prev) => {
              const joined = prev ? `${prev.trim()} ${finalAddition.trim()}` : finalAddition.trim();
              return joined;
            });
            setAnswerSource((prev) => (prev === "edited_voice" ? "edited_voice" : "voice"));
          }
          setInterimTranscript(interim);
        };

        recognition.onerror = (event) => {
          if (event.error === "not-allowed" || event.error === "service-not-allowed") {
            setMicError("Microphone permission denied. Allow mic access or use the text box below.");
            manualStopRef.current = true;
            setRecordingState("idle");
            stopMediaStream();
          } else if (event.error !== "no-speech" && event.error !== "aborted") {
            setMicError(`Speech recognition notice (${event.error}). You can edit or type your answer anytime.`);
          }
        };

        recognition.onend = () => {
          setInterimTranscript("");
          if (!manualStopRef.current && recordingStateRef.current === "recording") {
            try {
              recognition.start();
            } catch {
              // ignore restart race
            }
          }
        };

        recognitionRef.current = recognition;
        recognition.start();
      } else {
        setMicError(
          "Live Speech-to-Text is not supported in this browser (try Chrome or Edge). Audio is recording for replay; please type your transcript below."
        );
      }
    } catch (err) {
      if (err?.name === "NotAllowedError" || err?.name === "PermissionDeniedError") {
        setMicError("Microphone permission was denied. Enable mic permissions in your browser or use text fallback.");
      } else if (err?.name === "NotFoundError") {
        setMicError("No microphone device detected. Use the text answer box below.");
      } else {
        setMicError("Could not access microphone. Use the text answer box below.");
      }
      setRecordingState("idle");
    }
  }, [SpeechRecognitionAPI, stopMediaStream, stopSpeaking, sttSupported]);

  const stopRecording = useCallback(() => {
    manualStopRef.current = true;
    setRecordingState("idle");
    recordingStateRef.current = "idle";
    setInterimTranscript("");
    try {
      recognitionRef.current?.stop();
    } catch {
      // ignore
    }
    try {
      if (mediaRecorderRef.current && mediaRecorderRef.current.state !== "inactive") {
        mediaRecorderRef.current.stop();
      }
    } catch {
      // ignore
    }
    stopMediaStream();
  }, [stopMediaStream]);

  const pauseRecording = useCallback(() => {
    if (recordingState !== "recording") return;
    manualStopRef.current = true;
    setRecordingState("paused");
    recordingStateRef.current = "paused";
    setInterimTranscript("");
    try {
      recognitionRef.current?.stop();
    } catch {
      // ignore
    }
    try {
      if (mediaRecorderRef.current?.state === "recording") {
        mediaRecorderRef.current.pause();
      }
    } catch {
      // ignore
    }
  }, [recordingState]);

  const resumeRecording = useCallback(() => {
    if (recordingState !== "paused") return;
    setRecordingState("recording");
    recordingStateRef.current = "recording";
    try {
      if (mediaRecorderRef.current?.state === "paused") {
        mediaRecorderRef.current.resume();
      }
    } catch {
      // ignore
    }
    if (recognitionRef.current) {
      manualStopRef.current = false;
      try {
        recognitionRef.current.start();
      } catch {
        // ignore
      }
    }
  }, [recordingState]);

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
    audio.play().catch(() => {
      setIsReplaying(false);
      replayAudioRef.current = null;
    });
  }, [audioUrl]);

  const resetTranscript = useCallback(() => {
    stopRecording();
    setTranscript("");
    setInterimTranscript("");
    setAnswerSource("text");
    setMicError("");
    setAudioUrl((prev) => {
      if (prev) URL.revokeObjectURL(prev);
      return null;
    });
  }, [stopRecording]);

  const updateTranscriptManual = useCallback((value) => {
    setTranscript(value);
    setAnswerSource((prev) => (prev === "voice" || prev === "edited_voice" ? "edited_voice" : "text"));
  }, []);

  return {
    ttsSupported,
    sttSupported,
    voices,
    selectedVoiceURI,
    setSelectedVoiceURI,
    isSpeaking,
    speak,
    stopSpeaking,
    recordingState,
    transcript,
    interimTranscript,
    answerSource,
    micLevel,
    micError,
    audioUrl,
    isReplaying,
    startRecording,
    stopRecording,
    pauseRecording,
    resumeRecording,
    replayRecording,
    resetTranscript,
    updateTranscriptManual,
  };
}
