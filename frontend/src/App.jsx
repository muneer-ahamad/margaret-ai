
import { useEffect, useRef, useState } from "react";

import {
  Mic,
  Square,
  Pause,
  Play,
  HeartHandshake,
  ShieldCheck,
  Clock3,
  ArrowRight,
  RotateCcw,
  MessageSquare,
  AlertCircle,
  Volume2,
  Send,
  CheckCircle2,
  LoaderCircle,
  BookOpen,
  Activity,
} from "lucide-react";

import {
  startSession,
  sendVoice,
  sendText,
  endSession,
} from "./services/api";

import "./App.css";
import FeedbackReport from "./components/FeedbackReport";

const WAVE_HEIGHTS = [
  8, 14, 22, 35, 18, 42, 28,
  48, 20, 38, 24, 12, 30, 17, 8,
];

function Waveform({ active }) {
  return (
    <div
      className={`waveform ${active ? "animated" : ""}`}
      aria-hidden="true"
    >
      {WAVE_HEIGHTS.map((height, index) => (
        <span
          key={index}
          style={{
            height: `${height}px`,
            animationDelay: `${index * 0.07}s`,
          }}
        />
      ))}
    </div>
  );
}

function formatTime(seconds) {
  const minutes = Math.floor(seconds / 60);
  const remainder = seconds % 60;

  return `${String(minutes).padStart(2, "0")}:${String(
    remainder
  ).padStart(2, "0")}`;
}

