import re

from django.core import signing
from rest_framework.decorators import api_view, throttle_classes
from rest_framework.response import Response

from jobs.catalog import ROLES
from rag.ingestion import loaders
from rag.intent import find_skills

from .views import UploadThrottle

PASS_MARK = 60
SALT = "resume-screening"


def passed(user, role, token):
    try:
        data = signing.loads(str(token), salt=SALT, max_age=7 * 24 * 3600)
    except signing.BadSignature:
        return False
    return data == {"user": user.pk, "role": role}


def evaluate(text, role):
    must, good = ROLES[role]
    found = set(find_skills(text))
    have = [s for s in must if s in found]
    extra = [s for s in good if s in found]
    low = text.lower()

    def has(pattern):
        return re.search(pattern, low) is not None

    parts = [
        ("Core skills", round(45 * len(have) / len(must)), 45),
        ("Other useful skills", round(15 * min(len(extra), 3) / 3), 15),
        ("Projects or experience", 15 if has(r"\b(projects?|experience|internship)\b") else 0, 15),
        ("Education", 10 if has(r"\b(education|b\.?tech|bca|mca|degree|college|university)\b") else 0, 10),
        ("Skills section", 5 if has(r"\bskills?\b") else 0, 5),
        ("Email", 5 if has(r"[\w.+-]+@[\w-]+\.\w+") else 0, 5),
        ("GitHub or LinkedIn", 5 if has(r"github|linkedin") else 0, 5),
    ]
    return {"score": min(89, sum(p[1] for p in parts)), "parts": [{"name": n, "got": g, "max": m} for n, g, m in parts],
            "have": have + extra, "missing": [s for s in must if s not in found]}


@api_view(["POST"])
@throttle_classes([UploadThrottle])
def screen(request):
    upload, role = request.FILES.get("file"), request.data.get("role")
    if role not in ROLES or not upload:
        return Response({"error": "Choose a role and a resume file."}, status=400)
    if upload.size > loaders.MAX_BYTES:
        return Response({"error": "The file must be smaller than 3 MB."}, status=400)
    try:
        text, _ = loaders.load_bytes(upload.name[:120], upload.read())
    except ValueError as error:
        return Response({"error": str(error)}, status=400)
    result = evaluate(text, role)
    result["passed"] = result["score"] >= PASS_MARK
    result["token"] = signing.dumps({"user": request.user.pk, "role": role}, salt=SALT) if result["passed"] else ""
    project = re.search(r"(?is)\bprojects?\b(.{0,500})", text)
    result["claims"] = f"Resume skills: {', '.join(result['have'])}. Projects: {project.group(1).strip() if project else ''}"[:900]
    return Response(result)
