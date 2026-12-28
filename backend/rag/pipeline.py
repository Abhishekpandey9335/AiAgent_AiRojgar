"""Retrieval and generation: question -> retrieve context -> prompt -> LLM -> answer."""
import logging
import re

from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.output_parsers import StrOutputParser

from . import llm, resume, retrievers, uploads
from .intent import is_small_talk, parse_query, wants_jobs
from .prompts import ANSWER

log = logging.getLogger(__name__)
ABOUT_ME = r"\b(my resume|my cv|my profile|for me|mere|meri|suits? me|best job|match)\b"


def redact(text):
    """Keep emails and phone numbers out of what is sent to the LLM."""
    text = re.sub(r"[\w.+-]+@[\w-]+\.[\w.]+", "[email]", text)
    return re.sub(r"(?<!\d)(\+?91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?!\d)", "[phone]", text)


def generate(question, context, history, fallback):
    model = llm.chat_model()
    if model is None:
        return fallback, False
    messages = [(HumanMessage if h.get("role") == "user" else AIMessage)(content=str(h.get("text", ""))[:1500])
                for h in history[-8:] if isinstance(h, dict)]
    try:
        chain = ANSWER | model | StrOutputParser()
        text = llm.clean(chain.invoke({"context": context or "(none)", "history": messages, "question": question}))
        return (text, True) if text else (fallback, False)
    except Exception:
        log.exception("Groq call failed")
        return fallback, False


def answer(question, history=(), session_id="", file_ids=(), new_ids=(), plugins=None):
    plugins = plugins or {}
    history = [h for h in history if isinstance(h, dict)]
    selected = uploads.files(session_id, file_ids) if file_ids else []
    missing = len(file_ids) - len(selected)
    previous = next((str(h.get("text", "")) for h in reversed(history) if h.get("role") == "user"), "")
    had_jobs = any(h.get("jobs") for h in history[-2:])
    resumes = [f for f in selected if f["resume"]]
    new_resume = [f for f in resumes if f["id"] in new_ids]

    jobs = []
    if plugins.get("jobs", True):
        asked = wants_jobs(question, had_jobs) if question else False
        if (new_resume and (not question or asked)) or (resumes and re.search(ABOUT_ME, question.lower()) and asked):
            chosen = (new_resume or resumes)[-1]
            f = parse_query(question)
            jobs = resume.match(resume.profile_from(chosen["text"]), f["city"], f["job_type"])
        elif asked:
            now, before = parse_query(question), parse_query(previous)
            search = question
            if (now["city"] or now["job_type"]) and not (now["role"] or now["skills"]):
                search = f"{question} {before['role']} {' '.join(before['skills'])}"
            jobs = retrievers.jobs(search)

    asked_text = question or "Briefly explain what these files contain and how you can help with them."
    chunks = uploads.retrieve(session_id, selected, asked_text) if selected else []
    notes = retrievers.notes(question) if question and not jobs and plugins.get("knowledge", True) else []

    parts = [f"[File: {name}]\n{text}" for name, text in chunks]
    parts += [f"[Note: {title}]\n{text}" for title, text in notes]
    if jobs:
        parts.append("JOBS:\n" + "\n".join(
            f"{j['title']} at {j['company']}, {j['city']}, {j['type']}, {j['min_exp']}-{j['max_exp']} yrs, "
            f"{j['salary']}, skills {j['skills']}"
            + (f", match {j['score']}%, why: {'; '.join(j['reasons'])}, to learn: {', '.join(j['missing'])}"
               if "score" in j else "") for j in jobs))
        if jobs[0].get("score") is not None:
            asked_text += " Say which job fits me best, why, and what to learn next."

    if jobs:
        fallback = f"I found {len(jobs)} matching jobs. Click a card to see details and apply."
    elif chunks:
        fallback = "I have read your file. Add GROQ_API_KEY in backend/.env to get answers about it."
    elif notes:
        fallback = "\n\n".join(text for _, text in notes)
    elif is_small_talk(question):
        fallback = "Hello! I am the AiRojgar AI Advisor. Ask me anything about your career."
    else:
        fallback = "Ask me about careers or interview preparation, or say for example: Java fresher jobs in Pune."

    reply, used_llm = generate(asked_text, redact("\n\n".join(parts)), history, fallback)
    if missing:
        reply = "Some attached files have expired. Please upload them again.\n\n" + reply
    sources = list(dict.fromkeys([name for name, _ in chunks] + [title for title, _ in notes]))
    return {"reply": reply, "jobs": jobs, "sources": sources, "llm": used_llm}
