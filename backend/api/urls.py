from django.urls import path

from . import auth, history, views

urlpatterns = [
    path("health/", views.health),
    path("auth/signup/", auth.signup),
    path("auth/login/", auth.login),
    path("auth/logout/", auth.logout),
    path("auth/me/", auth.me),
    path("conversations/", history.conversation_list),
    path("conversations/<uuid:chat_id>/", history.conversation),
    path("chat/", views.chat),
    path("files/", views.upload_file),
    path("links/", views.add_link),
]
