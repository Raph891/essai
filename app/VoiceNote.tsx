"use client";

import { useEffect, useRef, useState } from "react";
import styles from "./VoiceNote.module.css";

type Mode = "clean" | "email" | "message" | "note" | "summary";

const MODES: { id: Mode; label: string; emoji: string }[] = [
  { id: "clean", label: "Nettoyer", emoji: "✨" },
  { id: "email", label: "Email", emoji: "✉️" },
  { id: "message", label: "Message", emoji: "💬" },
  { id: "note", label: "Note", emoji: "📝" },
  { id: "summary", label: "Résumé", emoji: "📌" },
];

type SpeechRecognitionLike = {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  start: () => void;
  stop: () => void;
  abort: () => void;
  onresult: ((e: any) => void) | null;
  onerror: ((e: any) => void) | null;
  onend: (() => void) | null;
};

export default function VoiceNote() {
  const [supported, setSupported] = useState(true);
  const [recording, setRecording] = useState(false);
  const [transcript, setTranscript] = useState("");
  const [interim, setInterim] = useState("");
  const [output, setOutput] = useState("");
  const [mode, setMode] = useState<Mode>("clean");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  const recognitionRef = useRef<SpeechRecognitionLike | null>(null);
  const finalRef = useRef<string>("");

  useEffect(() => {
    const SR =
      (typeof window !== "undefined" &&
        ((window as any).SpeechRecognition ||
          (window as any).webkitSpeechRecognition)) ||
      null;
    if (!SR) {
      setSupported(false);
      return;
    }
    const rec: SpeechRecognitionLike = new SR();
    rec.lang = "fr-FR";
    rec.continuous = true;
    rec.interimResults = true;
    rec.onresult = (e: any) => {
      let interimText = "";
      for (let i = e.resultIndex; i < e.results.length; i++) {
        const r = e.results[i];
        if (r.isFinal) {
          finalRef.current += r[0].transcript;
        } else {
          interimText += r[0].transcript;
        }
      }
      setTranscript(finalRef.current);
      setInterim(interimText);
    };
    rec.onerror = (e: any) => {
      if (e?.error === "no-speech" || e?.error === "aborted") return;
      setError(`Erreur micro : ${e?.error ?? "inconnue"}`);
      setRecording(false);
    };
    rec.onend = () => {
      setRecording(false);
      setInterim("");
    };
    recognitionRef.current = rec;
    return () => {
      try {
        rec.abort();
      } catch {}
    };
  }, []);

  const start = async () => {
    setError(null);
    setOutput("");
    setCopied(false);
    finalRef.current = "";
    setTranscript("");
    setInterim("");
    try {
      if (navigator.mediaDevices?.getUserMedia) {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        stream.getTracks().forEach((t) => t.stop());
      }
    } catch {
      setError("Autorise l'accès au micro dans ton navigateur.");
      return;
    }
    try {
      recognitionRef.current?.start();
      setRecording(true);
    } catch (e: any) {
      setError(`Impossible de démarrer : ${e?.message ?? e}`);
    }
  };

  const stop = () => {
    try {
      recognitionRef.current?.stop();
    } catch {}
    setRecording(false);
  };

  const toggle = () => {
    if (recording) stop();
    else start();
  };

  const rewrite = async () => {
    const text = (transcript + " " + interim).trim();
    if (!text) return;
    setLoading(true);
    setError(null);
    setOutput("");
    try {
      const res = await fetch("/api/rewrite", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text, mode }),
      });
      if (!res.ok) {
        const j = await res.json().catch(() => ({}));
        throw new Error(j.error || `HTTP ${res.status}`);
      }
      const data = await res.json();
      setOutput(data.text || "");
    } catch (e: any) {
      setError(e?.message ?? String(e));
    } finally {
      setLoading(false);
    }
  };

  const copy = async () => {
    if (!output) return;
    try {
      await navigator.clipboard.writeText(output);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch {
      setError("Copie impossible.");
    }
  };

  const reset = () => {
    finalRef.current = "";
    setTranscript("");
    setInterim("");
    setOutput("");
    setError(null);
    setCopied(false);
  };

  const liveText = (transcript + " " + interim).trim();

  return (
    <main className={styles.main}>
      <header className={styles.header}>
        <h1 className={styles.title}>Voice Note AI</h1>
        <p className={styles.sub}>Appuie, parle, l'IA réécrit.</p>
      </header>

      <div className={styles.modes}>
        {MODES.map((m) => (
          <button
            key={m.id}
            className={`${styles.mode} ${mode === m.id ? styles.modeActive : ""}`}
            onClick={() => setMode(m.id)}
            type="button"
          >
            <span aria-hidden>{m.emoji}</span> {m.label}
          </button>
        ))}
      </div>

      <section className={styles.transcriptCard}>
        {liveText ? (
          <p className={styles.transcript}>
            {transcript}
            <span className={styles.interim}>{interim}</span>
          </p>
        ) : (
          <p className={styles.placeholder}>
            {recording ? "Je t'écoute…" : "Appuie sur le bouton pour parler."}
          </p>
        )}
      </section>

      <div className={styles.micWrap}>
        <button
          type="button"
          aria-label={recording ? "Arrêter" : "Enregistrer"}
          onClick={toggle}
          disabled={!supported}
          className={`${styles.mic} ${recording ? styles.micRec : ""}`}
        >
          {recording ? (
            <span className={styles.stopIcon} />
          ) : (
            <MicIcon />
          )}
        </button>
        <p className={styles.micHint}>
          {!supported
            ? "Ton navigateur ne supporte pas la dictée. Essaie Chrome sur Android."
            : recording
            ? "Touche pour arrêter"
            : "Touche pour parler"}
        </p>
      </div>

      <div className={styles.actions}>
        <button
          type="button"
          className={styles.primary}
          onClick={rewrite}
          disabled={loading || !liveText || recording}
        >
          {loading ? "Réécriture…" : `Réécrire avec l'IA`}
        </button>
        <button
          type="button"
          className={styles.secondary}
          onClick={reset}
          disabled={loading || (!liveText && !output)}
        >
          Effacer
        </button>
      </div>

      {error && <div className={styles.error}>{error}</div>}

      {output && (
        <section className={styles.outputCard}>
          <div className={styles.outputHead}>
            <span className={styles.outputLabel}>Texte réécrit</span>
            <button type="button" className={styles.copy} onClick={copy}>
              {copied ? "Copié ✓" : "Copier"}
            </button>
          </div>
          <textarea
            className={styles.output}
            value={output}
            onChange={(e) => setOutput(e.target.value)}
            rows={Math.max(4, Math.min(20, output.split("\n").length + 2))}
          />
        </section>
      )}
    </main>
  );
}

function MicIcon() {
  return (
    <svg
      width="42"
      height="42"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden
    >
      <path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3z" />
      <path d="M19 10v2a7 7 0 0 1-14 0v-2" />
      <line x1="12" y1="19" x2="12" y2="22" />
    </svg>
  );
}
