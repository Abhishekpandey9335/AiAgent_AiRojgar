export default function JobCard({ job, onOpen }) {
  return (
    <button type="button" className="job" onClick={() => onOpen(job)}>
      <span className="row">
        <b>{job.title}</b>
        {job.score != null && <span className="score">{job.score}% match</span>}
      </span>
      <span className="muted">{job.company} · {job.city}</span>
      <span>{job.salary} · {job.type}</span>
      <span className="view">View and apply →</span>
    </button>
  );
}
