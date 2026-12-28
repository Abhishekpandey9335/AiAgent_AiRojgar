"""A user's saved chats. Every query is filtered by request.user, so nobody can read another user's chats."""
from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view
from rest_framework.response import Response

from chats.models import Conversation
from rag import uploads


def session_key(user, session_id):
    """Uploaded files are scoped to the account as well as the chat."""
    return f"{user.pk}:{session_id}" if session_id else ""


def summary(chat):
    return {"id": str(chat.id), "title": chat.title, "updated": chat.updated.isoformat()}


@api_view(["GET"])
def conversation_list(request):
    return Response([summary(c) for c in request.user.conversations.all()[:200]])


@api_view(["GET", "PATCH", "DELETE"])
def conversation(request, chat_id):
    chat = get_object_or_404(Conversation, id=chat_id, user=request.user)
    key = session_key(request.user, chat.upload_session)
    if request.method == "DELETE":
        uploads.clear(key)
        chat.delete()
        return Response(status=204)
    if request.method == "PATCH":
        title = str(request.data.get("title", "")).strip()[:80] if isinstance(request.data, dict) else ""
        if not title:
            return Response({"error": "Type a name."}, status=400)
        chat.title = title
        chat.save()
        return Response(summary(chat))
    alive = {f["id"] for f in uploads.files(key, [f["id"] for f in chat.files])}
    return Response({**summary(chat), "session_id": chat.upload_session,
                     "files": [f for f in chat.files if f["id"] in alive],
                     "messages": [{"role": m.role, "text": m.text, "jobs": m.jobs, "sources": m.sources,
                                   "files": m.files} for m in chat.messages.all()]})
