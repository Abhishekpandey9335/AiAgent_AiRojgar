"""Rank jobs against a resume, with explainable reasons."""
import re

from jobs import db
from jobs.catalog import CITIES, ROLES

from .intent import find_skills, has


def profile_from(text):
    low = text.lower()
    skills = find_skills(low)
    years = re.search(r"(\d+)\+?\s*years?\s+(?:of\s+)?(?:work\s+|professional\s+)?experience", low)
    roles = sorted(ROLES, key=lambda r: -(2 * len(set(ROLES[r][0]) & set(skills))
                                          + len(set(ROLES[r][1]) & set(skills)) + 3 * has(r, low)))
    return {"skills": skills, "experience": int(years.group(1)) if years else 0,
            "roles": roles[:3], "city": next((c for c in CITIES if c != "Remote" and has(c, low)), "")}


def match(profile, city="", job_type="", limit=5):
    have = set(profile["skills"])
    candidates = {}
    for role in profile["roles"]:
        for job in db.search(profile["skills"], role, city, job_type, profile["experience"], limit=60):
            candidates[job["id"]] = job
    results = []
    for job in candidates.values():
        need = [s.strip() for s in job["skills"].split(",")]
        matched = [s for s in need if s in have]
        if not matched:
            continue
        role_fit = job["title"].replace(" Intern", "") == profile["roles"][0]
        local = bool(profile["city"]) and job["city"] == profile["city"]
        reasons = [f"{len(matched)}/{len(need)} skills match: {', '.join(matched)}",
                   f"Experience fit: asks for {job['min_exp']}+ years"]
        if role_fit:
            reasons.append("Closest role to your skills")
        if local:
            reasons.append(f"{job['city']} is mentioned in your resume")
        score = round(70 * len(matched) / len(need) + 15 * role_fit + 10 + 5 * local)
        results.append({**job, "score": min(score, 100), "reasons": reasons,
                        "missing": [s for s in need if s not in have]})
    results.sort(key=lambda j: (-j["score"], j["posted"]))
    unique, seen = [], set()
    for job in results:
        if (job["title"], job["company"]) not in seen:
            seen.add((job["title"], job["company"]))
            unique.append(job)
    return unique[:limit]
