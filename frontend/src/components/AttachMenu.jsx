import { useEffect, useRef, useState } from "react";
import { captureScreen, canCapture } from "../services/images";
import Icon from "./Icons.jsx";

const DOCUMENTS = ".pdf,.docx,.txt,.md,.csv";
const IMAGES = "image/png,image/jpeg,image/webp";

export default function AttachMenu({ addFile, addUrl, plugins, setPlugins }) {
  const [open, setOpen] = useState(false);
  const [linking, setLinking] = useState(false);
  const [url, setUrl] = useState("");
  const box = useRef(null);
  const picker = useRef(null);

  useEffect(() => {
    if (!open) return undefined;
    const close = (e) => {
      if (e.key === "Escape" || (e.type === "pointerdown" && !box.current.contains(e.target))) setOpen(false);
    };
    document.addEventListener("pointerdown", close);
    document.addEventListener("keydown", close);
    return () => {
      document.removeEventListener("pointerdown", close);
      document.removeEventListener("keydown", close);
    };
  }, [open]);

  function pick(accept) {
    setOpen(false);
    picker.current.accept = accept;
    picker.current.click();
  }

  async function screenshot() {
    setOpen(false);
    try {
      addFile(await captureScreen());
    } catch {
      /* the user cancelled the screen picker */
    }
  }

  function submitLink() {
    if (!url.trim()) return;
    addUrl(/^https?:\/\//i.test(url.trim()) ? url.trim() : `https://${url.trim()}`);
    setUrl("");
    setLinking(false);
    setOpen(false);
  }

  const toggle = (key) => setPlugins((p) => ({ ...p, [key]: !p[key] }));

  return (
    <div className="attach" ref={box}>
      <input ref={picker} type="file" multiple hidden
        onChange={(e) => { [...e.target.files].forEach(addFile); e.target.value = ""; }} />
      <button type="button" className="round" aria-label="Add files and plugins" aria-expanded={open}
        onClick={() => { setOpen(!open); setLinking(false); }}>
        <Icon name="plus" size={20} />
      </button>
      {open && (
        <div className="menu">
          <p>Add to chat</p>
          <button type="button" onClick={() => pick("")}><Icon name="file" />Upload file</button>
          <button type="button" onClick={() => pick(DOCUMENTS)}><Icon name="file" />Document (PDF, DOCX, TXT)</button>
          <button type="button" onClick={() => pick(IMAGES)}><Icon name="image" />Image or screenshot file</button>
          {canCapture() && <button type="button" onClick={screenshot}><Icon name="screen" />Take a screenshot</button>}
          <button type="button" onClick={() => setLinking(!linking)}><Icon name="link" />Website link</button>
          {linking && (
            <div className="linkbox">
              <input autoFocus value={url} placeholder="https://..." onChange={(e) => setUrl(e.target.value)}
                onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); submitLink(); } }} />
              <button type="button" onClick={submitLink}>Add</button>
            </div>
          )}
          <p>Plugins</p>
          {[["jobs", "briefcase", "Job search"], ["knowledge", "book", "Knowledge base"]].map(([key, icon, label]) => (
            <button type="button" key={key} role="switch" aria-checked={plugins[key]} onClick={() => toggle(key)}>
              <Icon name={icon} />{label}<span className={`switch ${plugins[key] ? "on" : ""}`} />
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
