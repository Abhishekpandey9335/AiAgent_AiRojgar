"""Read a resume in memory (never saved), then rank jobs with explainable reasons."""
import io
import re

from docx import Document as Docx
from pypdf import PdfReader

from . import db
from .catalog import CITIES, ROLES
from .rag import _has, find_skills, generate

MAX_BYTES = 3 * 1024 * 1024


def extract_text(upload):
    name = upload.name.lower()
    if upload.size > MAX_BYTES:
        raise ValueError("File 3 MB se chhoti honi chahiye.")
    data = io.BytesIO(upload.read())
    try:
        if name.endswith(".pdf"):
            text = "\n".join(page.extract_text() or "" for page in PdfReader(data).pages[:6])
        elif name.endswith(".docx"):
            doc = Docx(data)
            cells = [c.text for t in doc.tables for row in t.rows for c in row.cells]
            text = "\n".join([p.text for p in doc.paragraphs] + cells)
        elif name.endswith(".txt"):
            text = data.getvalue().decode("utf-8", "ignore")
        else:
            raise ValueError("Please upload a PDF, DOCX or TXT file.")
    except ValueError:
        raise
    except Exception:
        raise ValueError("File read nahi ho payi. Doosri PDF/DOCX try karo.")
    if len(text.strip()) < 50:
        raise ValueError("Resume me text nahi mila (scanned image PDF?).")
    return text[:20000]


def profile_from(text):
    low = text.lower()
    skills = find_skills(low)
    years = re.search(r"(\d+)\+?\s*years?\s+(?:of\s+)?(?:work\s+|professional\s+)?experience", low)
    roles = sorted(ROLES, key=lambda r: -(2 * len(set(ROLES[r][0]) & set(skills))
                                          + len(set(ROLES[r][1]) & set(skills)) + 3 * _has(r, low)))
    return {"skills": skills, "experience": int(years.group(1)) if years else 0,
            "roles": roles[:3], "city": next((c for c in CITIES if c != "Remote" and _has(c, low)), "")}


def match(profile, limit=5):
    have = set(profile["skills"])
    candidates = {}
    for role in profile["roles"]:
        for job in db.search(profile["skills"], role, max_min_exp=profile["experience"], limit=60):
            candidates[job["id"]] = job
    results = []
    for job in candidates.values():
        need = [s.strip() for s in job["skills"].split(",")]
        matched = [s for s in need if s in have]
        missing = [s for s in need if s not in have]
        if not matched:
            continue
        role_fit = job["title"].replace(" Intern", "") == profile["roles"][0]
        local = bool(profile["city"]) and job["city"] == profile["city"]
        score = round(70 * len(matched) / len(need) + 15 * role_fit + 10 + 5 * local)
        reasons = [f"{len(matched)}/{len(need)} skills match: {', '.join(matched)}",
                   f"Experience fit: job {job['min_exp']}+ yrs maangti hai"]
        if role_fit:
            reasons.append("Aapke skills is role se sabse zyada milte hain")
        if local:
            reasons.append(f"Resume me {job['city']} mention hai")
        results.append({**job, "score": min(score, 100), "reasons": reasons, "missing": missing})
    results.sort(key=lambda j: (-j["score"], j["posted"]))
    unique, seen = [], set()
    for job in results:
        key = (job["title"], job["company"])
        if key not in seen:
            seen.add(key)
            unique.append(job)
    return unique[:limit]


def advise(profile, jobs):
    if not jobs:
        return "Matching job nahi mili. Resume me apne technical skills clearly likho."
    best = jobs[0]
    fallback = (f"Best match: {best['title']} at {best['company']} ({best['score']}%). "
                + (f"Seekhne layak skills: {', '.join(best['missing'])}." if best["missing"] else "Saari skills match hain."))
    # Only extracted skills and job facts go to the LLM, not the resume itself.
    context = "\n".join(f"{j['title']} at {j['company']}, {j['city']}, score {j['score']}, "
                        f"reasons: {'; '.join(j['reasons'])}, missing: {', '.join(j['missing'])}" for j in jobs)
    question = (f"My skills: {', '.join(profile['skills'])}. Experience: {profile['experience']} years. "
                "Which of these jobs is best for me, why, and what should I learn next? Answer in English.")
    return generate(question, context, fallback=fallback)[0]
