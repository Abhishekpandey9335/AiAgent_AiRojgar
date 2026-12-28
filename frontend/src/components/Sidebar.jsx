import { useState } from "react";
import Icon from "./Icons.jsx";

function groupByDate(chats) {
  const today = new Date().setHours(0, 0, 0, 0);
  const day = 24 * 60 * 60 * 1000;
  const groups = [["Today", today], ["Yesterday", today - day], ["Previous 7 days", today - 7 * day], ["Older", 0]]
    .map(([label, from]) => ({ label, from, items: [] }));
  for (const chat of chats) groups.find((g) => new Date(chat.updated) >= g.from).items.push(chat);
  return groups.filter((g) => g.items.length);
}

export default function Sidebar({ chat, username, onNavigate, onLogout }) {
  const [search, setSearch] = useState("");
  const [editing, setEditing] = useState(null);
  const [title, setTitle] = useState("");
  const shown = chat.chats.filter((c) => c.title.toLowerCase().includes(search.trim().toLowerCase()));

  function save(e) {
    e.preventDefault();
    if (title.trim()) chat.rename(editing, title.trim());
    setEditing(null);
  }

  return (
    <aside className="sidebar">
      <div className="brand"><span className="avatar">AR</span><b>AiRojgar</b></div>
      <button type="button" className="new" onClick={() => { chat.newChat(); onNavigate(); }}>
        <Icon name="plus" />New chat
      </button>
      <label className="search">
        <Icon name="search" size={16} />
        <input value={search} placeholder="Search chats" aria-label="Search chats" onChange={(e) => setSearch(e.target.value)} />
      </label>
      <nav aria-label="Chat history">
        {shown.length === 0 && <p className="empty">{search ? "No matching chats." : "Your chats will appear here."}</p>}
        {groupByDate(shown).map((group) => (
          <section key={group.label}>
            <h2>{group.label}</h2>
            {group.items.map((c) => (
              <div key={c.id} className={`item ${c.id === chat.activeId ? "active" : ""}`}>
                {editing === c.id ? (
                  <form onSubmit={save}>
                    <input autoFocus value={title} maxLength={80} aria-label="Chat name" onBlur={save}
                      onChange={(e) => setTitle(e.target.value)}
                      onKeyDown={(e) => e.key === "Escape" && setEditing(null)} />
                  </form>
                ) : (
                  <>
                    <button type="button" className="title" title={c.title}
                      onClick={() => { chat.open(c.id); onNavigate(); }}>{c.title}</button>
                    <button type="button" className="tool" aria-label={`Rename ${c.title}`}
                      onClick={() => { setEditing(c.id); setTitle(c.title); }}><Icon name="edit" size={15} /></button>
                    <button type="button" className="tool" aria-label={`Delete ${c.title}`}
                      onClick={() => window.confirm(`Delete "${c.title}"?`) && chat.remove(c.id)}>
                      <Icon name="trash" size={15} />
                    </button>
                  </>
                )}
              </div>
            ))}
          </section>
        ))}
      </nav>
      <div className="account">
        <span className="initial">{username[0]?.toUpperCase()}</span>
        <b>{username}</b>
        <button type="button" className="tool" aria-label="Log out" title="Log out" onClick={onLogout}>
          <Icon name="logout" />
        </button>
      </div>
    </aside>
  );
}
