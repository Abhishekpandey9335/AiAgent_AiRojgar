import { useState } from "react";
import { screenResume } from "../services/api";

export default function Screening({ role, roles, onRole, result, onResult, onEnter }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function upload(e) {
    const file = e.target.files[0];
    e.target.value = "";
    if (!file) return;
    setBusy(true);
    setError("");
    try { onResult(await screenResume(file, role)); } catch (err) { setError(err.message); }
    setBusy(false);
  }

  return (
    <section className="resume-page">
      <h2>Show us your resume</h2>
      <p>Score 60 or more to unlock your AI mock interview.</p>
      <label className="pick">Target role
        <select value={role} disabled={busy} onChange={(e) => onRole(e.target.value)}>
          {roles.map((r) => <option key={r}>{r}</option>)}
        </select>
      </label>
      <label className="drop">
        <span>📄</span>
        <b>{busy ? "Checking your resume…" : result ? "Upload another resume" : "Upload your resume"}</b>
        <small>PDF, DOCX or TXT, up to 3 MB</small>
        <input type="file" accept=".pdf,.docx,.txt" disabled={busy || !role} onChange={upload} />
      </label>
      {error && <p className="error" role="alert">{error}</p>}
      {result && (
        <div className="report" aria-live="polite">
          <div className="ring" style={{ "--p": result.score }}><b>{result.score}</b><small>/100</small></div>
          <h3>{result.passed ? "🎉 Congratulations! You are eligible for the mock interview" : "Almost there. Improve your resume and try again"}</h3>
          <p>{result.parts.map((p) => `${p.name} ${p.got}/${p.max}`).join(" · ")}</p>
          <p>Matched: {result.have.join(", ") || "none"}</p>
          {result.missing.length > 0 && <p>Learn next: {result.missing.join(", ")}</p>}
          <p><small>Practice score, capped at 89: there is always something to improve.</small></p>
          {result.passed && <button type="button" className="btn" onClick={onEnter}>Go to mock interview →</button>}
        </div>
      )}
    </section>
  );
}
