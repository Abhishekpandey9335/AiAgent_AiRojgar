import { useEffect, useRef, useState } from "react";
import { useChat } from "../hooks/useChat.js";
import Composer from "./Composer.jsx";
import Icon from "./Icons.jsx";
import Interview from "./Interview.jsx";
import JobModal from "./JobModal.jsx";
import Message from "./Message.jsx";
import Sidebar from "./Sidebar.jsx";
import Welcome from "./Welcome.jsx";

const TRY = [["Best tech companies", "Which are the best tech companies for freshers?"],
  ["AI/ML jobs", "Show me AI and machine learning jobs"], ["Resume tips", "Give me resume tips"],
  ["Career roadmap", "Give me a career roadmap"]];

export default function ChatView({ username, onLogout }) {
  const chat = useChat();
  const [job, setJob] = useState(null);
  const [interview, setInterview] = useState(false);
  const [dragging, setDragging] = useState(false);
  // Open beside the chat on a computer, hidden as a drawer on a phone.
  const [sidebar, setSidebar] = useState(() => window.innerWidth > 860);
  const end = useRef(null);
  const title = chat.chats.find((c) => c.id === chat.activeId)?.title || "New chat";

  useEffect(() => {
    end.current?.scrollIntoView({ block: "nearest" });
  }, [chat.messages, chat.busy]);

  const raw = username.split(/[@._0-9]/)[0] || username;
  const first = raw[0].toUpperCase() + raw.slice(1);

  function drop(e) {
    e.preventDefault();
    setDragging(false);
    [...e.dataTransfer.files].forEach(chat.addFile);
  }

  const closeOnPhone = () => window.innerWidth <= 860 && setSidebar(false);

  return (
    <div className={`app ${sidebar ? "with-sidebar" : ""}`}>
      {sidebar && (
        <>
          <Sidebar chat={chat} username={username} onNavigate={closeOnPhone} onLogout={onLogout}
            onInterview={() => setInterview(true)} />
          <button type="button" className="shade" aria-label="Close history" onClick={() => setSidebar(false)} />
        </>
      )}
      <div className={`main ${dragging ? "dragging" : ""}`} onDrop={drop}
        onDragOver={(e) => { e.preventDefault(); if (e.dataTransfer.types.includes("Files")) setDragging(true); }}
        onDragLeave={(e) => { if (!e.currentTarget.contains(e.relatedTarget)) setDragging(false); }}>
        <header className="top">
          <button type="button" className="icon" aria-label="Show or hide history" onClick={() => setSidebar(!sidebar)}>
            <Icon name="menu" size={20} />
          </button>
          <div className="heading">
            <b>Hello {first}! 👋</b>
            <small>Welcome to Ai Rojgar. How can I help you today?</small>
            <em>{title}</em>
          </div>
          <button type="button" className="icon" aria-label="New chat" title="New chat" onClick={chat.newChat}>
            <Icon name="edit" size={19} />
          </button>
        </header>
        <main className="thread">
          <div className="column">
            {chat.loading && <p className="muted center">Loading chat…</p>}
            {!chat.loading && chat.messages.length === 0 && <Welcome />}
            {chat.messages.map((m, i) => <Message key={`${chat.activeId}-${i}`} message={m} onOpenJob={setJob} />)}
            {chat.busy && (
              <div className="msg bot">
                <span className="avatar small">AR</span>
                <div className="typing"><i /><i /><i /></div>
              </div>
            )}
            <div ref={end} />
          </div>
        </main>
        <div className="column footer">
          <Composer chat={chat} />
          <div className="try">
            <b>✨ Try asking:</b>
            {TRY.map(([label, question]) => (
              <button type="button" key={label} disabled={chat.busy} onClick={() => chat.send(question)}>{label}</button>
            ))}
          </div>
        </div>
      </div>
      {job && <JobModal job={job} onClose={() => setJob(null)} />}
      {interview && (
        <Interview onClose={() => setInterview(false)}
          onSaved={(id) => { setInterview(false); chat.refresh(); chat.open(id); }} />
      )}
    </div>
  );
}
