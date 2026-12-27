from django.conf import settings
from django.http import FileResponse, HttpResponse
from django.urls import path

from jobs import views


def index(request):
    page = settings.FRONTEND_DIST / "index.html"
    if page.exists():
        return FileResponse(page.open("rb"))
    return HttpResponse("API is running. Start the React app: cd frontend && npm run dev")


urlpatterns = [
    path("api/health/", views.health),
    path("api/jobs/", views.job_list),
    path("api/companies/", views.companies),
    path("api/notes/", views.notes),
    path("api/chat/", views.chat),
    path("api/resume/", views.resume),
    path("", index),
]
