import { useEffect, useState } from "react";
import AuthScreen from "./components/AuthScreen.jsx";
import ChatView from "./components/ChatView.jsx";
import { getMe, hasToken, logout, setToken, whenSignedOut } from "./services/api";

export default function App() {
  const [username, setUsername] = useState(null);
  const [checking, setChecking] = useState(hasToken);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    whenSignedOut(() => setUsername(null));
    if (!hasToken()) return;
    getMe()
      .then((user) => setUsername(user.username))
      .catch(() => setFailed(hasToken()))
      .finally(() => setChecking(false));
  }, []);

  function signedIn({ token, username: name }) {
    setToken(token);
    setUsername(name);
  }

  async function signOut() {
    await logout().catch(() => {});
    setToken("");
    setUsername(null);
  }

  if (checking) return <p className="muted center">Loading…</p>;
  if (failed && !username) {
    return (
      <div className="center">
        <p>Cannot reach the server. Check that the backend is running.</p>
        <button type="button" className="btn" onClick={() => window.location.reload()}>Try again</button>
      </div>
    );
  }
  return username ? <ChatView username={username} onLogout={signOut} /> : <AuthScreen onSignedIn={signedIn} />;
}
