"""Indexing pipeline for your own data: data/knowledge/ (notes, PDFs, DOCX, text) and job profiles."""
import json
from functools import lru_cache

from django.conf import settings

from jobs import db

from . import vector_store
from .ingestion.chunker import split
from .ingestion.loaders import TEXT_TYPES, load_bytes

ABOUT = {
    "Java Developer": "server side programming in Java, enterprise applications",
    "Full Stack Developer": "builds both the website screens and the server",
    "Backend Developer": "server side development, APIs, databases",
    "Frontend Developer": "designs and builds website screens, user interface",
    "Python Developer": "writes server applications and automation in Python",
    "AI/ML Engineer": "artificial intelligence, models that learn from data",
    "GenAI Engineer": "chatbots and agents with large language models, generative AI",
    "Data Analyst": "studies business data, makes reports, charts and dashboards",
    "Data Scientist": "uses statistics and models to make predictions from data",
    "DevOps Engineer": "cloud servers, deployment pipelines and infrastructure automation",
    "QA Engineer": "tests software and finds bugs, quality assurance",
    "Android Developer": "builds mobile phone apps for Android",
}


def folder():
    return settings.BASE_DIR / "data" / "knowledge"


@lru_cache(maxsize=1)
def passages():
    """[{title, tags, text}] from notes.json and every document in data/knowledge."""
    result = []
    for path in sorted(folder().rglob("*")):
        if path.name == "notes.json":
            result += [{"title": n["title"], "tags": n["tags"], "text": f"{n['title']}: {n['body']}"}
                       for n in json.loads(path.read_text(encoding="utf-8"))]
        elif path.suffix.lower() in (".pdf", ".docx", *TEXT_TYPES):
            text = load_bytes(path.name, path.read_bytes())[0]
            result += [{"title": path.stem, "tags": path.stem.replace("-", " ").replace("_", " ").lower(),
                        "text": chunk} for chunk in split(text)]
    return result


def build():
    """Embed everything into Chroma. Returns (job profile count, passage count)."""
    profiles = {}
    for row in db.query("SELECT DISTINCT title, skills FROM job"):
        role = row["title"].removesuffix(" Intern")
        skills = ", ".join(sorted(s.strip() for s in row["skills"].split(",") if s.strip()))
        profiles[(role, skills)] = f"{role}: {ABOUT.get(role, role)}. Skills: {skills}."
    keys = sorted(profiles)
    vector_store.replace("profiles", [str(i) for i in range(len(keys))], [profiles[k] for k in keys],
                         [{"role": role, "skills": skills} for role, skills in keys])
    passages.cache_clear()
    docs = passages()
    vector_store.replace("knowledge", [str(i) for i in range(len(docs))], [d["text"] for d in docs],
                         [{"title": d["title"]} for d in docs])
    return len(keys), len(docs)
