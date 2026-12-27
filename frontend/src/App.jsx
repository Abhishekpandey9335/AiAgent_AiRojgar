import { useState } from "react";
import Chat from "./Chat.jsx";
import { Companies, Jobs, Notes, Resume } from "./Pages.jsx";

const NAV = [["home", "Home"], ["jobs", "Private Jobs"], ["internships", "Internships"], ["companies", "Companies"], ["notes", "Strategies"]];

function Home({ go, search, ask }) {
  const [q, setQ] = useState("");
  const floating = [["🤖", "AI Career Advisor", "Personalized guidance", "chat"],
    ["💼", "Interview Preparation", "Notes and tips", "notes"],
    ["🏢", "Top Companies", "Explore hiring now", "companies"]];
  return (
    <div className="hero">
      <div>
        <h1>Dream Big.<span>Learn More. Grow Faster.</span></h1>
        <p>Where talent meets opportunity, skills meet growth, and ambition meets the right career.</p>
        <div className="actions">
          <button className="btn" onClick={() => go("jobs")}>💼 Find Private Jobs →</button>
          <button className="btn ghost" onClick={() => go("resume")}>🤖 Get My Career Match</button>
        </div>
      </div>
      <div className="visual">
        <div className="floating">
          {floating.map(([icon, title, sub, page]) => (
            <button key={title} className="card" onClick={() => go(page)}>
              <i>{icon}</i><span><b>{title}</b><small>{sub}</small></span><em>›</em>
            </button>
          ))}
        </div>
        <span className="script">Build<br />Your Future</span>
        <div className="laptop">
          <div className="screen">
            <small>🚀 AiRojgar</small>
            <h3>Your Dream Job Awaits</h3>
            <form onSubmit={(e) => { e.preventDefault(); if (q.trim()) ask(q); }}>
              <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Ask AI about jobs, internships…" />
              <button>→</button>
            </form>
            <div className="tiles">
              <button onClick={() => search("")}>💼<small>Jobs</small></button>
              <button onClick={() => go("internships")}>🎓<small>Internships</small></button>
              <button onClick={() => go("companies")}>🏢<small>Companies</small></button>
              <button onClick={() => go("notes")}>📖<small>Study Material</small></button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default function App() {
  const [page, setPage] = useState("home");
  const [query, setQuery] = useState("");
  const [first, setFirst] = useState("");
  const [messages, setMessages] = useState([]);

  const go = (p) => { setQuery(""); setPage(p); window.scrollTo(0, 0); };
  const search = (q) => { go("jobs"); setQuery(q); };
  const ask = (q) => { setFirst(q); go("chat"); };

  return (
    <>
      <nav>
        <button className="logo" onClick={() => go("home")}>🎓 AiRojgar<span>.in</span></button>
        <div className="links">
          {NAV.map(([id, label]) => (
            <button key={id} className={page === id ? "active" : ""} onClick={() => go(id)}>{label}</button>
          ))}
        </div>
        <button className="pill solid" onClick={() => go("resume")}>📄 Resume Checker <mark>Free</mark></button>
        <button className="pill" onClick={() => go("chat")}>✨ AI Advisor <mark className="red">New</mark></button>
      </nav>
      <main>
        {page === "home" && <Home go={go} search={search} ask={ask} />}
        {page === "jobs" && <Jobs key={"j" + query} type="Full-time" initial={query} />}
        {page === "internships" && <Jobs key="i" type="Internship" initial="" />}
        {page === "companies" && <Companies search={search} />}
        {page === "notes" && <Notes />}
        {page === "resume" && <Resume />}
        {page === "chat" && <Chat messages={messages} setMessages={setMessages} first={first} clearFirst={() => setFirst("")} />}
      </main>
      <footer>Demo data: companies, jobs and apply links are not real.</footer>
    </>
  );
}
