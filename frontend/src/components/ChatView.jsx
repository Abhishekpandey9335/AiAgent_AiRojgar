import { useEffect, useRef, useState } from "react";
import { useChat } from "../hooks/useChat.js";
import Composer from "./Composer.jsx";
import Icon from "./Icons.jsx";
import JobModal from "./JobModal.jsx";
import Message from "./Message.jsx";
import Sidebar from "./Sidebar.jsx";
import Welcome from "./Welcome.jsx";

export default function ChatView({ username, onLogout }) {
  const chat = useChat();
  const [job, setJob] = useState(null);
  const [dragging, setDragging] = useState(false);
  // Open beside the chat on a computer, hidden as a drawer on a phone.
  const [sidebar, setSidebar] = useState(() => window.innerWidth > 860);
  const end = useRef(null);
  const title = chat.chats.find((c) => c.id === chat.activeId)?.title || "New chat";

  useEffect(() => {
    end.current?.scrollIntoView({ block: "nearest" });
  }, [chat.messages, chat.busy]);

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
          <Sidebar chat={chat} username={username} onNavigate={closeOnPhone} onLogout={onLogout} />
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
            <b>{title}</b>
            <small>AiRojgar AI Advisor</small>
          </div>
          <button type="button" className="icon" aria-label="New chat" title="New chat" onClick={chat.newChat}>
            <Icon name="edit" size={19} />
          </button>
        </header>
        <main className="thread">
          <div className="column">
            {chat.loading && <p className="muted center">Loading chat…</p>}
            {!chat.loading && chat.messages.length === 0 && <Welcome name={username} onPick={chat.send} />}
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
        <div className="column footer"><Composer chat={chat} /></div>
      </div>
      {job && <JobModal job={job} onClose={() => setJob(null)} />}
    </div>
  );
}
