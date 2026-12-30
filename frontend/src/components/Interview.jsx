import { useEffect, useRef, useState } from "react";
import CameraView from "./CameraView.jsx";
import { useCamera } from "../hooks/useCamera.js";
import { canListen, useSpeech } from "../hooks/useSpeech.js";
import { interviewAnswer, interviewFinish, interviewOptions, interviewQuestion } from "../services/api";

import Screening from "./Screening.jsx";

const BACKGROUND = "airojgar_background";

export default function Interview({ onClose, onSaved }) {
  const dialog = useRef(null);
  const [options, setOptions] = useState(null);
  const [role, setRole] = useState("");
  const [level, setLevel] = useState("Fresher");
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState("");
  const [result, setResult] = useState(null);
  const [items, setItems] = useState([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [background, setBackground] = useState(() => {
    try { return localStorage.getItem(BACKGROUND) || ""; } catch { return ""; }
  });
  const [screens, setScreens] = useState({});
  const [entered, setEntered] = useState(false);
  const screen = screens[role];
  const camera = useCamera();
  const speech = useSpeech((text) => setAnswer((a) => `${a} ${text}`.trim().slice(0, 2000)));
  const open = useRef(true);
  const spoken = `${answer} ${speech.partial}`.trim().slice(0, 2000);

  useEffect(() => {
    open.current = true;
    if (!dialog.current.open) dialog.current.showModal();
    interviewOptions()
      .then((data) => { setOptions(data); setRole(data.roles[0]); })
      .catch((e) => setError(e.message));
    return () => { open.current = false; };
  }, []);

  async function run(task) {
    setBusy(true);
    setError("");
    try { await task(); } catch (e) { setError(e.message); }
    setBusy(false);
  }

  // Interviewer asks aloud, then the microphone turns on by itself.
  async function ask(text) {
    if (await speech.speak(text)) speech.listen();
  }

  const nextQuestion = (done) => run(async () => {
    speech.hush();
    const data = await interviewQuestion({ role, level, background, screening: screen?.token, asked: done.map((i) => i.question) });
    if (!open.current) return;
    setQuestion(data.question);
    setAnswer("");
    setResult(null);
    ask(data.question);
  });

  const submit = () => run(async () => {
    const text = spoken;
    speech.stopListening();
    speech.hush();
    const data = await interviewAnswer({ role, level, question, answer: text });
    if (!open.current) return;
    setResult(data);
    setItems((list) => [...list, { question, answer: text, ...data }]);
    speech.speak(data.score == null ? data.feedback : `You scored ${data.score} out of 10. ${data.feedback}`);
  });

  const finish = () => run(async () => {
    speech.hush();
    const chat = await interviewFinish({ role, level, items });
    if (open.current) onSaved(chat.id);
  });

  function close() {
    if (!question || window.confirm("Leave the interview? This progress will not be saved.")) onClose();
  }

  const number = result ? items.length : items.length + 1;
  const last = options && items.length >= options.total;
  const status = busy ? "Thinking…" : speech.speaking ? "Speaking…" : speech.listening ? "Listening to you…"
    : result ? "Feedback ready" : "Your turn";

  const selfView = (
    <div className="tile you">
      <CameraView camera={camera} />
      {!camera.on && <span className="off">Camera is off</span>}
      <span className="name">You {speech.listening && "🎙️"}</span>
    </div>
  );
  const cameraButton = (
    <button type="button" className={`control ${camera.on ? "live" : ""}`} onClick={camera.on ? camera.stop : camera.start}>
      📷 {camera.on ? "Camera on" : "Turn camera on"}
    </button>
  );

  return (
    <dialog ref={dialog} className={`interview ${question ? "call" : ""}`} aria-label="Mock interview"
      onCancel={(e) => { e.preventDefault(); close(); }}>
      <div className="sheet">
        <div className="row">
          <h2>🎤 Mock interview</h2>
          {question && <span className="muted">{role} · {level} · Question {number} of {options.total}</span>}
          <button type="button" className="tool" aria-label="Close" onClick={close}>✕</button>
        </div>
        {!question && !entered && (
          <Screening role={role} roles={options?.roles || []} onRole={setRole} result={screen}
            onEnter={() => setEntered(true)} onResult={(data) => {
              setScreens((all) => ({ ...all, [role]: data }));
              if (data.passed) setBackground(data.claims);
            }} />
        )}

        {!question && (
          <div className="lobby" hidden={!entered}>
            {selfView}
            <div>
              <p className="muted">Face to face: the AI asks aloud, you answer by speaking. {options?.total || 5} questions.</p>
              <p><b>Role:</b> {role}{" "}
                <button type="button" className="control" onClick={() => setEntered(false)}>Change or re-upload resume</button>
              </p>
              <label>Level
                <select value={level} onChange={(e) => setLevel(e.target.value)}>
                  {options?.levels.map((l) => <option key={l}>{l}</option>)}
                </select>
              </label>
              <label>Your professional background (optional)
                <textarea rows={4} value={background} maxLength={1000}
                  placeholder="Example: B.Tech CSE 3rd year. Skills: Java, Spring Boot, DSA. Project: job portal with a RAG chatbot. Internship: AI intern, 3 months."
                  onChange={(e) => {
                    setBackground(e.target.value);
                    try { localStorage.setItem(BACKGROUND, e.target.value); } catch { /* not saved */ }
                  }} />
              </label>
              <div className="actions">
                {cameraButton}
                <button type="button" className="btn" disabled={busy || !screen?.passed} onClick={() => nextQuestion([])}>
                  {busy ? "Preparing…" : "Start interview"}
                </button>
              </div>
              <p className="hint">
                {canListen ? "Your video is not recorded or uploaded. Your browser may send your voice to its speech service to turn it into text."
                  : "This browser cannot hear you. Use Chrome or Edge for voice, or type your answers."}
              </p>
            </div>
          </div>
        )}

        {question && (
          <>
            <progress value={items.length} max={options.total} />
            <div className="stage">
              <div className={`tile ai ${speech.speaking ? "talking" : ""}`}>
                <span className="face">AR</span>
                <span className="status" role="status">{status}</span>
                <span className="name">AI Interviewer</span>
              </div>
              {selfView}
            </div>
            <h3>{question}</h3>
            <textarea rows={3} value={spoken} maxLength={2000} disabled={Boolean(result)} aria-label="Your answer"
              placeholder={canListen ? "Speak your answer. The words appear here, and you can correct them."
                : "Type your answer…"}
              onChange={(e) => { speech.stopListening(false); setAnswer(e.target.value); }} />
            {result && (
              <div className="feedback">
                {result.score != null && <span className="score">{result.score}/10</span>}
                <p>{result.feedback}</p>
                {result.better_answer && <p><b>Better answer:</b> {result.better_answer}</p>}
              </div>
            )}
            <div className="actions controls">
              {!result && canListen && (
                <button type="button" className={`control ${speech.listening ? "live" : ""}`} disabled={busy}
                  onClick={() => (speech.listening ? speech.stopListening() : speech.listen())}>
                  🎙️ {speech.listening ? "Mic on" : "Speak answer"}
                </button>
              )}
              {cameraButton}
              {!result && (
                <button type="button" className="control" disabled={busy} onClick={() => ask(question)}>🔊 Repeat</button>
              )}
              {!result && (
                <button type="button" className="btn" disabled={busy || !spoken} onClick={submit}>
                  {busy ? "Checking…" : "Done, check answer"}
                </button>
              )}
              {result && !last && (
                <button type="button" className="btn" disabled={busy} onClick={() => nextQuestion(items)}>
                  {busy ? "Preparing…" : "Next question"}
                </button>
              )}
              {items.length > 0 && (result || !busy) && (
                <button type="button" className={last ? "btn" : "control"} disabled={busy} onClick={finish}>
                  End and save report
                </button>
              )}
            </div>
          </>
        )}
        {[error, camera.error, speech.error].filter(Boolean).map((text) => (
          <p key={text} className="error" role="alert">{text}</p>
        ))}
      </div>
    </dialog>
  );
}
