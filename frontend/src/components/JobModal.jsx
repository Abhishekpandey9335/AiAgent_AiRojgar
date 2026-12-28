import { useEffect, useRef } from "react";

export default function JobModal({ job, onClose }) {
  const dialog = useRef(null);
  useEffect(() => { dialog.current.showModal(); }, []);
  const demo = job.apply_url.includes("example.com");

  return (
    <dialog ref={dialog} onClose={onClose} onClick={(e) => e.target === dialog.current && onClose()}>
      <div className="sheet">
        <h2>{job.title}</h2>
        <p className="muted">{job.company} · {job.city} · {job.type}</p>
        <p><b>{job.salary}</b> · {job.min_exp}-{job.max_exp} yrs · Posted {job.posted}</p>
        <p>{job.description}</p>
        <div className="skills">{job.skills.split(",").map((s) => <span key={s}>{s.trim()}</span>)}</div>
        {job.reasons && (
          <>
            <h3>Why it fits you</h3>
            <ul>{job.reasons.map((r) => <li key={r}>{r}</li>)}</ul>
          </>
        )}
        {job.missing?.length > 0 && <p className="muted">To learn: {job.missing.join(", ")}</p>}
        {demo && <p className="note">This is a demo listing, so the apply link is not a real application page.</p>}
        <div className="actions">
          <a className="btn" href={job.apply_url} target="_blank" rel="noreferrer">Apply now</a>
          <button type="button" onClick={onClose}>Close</button>
        </div>
      </div>
    </dialog>
  );
}
