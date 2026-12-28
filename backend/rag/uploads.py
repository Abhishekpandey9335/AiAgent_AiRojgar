"""Per-chat files: chunk -> embed -> in-memory Chroma. Nothing is written to disk."""
import logging
import re
import threading
import time
import uuid

from . import embeddings, vector_store
from .ingestion.chunker import split
from .intent import find_skills, has

log = logging.getLogger(__name__)
TTL, MAX_SESSIONS, MAX_FILES, MAX_CHUNKS = 2 * 60 * 60, 100, 5, 60
_sessions, _lock = {}, threading.RLock()


def clear(session_id):
    with _lock:
        if _sessions.pop(session_id, None):
            vector_store.delete("uploads", {"session": session_id})


def _cleanup():
    for sid, session in list(_sessions.items()):
        if time.time() - session["used"] > TTL:
            clear(sid)
    while len(_sessions) >= MAX_SESSIONS:
        clear(min(_sessions, key=lambda s: _sessions[s]["used"]))


def looks_like_resume(text):
    low = text.lower()
    sections = sum(word in low for word in ("education", "experience", "skills", "projects", "resume", "b.tech"))
    return sections >= 2 and len(find_skills(low)) >= 2


def add(session_id, name, text, kind):
    chunks = split(text)[:MAX_CHUNKS]
    file_id = uuid.uuid4().hex
    with _lock:
        _cleanup()
        session = _sessions.setdefault(session_id, {"used": time.time(), "files": {}})
        if len(session["files"]) >= MAX_FILES:
            raise ValueError(f"You can attach up to {MAX_FILES} files in one chat. Start a new chat.")
        session["used"] = time.time()
        session["files"][file_id] = {"name": name, "kind": kind, "chunks": chunks,
                                     "text": text[:20000], "resume": looks_like_resume(text)}
        if embeddings.enabled():
            try:
                vector_store.add("uploads", [f"{file_id}-{i}" for i in range(len(chunks))], chunks,
                                 [{"session": session_id, "file": file_id, "name": name}] * len(chunks))
            except Exception:
                log.exception("Embedding failed, this file will use keyword search")
    return {"id": file_id, "name": name, "kind": kind, "chunks": len(chunks),
            "is_resume": session["files"][file_id]["resume"]}


def files(session_id, ids):
    with _lock:
        session = _sessions.get(session_id)
        if not session:
            return []
        session["used"] = time.time()
        return [{"id": i, **session["files"][i]} for i in ids if i in session["files"]]


def retrieve(session_id, selected, question, k=5):
    """Most relevant chunks as [(file name, text)]."""
    everything = [(f["name"], chunk) for f in selected for chunk in f["chunks"]]
    if len(everything) <= k or re.search(r"\b(summari[sz]e|summary|overview|review)\b", question.lower()):
        return everything[:8]
    ids = [f["id"] for f in selected]
    hits = vector_store.search("uploads", question, k, persistent=False,
                               where={"$and": [{"session": session_id}, {"file": {"$in": ids}}]})
    if hits:
        return [(meta["name"], doc) for doc, meta, _ in hits]
    words = set(re.findall(r"\w{3,}", question.lower()))
    return sorted(everything, key=lambda item: -sum(has(w, item[1].lower()) for w in words))[:k]
