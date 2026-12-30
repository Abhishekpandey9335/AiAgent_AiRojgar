import { useState } from "react";
import { screenResume } from "../services/api";

export default function Screening({ role, result, onResult }) {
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
    <div className="screening">
      <label>Step 1: Upload resume for {role} (60+ unlocks the interview)
        <input type="file" accept=".pdf,.docx,.txt" disabled={busy || !role} onChange={upload} />
      </label>
      {busy && <p>Checking your resume…</p>}
      {error && <p role="alert">{error}</p>}
      {result && (
        <div>
          <b>Practice screening score: {result.score}/100 {result.passed ? "✅ Unlocked" : "🔒 Locked"}</b>
          <p>{result.parts.map((p) => `${p.name} ${p.got}/${p.max}`).join(" · ")}</p>
          <p>Matched: {result.have.join(", ") || "none"}</p>
          {result.missing.length > 0 && <p>Learn next: {result.missing.join(", ")}. Add them to your resume only after you have used them.</p>}
        </div>
      )}
    </div>
  );
}
