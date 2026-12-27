import { useEffect, useRef, useState } from "react";
import { api, chatApi } from "./api";
import JobCard from "./JobCard.jsx";

const IDEAS = [
  ["Find jobs", "Java fresher jobs in Noida"],
  ["Internships", "Python internship in Pune"],
  ["Study notes", "DSA roadmap notes"],
  ["Resume help", "Resume tips for freshers"],
];

export default function Chat({ messages, setMessages, first, clearFirst }) {
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const end = useRef(null);
  const picker = useRef(null);
  const working = useRef(false);

  async function run(userText, request) {
    if (working.current) return;
    working.current = true;
    setBusy(true);
    setMessages((m) => [...m, { role: "user", text: userText }]);
    try {
      const reply = await request();
      setMessages((m) => [...m, { role: "bot", ...reply }]);
    } catch (error) {
      setMessages((m) => [...m, { role: "bot", text: error.message }]);
    }
    working.current = false;
    setBusy(false);
  }

  function send(value) {
    const message = value.trim();
    if (!message || working.current) return;
    const history = messages.map(({ role, text }) => ({ role, text }));
    setText("");
    run(message, async () => {
      const data = await chatApi(message, history);
      return { text: data.reply, jobs: data.jobs };
    });
  }

  function upload(file) {
    if (!file) return;
    run(`📎 ${file.name}`, async () => {
      if (!/\.(pdf|docx|txt)$/i.test(file.name)) {
        throw new Error("This file type cannot be read yet. Please upload a PDF, DOCX or TXT resume.");
      }
      const body = new FormData();
      body.append("file", file);
      const data = await api("resume/", { method: "POST", body });
      const skills = data.profile.skills.join(", ") || "none found";
      return { text: `Skills found: ${skills}\n\n${data.advice}`, jobs: data.jobs };
    });
  }

  useEffect(() => {
    if (first) {
      clearFirst();
      send(first);
    }
  }, [first]);

  useEffect(() => {
    end.current?.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }, [messages, busy]);

  return (
    <section className="chat card">
      <header>
        <span className="avatar">AR</span>
        <div>
          <b>AI Rojgar Advisor</b>
          <small><i /> Jobs, internships, notes and resume matching</small>
        </div>
        {messages.length > 0 && (
          <button className="newchat" disabled={busy} onClick={() => setMessages([])}>New chat</button>
        )}
      </header>
      <div className="thread">
        {messages.length === 0 && (
          <div className="empty">
            <span className="avatar big">AR</span>
            <h2>Welcome to Ai Rojgar</h2>
            <p>Ask a career question, or upload your resume to see matching jobs.</p>
            <div className="ideas">
              {IDEAS.map(([title, question]) => (
                <button key={question} onClick={() => send(question)}>
                  <b>{title}</b><span>{question}</span>
                </button>
              ))}
            </div>
          </div>
        )}
        {messages.map((m, i) => (
          <div key={i} className={`msg ${m.role}`}>
            <div className="bubble">{m.text}</div>
            {m.jobs?.length > 0 && <div className="grid">{m.jobs.map((j) => <JobCard key={j.id} job={j} />)}</div>}
          </div>
        ))}
        {busy && <div className="msg bot"><div className="bubble typing"><i /><i /><i /></div></div>}
        <div ref={end} />
      </div>
      <form onSubmit={(e) => { e.preventDefault(); send(text); }}>
        <input ref={picker} type="file" hidden
          onChange={(e) => { upload(e.target.files[0]); e.target.value = ""; }} />
        <button type="button" className="attach" disabled={busy} title="Upload file"
          aria-label="Upload file" onClick={() => picker.current.click()}>+</button>
        <input type="text" value={text} onChange={(e) => setText(e.target.value)} maxLength={1000}
          placeholder="Message AI Rojgar..." />
        <button className="btn" disabled={busy || !text.trim()}>Send</button>
      </form>
    </section>
  );
}
