import uuid

from django.conf import settings
from django.db import models


class Conversation(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="conversations")
    title = models.CharField(max_length=80)
    upload_session = models.CharField(max_length=64, blank=True)
    files = models.JSONField(default=list)
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated"]


class Message(models.Model):
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name="messages")
    role = models.CharField(max_length=4)
    text = models.TextField(blank=True)
    jobs = models.JSONField(default=list)
    sources = models.JSONField(default=list)
    files = models.JSONField(default=list)

    class Meta:
        ordering = ["id"]
