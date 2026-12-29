import { useCallback, useEffect, useRef, useState } from "react";

const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
export const canListen = Boolean(Recognition);
export const canSpeak = "speechSynthesis" in window;

const PROBLEMS = {
  "not-allowed": "Microphone is blocked. Click the icon in the address bar and allow the microphone.",
  "audio-capture": "No microphone found. Check the input device in Windows sound settings.",
  network: "The browser could not reach its speech service. Check your internet, or try Chrome or Edge.",
  "service-not-allowed": "This browser does not allow voice typing. Try Chrome or Edge.",
  "language-not-supported": "This browser cannot do voice typing in Indian English.",
};

// The AI speaks with the browser's voice and hears you through the browser's speech recognition.
export function useSpeech(onText) {
  const [speaking, setSpeaking] = useState(false);
  const [listening, setListening] = useState(false);
  const [error, setError] = useState("");
  const [partial, setPartial] = useState("");
  const pending = useRef("");
  const recognition = useRef(null);
  const turn = useRef(0);
  const handler = useRef(onText);
  handler.current = onText;

  // Keeps words the browser has heard but not yet confirmed, so they are never lost.
  const flush = useCallback((keep = true) => {
    const words = pending.current;
    pending.current = "";
    setPartial("");
    if (keep && words) handler.current(words);
  }, []);

  const stopListening = useCallback((keep = true) => {
    const current = recognition.current;
    recognition.current = null;
    if (current) {
      current.onresult = current.onend = current.onerror = null;
      current.abort();
    }
    flush(keep !== false);
    setListening(false);
  }, [flush]);

  const hush = useCallback(() => {
    turn.current += 1;
    if (canSpeak) window.speechSynthesis.cancel();
    setSpeaking(false);
  }, []);

  // Resolves to false if something else interrupted the voice.
  const speak = useCallback(async (text) => {
    stopListening();
    hush();
    const mine = turn.current;
    if (!canSpeak) return true;
    setSpeaking(true);
    // Short pieces: some browsers cut off long sentences.
    for (const part of text.replace(/[*`#]/g, "").match(/[^.?!]+[.?!]*/g) || []) {
      if (mine !== turn.current) return false;
      await new Promise((done) => {
        const line = new SpeechSynthesisUtterance(part.trim());
        line.lang = "en-IN";
        line.rate = 0.95;
        const timer = setTimeout(done, 4000 + part.length * 120);
        line.onend = line.onerror = () => { clearTimeout(timer); done(); };
        window.speechSynthesis.speak(line);
      });
    }
    if (mine !== turn.current) return false;
    setSpeaking(false);
    return true;
  }, [hush, stopListening]);

  const listen = useCallback(() => {
    if (!Recognition || recognition.current) return;
    hush();
    setError("");
    const current = new Recognition();
    current.lang = "en-IN";
    current.continuous = true;
    current.interimResults = true;
    let heard = 0;
    current.onresult = (event) => {
      let live = "";
      for (let i = heard; i < event.results.length; i++) {
        const words = event.results[i][0].transcript.trim();
        if (event.results[i].isFinal) {
          handler.current(words);
          heard = i + 1;
        } else {
          live = `${live} ${words}`.trim();
        }
      }
      pending.current = live;
      setPartial(live);
      setError("");
    };
    current.onerror = (event) => {
      if (event.error === "aborted") return;
      if (event.error === "no-speech") {
        setError("I cannot hear anything. Check that the right microphone is selected and not muted.");
        return;
      }
      setError(PROBLEMS[event.error] || `Voice input stopped (${event.error}). You can type your answer.`);
      stopListening();
    };
    // The browser stops after a pause, so start again until the user stops it.
    current.onend = () => {
      if (recognition.current !== current) return;
      heard = 0;
      flush();
      try { current.start(); } catch { stopListening(); }
    };
    recognition.current = current;
    try {
      current.start();
      setListening(true);
    } catch {
      setError("The microphone did not start. Press Speak answer again.");
      stopListening();
    }
  }, [hush, stopListening, flush]);

  useEffect(() => () => { stopListening(); hush(); }, [stopListening, hush]);

  return { speaking, listening, partial, error, speak, listen, stopListening, hush };
}
