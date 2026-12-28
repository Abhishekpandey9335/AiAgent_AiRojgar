"""Understand the question: filters, and whether the user is really asking for vacancies."""
import re

from jobs.catalog import CITIES, ROLES, SKILL_ALIASES, SKILLS

SMALL_TALK = r"^\W*(hi+|hello|hey|namaste|thanks?|thank you|ok(ay)?|bye|how are you|kaise ho)\b[\w\s]{0,12}\W*$"
JOB_WORDS = r"\b(jobs?|vacanc\w*|openings?|hiring|naukri|internships?|bharti|recruitment)\b"
SEEKING = (r"\b(looking for|searching for|want(ed)? to work|i want .*\b(work|role|position)|"
           r"work as|need .*\b(work|role))\b")
SHOW = r"\b(find|show|give|suggest|list|search|recommend|any|available|chahiye|dikhao|dikha|batao|bata|do)\b"
ADVICE = (r"\b(how (to|do|can|should)|what (is|are|does)|why|difference|explain|tips|notes?|roadmap|prepar\w*|"
          r"interview|salary of|skills? (needed|required)|kaise|kya hota|meaning|review|summari[sz]e)\b")


def has(phrase, text):
    return re.search(rf"(?<![a-z0-9+]){re.escape(phrase.lower())}(?![a-z0-9+])", text) is not None


def find_skills(text):
    text = text.lower()
    return [s for s in SKILLS if any(has(a, text) for a in SKILL_ALIASES.get(s, [s]))]


def parse_query(text):
    low = text.lower()
    role = next((r for r in ROLES if has(r, low)), "")
    city = next((c for c in CITIES if has(c, low)), "")
    if not city:
        aliases = {"bangalore": "Bengaluru", "gurgaon": "Gurugram", "work from home": "Remote"}
        city = next((full for alias, full in aliases.items() if alias in low), "")
    job_type = "Internship" if re.search(r"\bintern(ship)?s?\b", low) else ""
    exp = re.search(r"(\d+)\s*\+?\s*(?:years?|yrs?|saal)", low)
    max_min_exp = int(exp.group(1)) if exp else (0 if re.search(r"\bfreshers?\b", low) else None)
    return {"role": role, "city": city, "job_type": job_type,
            "skills": find_skills(low), "max_min_exp": max_min_exp}


def is_small_talk(text):
    return re.search(SMALL_TALK, text.lower()) is not None


def wants_jobs(text, had_jobs_before=False):
    """True only when the user asks to see vacancies. Everything else is normal chat."""
    low = text.lower()
    if is_small_talk(low):
        return False
    f = parse_query(low)
    advice = re.search(ADVICE, low)
    if re.search(JOB_WORDS, low):
        return not advice or re.search(r"\b(find|show|list|search|suggest|recommend|dikhao)\b", low) is not None
    if advice:
        return False
    if re.search(SEEKING, low):
        return True
    if (f["role"] or f["skills"]) and (f["city"] or f["max_min_exp"] is not None or re.search(SHOW, low)):
        return True
    # Follow-up such as "Pune me?" or "for freshers?" after job results.
    return had_jobs_before and len(low.split()) <= 6 and bool(
        f["city"] or f["job_type"] or f["role"] or f["max_min_exp"] is not None)
