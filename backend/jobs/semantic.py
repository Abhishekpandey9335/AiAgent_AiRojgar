"""Semantic search: FastEmbed (local, free) + Chroma (embedded vector DB).

Only unique job profiles (role + skills) and notes are embedded, not all 100k rows,
so indexing is fast and the index stays small. SQLite then finds the actual jobs.
If anything here fails, the app falls back to keyword search.
"""
import logging
import os
from functools import lru_cache

from django.conf import settings

log = logging.getLogger(__name__)

MODEL = os.getenv("EMBED_MODEL", "sentence-transformers/all-MiniLM-L6-v2")

# Plain-language descriptions help queries like "server side developer" find the right role.
ABOUT = {
    "Java Developer": "builds server side and enterprise applications in Java",
    "Full Stack Developer": "builds both the user interface and the server of web applications",
    "Backend Developer": "server side programming, APIs, databases and business logic",
    "Frontend Developer": "designs web pages, user interfaces and website screens",
    "Python Developer": "writes Python programs, web services and automation scripts",
    "AI/ML Engineer": "trains artificial intelligence and machine learning models",
    "GenAI Engineer": "builds chatbots and generative AI apps with large language models",
    "Data Analyst": "analyses business data, makes reports, charts and dashboards",
    "Data Scientist": "uses statistics and models to make predictions from data",
    "DevOps Engineer": "cloud servers, deployment pipelines and infrastructure automation",
    "QA Engineer": "tests software and finds bugs, quality assurance",
    "Android Developer": "builds mobile phone apps for Android",
}


def enabled():
    return os.getenv("VECTOR_SEARCH", "on").lower() != "off"


def index_dir():
    return str(settings.BASE_DIR / "chroma_db")


@lru_cache(maxsize=1)
def _model():
    from fastembed import TextEmbedding
    return TextEmbedding(MODEL, cache_dir=str(settings.BASE_DIR / "models"), threads=1)


def embed(texts):
    return [vector.tolist() for vector in _model().embed(list(texts), batch_size=32)]


@lru_cache(maxsize=1)
def _client():
    import chromadb
    from chromadb.config import Settings
    return chromadb.PersistentClient(path=index_dir(), settings=Settings(anonymized_telemetry=False))


def _replace(name, ids, texts, metadatas):
    client = _client()
    if name in [c.name for c in client.list_collections()]:
        client.delete_collection(name)
    collection = client.create_collection(name, metadata={"hnsw:space": "cosine"}, embedding_function=None)
    for start in range(0, len(ids), 500):
        end = start + 500
        collection.add(ids=ids[start:end], documents=texts[start:end],
                       metadatas=metadatas[start:end], embeddings=embed(texts[start:end]))


def build(job_rows, notes):
    """job_rows: dicts with title and skills. Returns (profile count, note count)."""
    profiles = {}
    for row in job_rows:
        role = row["title"].removesuffix(" Intern")
        skills = ", ".join(sorted(s.strip() for s in row["skills"].split(",") if s.strip()))
        profiles[(role, skills)] = f"{role}: {ABOUT.get(role, role)}. Skills: {skills}."
    keys = sorted(profiles)
    _replace("profiles", [str(i) for i in range(len(keys))], [profiles[k] for k in keys],
             [{"role": role, "skills": skills} for role, skills in keys])
    _replace("notes", [str(i) for i in range(len(notes))],
             [f"{n['title']}. {n['tags']}. {n['body']}" for n in notes],
             [{"index": i} for i in range(len(notes))])
    return len(keys), len(notes)


def search(name, query, k=3):
    """Returns [(metadata, similarity 0..1)], best first. Empty list if unavailable."""
    if not enabled() or not os.path.isdir(index_dir()):
        return []
    try:
        result = _client().get_collection(name, embedding_function=None).query(
            query_embeddings=embed([query]), n_results=k, include=["metadatas", "distances"])
        return [(meta, 1 - distance) for meta, distance in zip(result["metadatas"][0], result["distances"][0])]
    except Exception:
        log.exception("Semantic search failed, using keyword search only")
        return []
