import { useState } from "react";
import { authenticate } from "../services/api";

export default function AuthScreen({ onSignedIn }) {
  const [mode, setMode] = useState("login");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const signup = mode === "signup";

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      onSignedIn(await authenticate(mode, username, password));
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  return (
    <div className="auth">
      <div className="intro">
        <div className="brand"><span className="avatar">AR</span><b>AiRojgar</b></div>
        <h1>Your AI career advisor</h1>
        <p>Find jobs, check your resume, prepare for interviews and keep every conversation in one place.</p>
      </div>
      <form onSubmit={submit}>
        <h2>{signup ? "Create your account" : "Welcome back"}</h2>
        <label>Username
          <input value={username} autoComplete="username" required minLength={3} maxLength={60}
            onChange={(e) => setUsername(e.target.value)} />
        </label>
        <label>Password
          <input type="password" value={password} required minLength={signup ? 8 : 1}
            autoComplete={signup ? "new-password" : "current-password"} onChange={(e) => setPassword(e.target.value)} />
        </label>
        {error && <p className="error" role="alert">{error}</p>}
        <button className="btn" disabled={busy}>{busy ? "Please wait…" : signup ? "Sign up" : "Log in"}</button>
        <p className="switcher">
          {signup ? "Already have an account?" : "New here?"}
          <button type="button" onClick={() => { setMode(signup ? "login" : "signup"); setError(""); }}>
            {signup ? "Log in" : "Create account"}
          </button>
        </p>
      </form>
    </div>
  );
}
