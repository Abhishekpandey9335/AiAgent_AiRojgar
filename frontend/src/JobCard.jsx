export default function JobCard({ job }) {
  return (
    <article className="card job">
      <div className="row">
        <h3>{job.title}</h3>
        {job.score != null && <span className="score">{job.score}% match</span>}
      </div>
      <p className="muted">{job.company} · {job.city} · {job.type}</p>
      <p>{job.salary} · {job.min_exp}-{job.max_exp} yrs</p>
      <div className="chips">
        {job.skills.split(",").map((s) => <span key={s}>{s.trim()}</span>)}
      </div>
      {job.reasons && <ul>{job.reasons.map((r) => <li key={r}>{r}</li>)}</ul>}
      {job.missing?.length > 0 && <p className="muted">Seekho: {job.missing.join(", ")}</p>}
      <a className="btn small" href={job.apply_url} target="_blank" rel="noreferrer">Apply →</a>
    </article>
  );
}
