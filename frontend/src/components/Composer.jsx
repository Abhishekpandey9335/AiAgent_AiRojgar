import { useRef, useState } from "react";
import AttachMenu from "./AttachMenu.jsx";
import FileChip from "./FileChip.jsx";
import Icon from "./Icons.jsx";

export default function Composer({ chat }) {
  const [text, setText] = useState("");
  const area = useRef(null);
  const ready = !chat.busy && !chat.uploading && (text.trim() || chat.files.some((f) => f.fresh));

  function submit(e) {
    e?.preventDefault();
    if (!ready) return;
    chat.send(text);
    setText("");
    area.current.style.height = "auto";
  }

  function paste(e) {
    const images = [...e.clipboardData.files].filter((f) => f.type.startsWith("image/"));
    if (images.length) {
      e.preventDefault();
      images.forEach(chat.addFile);
    }
  }

  return (
    <form className="composer" onSubmit={submit}>
      {chat.error && <p className="error" role="alert">{chat.error}</p>}
      <div className="box">
        {(chat.files.length > 0 || chat.uploading > 0) && (
          <div className="chips">
            {chat.files.map((f) => <FileChip key={f.id} file={f} onRemove={() => chat.removeFile(f.id)} />)}
            {chat.uploading > 0 && <span className="chip">Reading file…</span>}
          </div>
        )}
        <div className="line">
          <AttachMenu addFile={chat.addFile} addUrl={chat.addUrl} plugins={chat.plugins} setPlugins={chat.setPlugins} />
          <textarea ref={area} rows={1} value={text} maxLength={2000} placeholder="Message AiRojgar..."
            aria-label="Message" onPaste={paste}
            onChange={(e) => {
              setText(e.target.value);
              e.target.style.height = "auto";
              e.target.style.height = `${Math.min(e.target.scrollHeight, 160)}px`;
            }}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) submit(e);
            }} />
          <button className="round send" disabled={!ready} aria-label="Send"><Icon name="send" /></button>
        </div>
      </div>
      <small>AI can make mistakes. Job listings are demo data. Attached content is processed by the AI provider.</small>
    </form>
  );
}
