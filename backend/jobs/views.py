from rest_framework.decorators import api_view, throttle_classes
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle

from . import db, rag
from . import resume as resume_tools


class LlmThrottle(AnonRateThrottle):
    """Protects your free Groq quota."""
    scope = "llm"
    rate = "10/min"


@api_view(["GET"])
def health(request):
    return Response({"ok": True, "jobs": db.query("SELECT COUNT(*) n FROM job")[0]["n"]})


@api_view(["GET"])
def job_list(request):
    p = request.query_params
    text = p.get("q", "").strip()[:100]
    f = rag.parse_query(text)
    terms = f["skills"] or [w for w in text.split() if w.isalnum()][:5]
    page = p.get("page", "1")
    page = min(max(int(page), 1), 500) if page.isdigit() else 1
    jobs = db.search([] if f["role"] else terms, f["role"], p.get("city") or f["city"],
                     p.get("type") or f["job_type"], f["max_min_exp"], limit=13, offset=(page - 1) * 12)
    return Response({"jobs": jobs[:12], "has_more": len(jobs) > 12})


@api_view(["GET"])
def companies(request):
    return Response(db.query("SELECT company, COUNT(*) openings FROM job GROUP BY company "
                             "ORDER BY openings DESC LIMIT 48"))


@api_view(["GET"])
def notes(request):
    return Response(rag.NOTES)


@api_view(["POST"])
@throttle_classes([LlmThrottle])
def chat(request):
    data = request.data if isinstance(request.data, dict) else {}
    message = str(data.get("message", "")).strip()[:1000]
    history = data.get("history")
    if not message:
        return Response({"error": "Message likho."}, status=400)
    return Response(rag.answer(message, history if isinstance(history, list) else []))


@api_view(["POST"])
@throttle_classes([LlmThrottle])
def resume(request):
    upload = request.FILES.get("file")
    if not upload:
        return Response({"error": "Resume file choose karo."}, status=400)
    try:
        profile = resume_tools.profile_from(resume_tools.extract_text(upload))
    except ValueError as error:
        return Response({"error": str(error)}, status=400)
    jobs = resume_tools.match(profile)
    return Response({"profile": profile, "jobs": jobs, "advice": resume_tools.advise(profile, jobs)})
