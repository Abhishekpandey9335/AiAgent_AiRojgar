from django.db import transaction
from rest_framework.decorators import api_view, throttle_classes
from rest_framework.response import Response

from chats.models import Conversation, Message
from jobs.catalog import ROLES
from rag import interview

from .history import summary
from .screening import passed
from .views import ChatThrottle


class InterviewThrottle(ChatThrottle):
    scope = "interview"
    rate = "20/min"


def _setup(request):
    data = request.data if isinstance(request.data, dict) else {}
    role, level = data.get("role"), data.get("level")
    if not isinstance(role, str) or role not in ROLES or level not in interview.LEVELS:
        return data, None, None
    return data, role, level


def _error(message):
    return Response({"error": message}, status=400)


@api_view(["GET"])
def options(request):
    return Response({"roles": list(ROLES), "levels": list(interview.LEVELS), "total": interview.TOTAL})


@api_view(["POST"])
@throttle_classes([InterviewThrottle])
def question(request):
    data, role, level = _setup(request)
    if not role:
        return _error("Choose a role and level.")
    if not passed(request.user, role, data.get("screening")):
        return _error("Upload a resume that scores 60 or more for this role to unlock the interview.")
    asked = data.get("asked")
    asked = [str(q)[:500] for q in asked][:interview.TOTAL] if isinstance(asked, list) else []
    background = str(data.get("background") or "").strip()[:1000]
    return Response({"question": interview.question(role, level, asked, background)})


@api_view(["POST"])
@throttle_classes([InterviewThrottle])
def answer(request):
    data, role, level = _setup(request)
    asked, reply = str(data.get("question", ""))[:500], str(data.get("answer", "")).strip()[:2000]
    if not role or not asked or not reply:
        return _error("Type your answer first.")
    return Response(interview.evaluate(role, level, asked, reply))


@api_view(["POST"])
def finish(request):
    """Saves the whole interview as a chat, so it appears in history and can be discussed later."""
    data, role, level = _setup(request)
    raw = data.get("items")
    if not role or not isinstance(raw, list):
        return _error("There is nothing to save.")
    items = []
    for item in raw[:interview.TOTAL]:
        if not isinstance(item, dict):
            continue
        score = item.get("score")
        items.append({"question": str(item.get("question", ""))[:500], "answer": str(item.get("answer", ""))[:2000],
                      "feedback": str(item.get("feedback", ""))[:800],
                      "better_answer": str(item.get("better_answer", ""))[:1200],
                      "score": score if type(score) is int and 0 <= score <= 10 else None})
    if not items:
        return _error("Answer at least one question.")
    with transaction.atomic():
        chat = Conversation.objects.create(user=request.user, title=f"Mock interview: {role}"[:80])
        messages = [("user", f"Start a {level.lower()} mock interview for {role}.")]
        for number, item in enumerate(items, 1):
            score = "" if item["score"] is None else f"**Score: {item['score']}/10**\n"
            better = f"\n\n**Better answer:** {item['better_answer']}" if item["better_answer"] else ""
            messages += [("bot", f"**Question {number}:** {item['question']}"), ("user", item["answer"]),
                         ("bot", f"{score}{item['feedback']}{better}")]
        messages.append(("bot", interview.report(items)))
        for role_name, text in messages:
            Message.objects.create(conversation=chat, role=role_name, text=text)
    return Response(summary(chat))
