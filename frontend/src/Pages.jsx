import { useEffect, useState } from "react";
import { api } from "./api";
import JobCard from "./JobCard.jsx";

function useData(path) {
  const [state, setState] = useState({ data: null, error: "" });
  useEffect(() => {
    let live = true;
    setState({ data: null, error: "" });
    api(path)
      .then((data) => live && setState({ data, error: "" }))
      .catch((e) => live && setState({ data: null, error: e.message }));
    return () => { live = false; };
  }, [path]);
  return state;
}

export function Jobs({ type, initial }) {
  const [input, setInput] = useState(initial);
  const [q, setQ] = useState(initial);
  const [page, setPage] = useState(1);
  const { data, error } = useData(`jobs/?type=${type}&page=${page}&q=${encodeURIComponent(q)}`);
  return (
    <section>
      <h2>{type === "Internship" ? "Internships" : "Private Jobs"}</h2>
      <form className="search" onSubmit={(e) => { e.preventDefault(); setPage(1); setQ(input); }}>
        <input value={input} onChange={(e) => setInput(e.target.value)} placeholder="e.g. Java Developer Pune, or company name" />
        <button className="btn">Search</button>
      </form>
      {error && <p className="error">{error}</p>}
      {!data && !error && <p>Loading…</p>}
      {data?.jobs.length === 0 && <p>Koi job nahi mili. Search badal kar dekho.</p>}
      <div className="grid">{data?.jobs.map((j) => <JobCard key={j.id} job={j} />)}</div>
      <div className="pager">
        <button disabled={page === 1} onClick={() => setPage(page - 1)}>Previous</button>
        <span>Page {page}</span>
        <button disabled={!data?.has_more} onClick={() => setPage(page + 1)}>Next</button>
      </div>
    </section>
  );
}

export function Companies({ search }) {
  const { data, error } = useData("companies/");
  return (
    <section>
      <h2>Top Companies</h2>
      {error && <p className="error">{error}</p>}
      <div className="grid">
        {data?.map((c) => (
          <button key={c.company} className="card company" onClick={() => search(c.company.replace(" (Demo)", ""))}>
            <b>{c.company}</b><span className="muted">{c.openings} openings</span>
          </button>
        ))}
      </div>
    </section>
  );
}

export function Notes() {
  const { data, error } = useData("notes/");
  return (
    <section>
      <h2>Strategies and Notes</h2>
      {error && <p className="error">{error}</p>}
      <div className="grid">
        {data?.map((n) => <article key={n.title} className="card"><h3>{n.title}</h3><p>{n.body}</p></article>)}
      </div>
    </section>
  );
}

export function Resume() {
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function upload(file) {
    if (!file) return;
    setBusy(true);
    setError("");
    setResult(null);
    const body = new FormData();
    body.append("file", file);
    try {
      setResult(await api("resume/", { method: "POST", body }));
    } catch (e) {
      setError(e.message);
    }
    setBusy(false);
  }

  return (
    <section>
      <h2>Resume Checker and Job Match</h2>
      <label className="card drop">
        <b>{busy ? "Resume padh raha hoon…" : "PDF ya DOCX choose karo (max 3 MB)"}</b>
        <span className="muted">File save nahi hoti. AI ko sirf skills aur experience bheje jaate hain.</span>
        <input type="file" accept=".pdf,.docx" disabled={busy}
          onChange={(e) => { upload(e.target.files[0]); e.target.value = ""; }} />
      </label>
      {error && <p className="error">{error}</p>}
      {result && (
        <>
          <div className="card">
            <h3>Aapki profile</h3>
            <p><b>Skills:</b> {result.profile.skills.join(", ") || "none found"}</p>
            <p><b>Experience:</b> {result.profile.experience} years (resume se andaza)</p>
            <p className="pre">{result.advice}</p>
          </div>
          <div className="grid">{result.jobs.map((j) => <JobCard key={j.id} job={j} />)}</div>
        </>
      )}
    </section>
  );
}