export default function App() {
  const [screen, setScreen] = useState("briefing");
  const [sessionId, setSessionId] = useState(null);
  const [status, setStatus] = useState("idle");
  const [messages, setMessages] = useState([]);
  const [sessionStatus, setSessionStatus] =
    useState("active");

  const [error, setError] = useState("");
  const [text, setText] = useState("");
  const [showText, setShowText] = useState(false);
  const [elapsed, setElapsed] = useState(0);
  const [recordingSeconds, setRecordingSeconds] =
    useState(0);

  const [latency, setLatency] = useState(null);
  const [summary, setSummary] = useState(null);
  const [acknowledged, setAcknowledged] =
    useState(false);

  const recorderRef = useRef(null);
  const streamRef = useRef(null);
  const audioRef = useRef(null);
  const lastAudioRef = useRef(null);
  const recordingTimerRef = useRef(null);
  const transcriptRef = useRef(null);
  const busyRef = useRef(false);
  const discardRecordingRef = useRef(false);

  const terminal = sessionStatus !== "active";

  const busy = [
    "starting",
    "processing",
    "ending",
    "requesting-mic",
  ].includes(status);

  useEffect(() => {
    if (screen !== "simulation" || terminal) return;

    const timer = setInterval(() => {
      setElapsed((previous) => previous + 1);
    }, 1000);

    return () => clearInterval(timer);
  }, [screen, terminal]);

  useEffect(() => {
    transcriptRef.current?.scrollTo({
      top: transcriptRef.current.scrollHeight,
      behavior: "smooth",
    });
  }, [messages]);

  useEffect(() => {
    return () => {
      discardRecordingRef.current = true;

      clearInterval(recordingTimerRef.current);

      if (recorderRef.current?.state === "recording") {
        recorderRef.current.stop();
      }

      streamRef.current?.getTracks().forEach(
        (track) => track.stop()
      );

      audioRef.current?.pause();
    };
  }, []);

  function stopAudio() {
    if (audioRef.current) {
      audioRef.current.onended = null;
      audioRef.current.onerror = null;
      audioRef.current.pause();
      audioRef.current = null;
    }
  }

  async function playAudio(
    base64,
    contentType = "audio/wav",
    finishedStatus = "idle"
  ) {
    stopAudio();

    if (!base64) {
      setStatus(finishedStatus);
      return;
    }

    lastAudioRef.current = {
      base64,
      contentType,
    };

    const audio = new Audio(
      `data:${contentType};base64,${base64}`
    );

    audioRef.current = audio;

    setStatus("speaking");

    audio.onended = () => {
      if (audioRef.current === audio) {
        audioRef.current = null;
        setStatus(finishedStatus);
      }
    };

    audio.onerror = () => {
      if (audioRef.current === audio) {
        setStatus(finishedStatus);
        setError("Audio playback failed. Read the transcript.");
      }
    };

    try {
      await audio.play();
    } catch {
      if (audioRef.current === audio) {
        setStatus(finishedStatus);
        setError(
          "Playback was blocked. Use Replay response."
        );
      }
    }
  }

  async function begin() {
    if (busyRef.current || !acknowledged) return;

    busyRef.current = true;
    setStatus("starting");
    setError("");

    try {
      const data = await startSession();

      setSessionId(data.session_id);
      setSessionStatus(data.status);
      setMessages([
        {
          role: "assistant",
          content: data.greeting,
        },
      ]);

      setElapsed(0);
      setLatency(null);
      setSummary(null);
      lastAudioRef.current = null;

      setScreen("simulation");

      await playAudio(
        data.audio_base64,
        data.audio_content_type
      );
    } catch (err) {
      setError(err.message);
      setStatus("idle");
    } finally {
      busyRef.current = false;
    }
  }

  async function processInput(input, mode) {
    if (busyRef.current || terminal) return;

    busyRef.current = true;
    setStatus("processing");
    setError("");

    const started = performance.now();

    try {
      const data =
        mode === "voice"
          ? await sendVoice(sessionId, input)
          : await sendText(sessionId, input);

      setMessages((previous) => [
        ...previous,
        {
          role: "user",
          content: data.student_text,
        },
        {
          role: "assistant",
          content: data.reply,
          facilitator: data.out_of_character,
        },
      ]);

      setSessionStatus(data.status);

      setLatency({
        ...data.latency,
        browserSeconds:
          (performance.now() - started) / 1000,
      });

      if (data.audio_error) {
        setError(
          "Voice generation failed. The response is available below."
        );
      }

      const finishedStatus =
        data.status === "active" ? "idle" : "ended";

      lastAudioRef.current = null;

      await playAudio(
        data.audio_base64,
        data.audio_content_type,
        finishedStatus
      );
    } catch (err) {
      setError(err.message);
      setStatus("idle");
    } finally {
      busyRef.current = false;
    }
  }

  async function startRecording() {
    if (
      busyRef.current ||
      status !== "idle" ||
      terminal
    ) return;

    setError("");
    setStatus("requesting-mic");
    busyRef.current = true;

    try {
      if (
        !navigator.mediaDevices?.getUserMedia ||
        typeof MediaRecorder === "undefined"
      ) {
        throw new Error(
          "Microphone recording is unavailable in this browser."
        );
      }

      const stream =
        await navigator.mediaDevices.getUserMedia({
          audio: {
            echoCancellation: true,
            noiseSuppression: true,
            autoGainControl: true,
          },
        });

      streamRef.current = stream;

      const formats = [
        "audio/webm;codecs=opus",
        "audio/webm",
        "audio/mp4",
        "audio/ogg",
      ];

      const mimeType = formats.find((format) =>
        MediaRecorder.isTypeSupported(format)
      );

      const recorder = mimeType
        ? new MediaRecorder(stream, { mimeType })
        : new MediaRecorder(stream);

      recorderRef.current = recorder;
      discardRecordingRef.current = false;

      const chunks = [];

      recorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          chunks.push(event.data);
        }
      };

      recorder.onstop = () => {
        clearInterval(recordingTimerRef.current);

        stream.getTracks().forEach(
          (track) => track.stop()
        );

        streamRef.current = null;

        if (discardRecordingRef.current) return;

        const blob = new Blob(chunks, {
          type: recorder.mimeType || "audio/webm",
        });

        if (!blob.size) {
          setStatus("idle");
          setError("No audio recorded. Try again.");
          return;
        }

        processInput(blob, "voice");
      };

      recorder.start();

      setRecordingSeconds(0);
      setStatus("recording");

      const started = performance.now();

      recordingTimerRef.current = setInterval(() => {
        const seconds = Math.floor(
          (performance.now() - started) / 1000
        );

        setRecordingSeconds(seconds);

        if (
          seconds >= 30 &&
          recorder.state === "recording"
        ) {
          recorder.stop();
        }
      }, 250);
    } catch {
      streamRef.current?.getTracks().forEach(
        (track) => track.stop()
      );

      setError(
        "Microphone unavailable. Check permissions or use text input."
      );

      setStatus("idle");
    } finally {
      busyRef.current = false;
    }
  }

  function stopRecording() {
    if (recorderRef.current?.state === "recording") {
      clearInterval(recordingTimerRef.current);
      setStatus("processing");
      recorderRef.current.stop();
    }
  }

  function togglePause() {
    if (busy || terminal || status === "recording") {
      return;
    }

    if (status === "paused") {
      setStatus("idle");
    } else {
      stopAudio();
      setStatus("paused");
    }
  }

  function replay() {
    if (
      busy ||
      status === "recording" ||
      !lastAudioRef.current
    ) return;

    const { base64, contentType } =
      lastAudioRef.current;

    playAudio(
      base64,
      contentType,
      terminal ? "ended" : "idle"
    );
  }

  async function finish() {
    if (busyRef.current || status === "recording") {
      return;
    }

    busyRef.current = true;

    stopAudio();
    setStatus("ending");
    setError("");

    try {
      const data = await endSession(sessionId);

      setSummary(data);
      setSessionStatus(data.status);
      setScreen("summary");
      setStatus("ended");
    } catch (err) {
      setError(err.message);
      setStatus(terminal ? "ended" : "idle");
    } finally {
      busyRef.current = false;
    }
  }

  function reset() {
    stopAudio();

    setScreen("briefing");
    setSessionId(null);
    setMessages([]);
    setSummary(null);
    setSessionStatus("active");
    setStatus("idle");
    setError("");
    setAcknowledged(false);
    setShowText(false);
    setText("");
    setLatency(null);
    setElapsed(0);
    lastAudioRef.current = null;
  }

  const statusLabels = {
    idle: "Ready to listen",
    starting: "Preparing simulation",
    "requesting-mic": "Requesting microphone",
    recording: "Listening to you",
    processing: "Preparing response",
    speaking: "Speaking",
    paused: "Session paused",
    ending: "Ending session",
    ended: "Session ended",
  };

  return (
    <div className="app">
      <header className="topbar">
        <div className="brand">
          <div className="brand-icon">
            <HeartHandshake size={23} />
          </div>
          <div>
            <strong>Margaret</strong>
            <small>CARE SIMULATION</small>
          </div>
        </div>

        <div className="header-label">
          <ShieldCheck size={16} />
          Educational simulation
        </div>
      </header>

      <main className="main-container">

        {screen === "briefing" && (
          <section className="briefing fade-in">
            <div className="eyebrow">
              LEARNING EXPERIENCE / SCENARIO 01
            </div>

            <h1>Care begins with listening.</h1>

            <p className="lead">
              Practise person-centred communication
              in a safe, fictional care scenario.
            </p>

            <div className="briefing-grid">
              <div className="resident-intro panel">
                <div className="avatar avatar-large">
                  M
                </div>

                <span className="subtle-tag">
                  Fictional resident
                </span>

                <h2>Meet Margaret</h2>

                <p className="muted">
                  82 years old · Mild memory loss
                </p>

                <p>
                  Margaret values her independence
                  and privacy. Today, she is reluctant
                  to have a shower.
                </p>

                <div className="resident-detail">
                  <Clock3 size={17} />
                  Suggested practice: 3–5 minutes
                </div>
              </div>

              <div className="briefing-details panel">
                <div className="section-label">
                  <BookOpen size={18} />
                  YOUR SCENARIO
                </div>

                <h2>Supporting personal care</h2>

                <p>
                  You are a care student supporting
                  Margaret with her daily personal
                  care. Speak to her naturally and
                  explore her concerns.
                </p>

                <div className="objectives">
                  {[
                    "Listen and respond with empathy.",
                    "Seek consent without applying pressure.",
                    "Protect independence, privacy and dignity.",
                  ].map((objective) => (
                    <div key={objective}>
                      <CheckCircle2 size={18} />
                      <span>{objective}</span>
                    </div>
                  ))}
                </div>

                <div className="notice">
                  <ShieldCheck size={20} />
                  <p>
                    Success does not require Margaret
                    to agree to a shower. Respecting
                    her refusal is a valid outcome.
                  </p>
                </div>
              </div>
            </div>

            <label className="privacy-check">
              <input
                type="checkbox"
                checked={acknowledged}
                onChange={(event) =>
                  setAcknowledged(event.target.checked)
                }
              />

              <span>
                I understand this is an AI simulation.
                I will use fictional information only.
                Audio and dialogue are processed by an
                external AI provider.
              </span>
            </label>

            {error && (
              <div className="error-box" role="alert">
                {error}
              </div>
            )}

            <button
              className="primary start-button"
              onClick={begin}
              disabled={!acknowledged || busy}
            >
              {busy ? "Preparing..." : "Begin simulation"}
              <ArrowRight size={19} />
            </button>
          </section>
        )}

        {screen === "simulation" && (
          <section className="simulation fade-in">
            <div className="simulation-heading">
              <div>
                <div className="eyebrow">
                  SCENARIO 01 / PERSONAL CARE
                </div>

                <h1>Person-centred care</h1>
                <p className="muted">
                  Listen, understand and respond.
                </p>
              </div>

              <div className="timer">
                <Clock3 size={18} />
                {formatTime(elapsed)}
              </div>
            </div>

            {sessionStatus === "escalated" && (
              <div className="safety-banner" role="alert">
                <AlertCircle size={24} />

                <div>
                  <strong>Simulation paused for support</strong>

                  <p>
                    Please speak with your trainer
                    before continuing. You do not need
                    to complete this exercise.
                  </p>
                </div>
              </div>
            )}

            <div className="simulation-grid">
              <div className="voice-panel">
                <div className="voice-top">
                  <span className="subtle-tag">
                    {terminal ? "Session ended" : "Live session"}
                  </span>

                  <span className="ai-label">
                    AI resident
                  </span>
                </div>

                <div className="voice-centre">
                  <div
                    className={`avatar-ring ${
                      status === "speaking"
                        ? "speaking"
                        : ""
                    }`}
                  >
                    <div className="avatar">M</div>
                  </div>

                  <h2>
                    {sessionStatus === "escalated"
                      ? "Training facilitator"
                      : "Margaret"}
                  </h2>

                  <p className="muted">
                    {sessionStatus === "escalated"
                      ? "Out of character"
                      : "82 years old · Fictional resident"}
                  </p>

                  <Waveform
                    active={
                      status === "recording" ||
                      status === "speaking"
                    }
                  />

                  <div
                    className="voice-status"
                    role="status"
                    aria-live="polite"
                  >
                    {busy && (
                      <LoaderCircle
                        className="spinner"
                        size={16}
                      />
                    )}

                    {statusLabels[status]}

                    {status === "recording" &&
                      ` · ${recordingSeconds}/30s`}
                  </div>
                </div>

                <button
                  className="replay-button"
                  onClick={replay}
                  disabled={
                    busy ||
                    status === "recording" ||
                    !lastAudioRef.current
                  }
                >
                  <Volume2 size={16} />
                  Replay response
                </button>
              </div>

              <div className="transcript-panel panel">
                <div className="transcript-header">
                  <MessageSquare size={19} />
                  <h3>Live transcript</h3>
                </div>

                <div
                  className="transcript"
                  ref={transcriptRef}
                  role="log"
                  aria-live="polite"
                >
                  {messages.map((message, index) => (
                    <div
                      key={index}
                      className={`message ${
                        message.role === "user"
                          ? "student-message"
                          : "resident-message"
                      } ${
                        message.facilitator
                          ? "facilitator-message"
                          : ""
                      }`}
                    >
                      <span className="message-label">
                        {message.role === "user"
                          ? "YOU"
                          : message.facilitator
                            ? "FACILITATOR"
                            : "MARGARET"}
                      </span>

                      <p>{message.content}</p>
                    </div>
                  ))}

                  {status === "processing" && (
                    <div className="processing-text">
                      Preparing response...
                    </div>
                  )}
                </div>
              </div>
            </div>

            {error && (
              <div className="error-box" role="alert">
                <AlertCircle size={18} />
                {error}
              </div>
            )}

            {!terminal && (
              <>
                <div className="controls">
                  <button
                    className="secondary"
                    onClick={togglePause}
                    disabled={
                      busy || status === "recording"
                    }
                  >
                    {status === "paused"
                      ? <Play size={18} />
                      : <Pause size={18} />}

                    {status === "paused"
                      ? "Resume"
                      : "Pause"}
                  </button>

                  <button
                    className={`primary microphone ${
                      status === "recording"
                        ? "recording"
                        : ""
                    }`}
                    onClick={
                      status === "recording"
                        ? stopRecording
                        : startRecording
                    }
                    disabled={
                      status !== "idle" &&
                      status !== "recording"
                    }
                  >
                    {status === "recording"
                      ? <Square size={20} />
                      : <Mic size={20} />}

                    {status === "recording"
                      ? "Stop & send"
                      : "Start speaking"}
                  </button>

                  <button
                    className="danger-button"
                    onClick={finish}
                    disabled={
                      busy || status === "recording"
                    }
                  >
                    End session
                  </button>
                </div>

                <div className="text-fallback">
                  <button
                    className="text-link"
                    onClick={() =>
                      setShowText((previous) => !previous)
                    }
                  >
                    {showText
                      ? "Hide text input"
                      : "Use text instead"}
                  </button>

                  {showText && (
                    <form
                      className="text-form"
                      onSubmit={(event) => {
                        event.preventDefault();

                        if (
                          text.trim() &&
                          status === "idle"
                        ) {
                          const value = text.trim();
                          setText("");
                          processInput(value, "text");
                        }
                      }}
                    >
                      <input
                        value={text}
                        maxLength={2000}
                        placeholder="Speak to Margaret..."
                        aria-label="Message to Margaret"
                        onChange={(event) =>
                          setText(event.target.value)
                        }
                        disabled={status !== "idle"}
                      />

                      <button
                        className="primary"
                        type="submit"
                        aria-label="Send message"
                        disabled={
                          status !== "idle" ||
                          !text.trim()
                        }
                      >
                        <Send size={18} />
                      </button>
                    </form>
                  )}
                </div>
              </>
            )}

            {terminal && (
              <button
                className="primary start-button"
                onClick={finish}
                disabled={busy}
              >
                View session summary
                <ArrowRight size={18} />
              </button>
            )}

            {latency && (
              <div className="latency-indicator">
                <Activity size={14} />
                Last response:{" "}
                {latency.browserSeconds.toFixed(2)}s
              </div>
            )}
          </section>
        )}

        {screen === "summary" && summary && (
          <section className="summary fade-in">
            <div className="eyebrow">
              SESSION REFLECTION
            </div>

            <h1>
              {summary.status === "escalated"
                ? "Your session has been paused."
                : "Practice completed."}
            </h1>

            <p className="lead">
              {summary.status === "escalated"
                ? "Speak with your trainer before beginning another exercise."
                : "Take a moment to reflect on your communication."}
            </p>

            <div className="summary-stats">
              <div className="panel stat">
                <span>Conversation turns</span>
                <strong>{summary.turn_count}</strong>
              </div>

              <div className="panel stat">
                <span>Session duration</span>
                <strong>{formatTime(elapsed)}</strong>
              </div>

              <div className="panel stat">
                <span>Session status</span>
                <strong>
                  {summary.status === "escalated"
                    ? "Paused"
                    : "Completed"}
                </strong>
              </div>
            </div>

            <FeedbackReport feedback={summary.feedback} />

            <button
              className="secondary start-button"
              onClick={reset}
            >
              <RotateCcw size={18} />
              Return to briefing
            </button>
          </section>
        )}
      </main>

      <footer>
        <ShieldCheck size={14} />
        Fictional scenario · AI-generated voice ·
        Not a clinical assessment
      </footer>
    </div>
  );
}
 