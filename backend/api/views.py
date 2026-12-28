import re
import uuid

from django.db import transaction
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle

from chats.models import Conversation, Message
from jobs import db
from rag import pipeline, uploads
from rag.ingestion import loaders

from .history import session_key, summary


class ChatThrottle(UserRateThrottle):
    """Protects your free Groq quota."""
    scope = "llm"
    rate = "15/min"


class UploadThrottle(UserRateThrottle):
    scope = "upload"
    rate = "10/min"


def _session(value):
    value = str(value or "")
    return value if re.fullmatch(r"[A-Za-z0-9-]{16,64}", value) else ""


def _error(message):
    return Response({"error": message}, status=400)


@api_view(["GET"])
@permission_classes([AllowAny])
def health(request):
    return Response({"ok": True, "jobs": db.query("SELECT COUNT(*) n FROM job")[0]["n"]})


def _find_chat(user, chat_id):
    try:
        return Conversation.objects.filter(id=uuid.UUID(str(chat_id)), user=user).first()
    except ValueError:
        return None


@api_view(["POST"])
@throttle_classes([ChatThrottle])
def chat(request):
    data = request.data if isinstance(request.data, dict) else {}
    message = str(data.get("message", "")).strip()[:2000]
    plugins = data.get("plugins")
    file_ids, new_ids = ([str(i) for i in data.get(key) or [] if isinstance(i, str)][:5]
                         if isinstance(data.get(key), list) else [] for key in ("files", "new_files"))
    if not message and not new_ids:
        return _error("Type a message or attach a file.")
    conversation = _find_chat(request.user, data.get("conversation_id"))
    if data.get("conversation_id") and not conversation:
        return Response({"error": "This chat no longer exists."}, status=404)

    # History comes from the database, not from the browser.
    history = []
    if conversation:
        recent = conversation.messages.order_by("-id")[:8]
        history = [{"role": m.role, "text": m.text, "jobs": len(m.jobs)} for m in reversed(recent)]
    session_id = _session(data.get("session_id"))
    key = session_key(request.user, session_id)
    attached = [{k: f[k] for k in ("id", "name", "kind")} for f in uploads.files(key, file_ids)]
    result = pipeline.answer(message, history, key, file_ids, new_ids, plugins if isinstance(plugins, dict) else {})

    with transaction.atomic():
        if not conversation:
            title = message or (attached[0]["name"] if attached else "New chat")
            conversation = Conversation.objects.create(user=request.user, title=" ".join(title.split())[:60])
        conversation.upload_session, conversation.files = session_id, attached
        conversation.save()
        Message.objects.create(conversation=conversation, role="user", text=message,
                               files=[f for f in attached if f["id"] in new_ids])
        Message.objects.create(conversation=conversation, role="bot", text=result["reply"],
                               jobs=result["jobs"], sources=result["sources"])
    return Response({**result, "conversation": summary(conversation)})


@api_view(["POST"])
@throttle_classes([UploadThrottle])
def upload_file(request):
    upload = request.FILES.get("file")
    session = session_key(request.user, _session(request.data.get("session_id")))
    if not upload or not session:
        return _error("Choose a file.")
    if upload.size > loaders.MAX_BYTES:
        return _error("The file must be smaller than 3 MB.")
    try:
        name = upload.name[:120]
        text, kind = loaders.load_bytes(name, upload.read())
        return Response(uploads.add(session, name, text, kind))
    except ValueError as error:
        return _error(str(error))


@api_view(["POST"])
@throttle_classes([UploadThrottle])
def add_link(request):
    data = request.data if isinstance(request.data, dict) else {}
    url = str(data.get("url", "")).strip()[:500]
    session = session_key(request.user, _session(data.get("session_id")))
    if not url or not session:
        return _error("Paste a website link.")
    try:
        return Response(uploads.add(session, url, loaders.load_url(url), "link"))
    except ValueError as error:
        return _error(str(error))
