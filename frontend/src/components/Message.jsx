import { useState } from "react";
import FileChip from "./FileChip.jsx";
import Icon from "./Icons.jsx";
import JobCard from "./JobCard.jsx";
import Markdown from "./Markdown.jsx";

export default function Message({ message, onOpenJob }) {
  const { role, text, files, jobs, sources, failed } = message;
  const [copied, setCopied] = useState(false);

  async function copy() {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch { /* clipboard blocked */ }
  }

  if (role === "user") {
    return (
      <div className="msg user">
        {files?.length > 0 && <div className="chips">{files.map((f) => <FileChip key={f.id} file={f} />)}</div>}
        {text && <div className="bubble">{text}</div>}
      </div>
    );
  }
  return (
    <div className="msg bot">
      <span className="avatar small">AR</span>
      <div className="content">
        <div className={`answer ${failed ? "failed" : ""}`}><Markdown text={text} /></div>
        {jobs?.length > 0 && <div className="jobs">{jobs.map((j) => <JobCard key={j.id} job={j} onOpen={onOpenJob} />)}</div>}
        <div className="meta">
          {!failed && (
            <button type="button" onClick={copy} aria-label="Copy answer" title="Copy">
              <Icon name={copied ? "check" : "copy"} size={15} />
            </button>
          )}
          {sources?.length > 0 && <span>Sources: {sources.join(", ")}</span>}
        </div>
      </div>
    </div>
  );
}
