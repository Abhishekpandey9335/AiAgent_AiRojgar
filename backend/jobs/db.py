"""Plain SQLite + FTS5 (BM25 search). Light enough for a 512 MB free server."""
import sqlite3

from django.conf import settings

COLUMNS = ["title", "company", "city", "type", "min_exp", "max_exp", "salary",
           "skills", "description", "apply_url", "posted"]


def db_path():
    return str(settings.DATABASES["default"]["NAME"])


def rebuild(rows):
    """Replace all jobs with `rows` (tuples in COLUMNS order). Returns the count."""
    con = sqlite3.connect(db_path())
    with con:
        con.executescript("""
            DROP TABLE IF EXISTS job; DROP TABLE IF EXISTS job_fts;
            CREATE TABLE job (id INTEGER PRIMARY KEY, title TEXT, company TEXT, city TEXT, type TEXT,
                min_exp INTEGER, max_exp INTEGER, salary TEXT, skills TEXT, description TEXT,
                apply_url TEXT, posted TEXT);
            CREATE VIRTUAL TABLE job_fts USING fts5(title, skills, company, content='job', content_rowid='id');
        """)
        con.executemany(f"INSERT INTO job ({','.join(COLUMNS)}) VALUES ({','.join('?' * len(COLUMNS))})", rows)
        con.execute("INSERT INTO job_fts(job_fts) VALUES('rebuild')")
        con.executescript("CREATE INDEX i_type ON job(type, city); CREATE INDEX i_company ON job(company);")
    total = con.execute("SELECT COUNT(*) FROM job").fetchone()[0]
    con.close()
    return total


def query(sql, params=()):
    con = sqlite3.connect(db_path())
    con.row_factory = sqlite3.Row
    try:
        return [dict(r) for r in con.execute(sql, params)]
    finally:
        con.close()


def _quote(term):
    return '"' + term.replace('"', " ") + '"'


def search(terms=(), title="", city="", job_type="", max_min_exp=None, limit=10, offset=0):
    """BM25-ranked when there are terms, otherwise newest first."""
    where, params = [], []
    match = []
    if title:
        match.append("title : " + _quote(title))
    if terms:
        match.append("(" + " OR ".join(_quote(t) for t in terms) + ")")
    if match:
        source, order = "job_fts JOIN job ON job.id = job_fts.rowid", "bm25(job_fts), job.posted DESC"
        where.append("job_fts MATCH ?")
        params.append(" AND ".join(match))
    else:
        source, order = "job", "job.posted DESC, job.id DESC"
    if city:
        where.append("job.city = ?")
        params.append(city)
    if job_type:
        where.append("job.type = ?")
        params.append(job_type)
    if max_min_exp is not None:
        where.append("job.min_exp <= ?")
        params.append(max_min_exp)
    clause = ("WHERE " + " AND ".join(where)) if where else ""
    return query(f"SELECT job.* FROM {source} {clause} ORDER BY {order} LIMIT ? OFFSET ?",
                 params + [limit, offset])
