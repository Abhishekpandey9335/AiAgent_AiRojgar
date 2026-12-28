"""Hybrid retrieval: keyword (SQLite BM25, tags) + meaning (Chroma vectors)."""
import os

from jobs import db

from . import knowledge, vector_store
from .intent import has, is_small_talk, parse_query


def min_score():
    return float(os.getenv("SEMANTIC_MIN_SCORE", "0.38"))


def jobs(query, limit=5):
    f = parse_query(query)
    role, skills = f["role"], f["skills"]
    if not role:
        hits = vector_store.search("profiles", query, 10)
        if hits and hits[0][2] >= min_score() and not skills:
            role, skills = hits[0][1]["role"], hits[0][1]["skills"].split(", ")
    return db.search(skills, role, f["city"], f["job_type"], f["max_min_exp"], limit)


def notes(query, limit=3):
    """Returns [(title, text)] from the knowledge base."""
    if is_small_talk(query):
        return []
    low = query.lower()
    scored = [(sum(has(tag, low) for tag in p["tags"].split()), p) for p in knowledge.passages()]
    found = [(p["title"], p["text"]) for score, p in sorted(scored, key=lambda x: -x[0]) if score][:limit]
    for doc, meta, score in vector_store.search("knowledge", query, limit):
        if score >= min_score() and all(doc != text for _, text in found):
            found.append((meta["title"], doc))
    return found[:limit]
