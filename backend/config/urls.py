from django.conf import settings
from django.http import FileResponse, HttpResponse
from django.urls import include, path


def index(request):
    page = settings.FRONTEND_DIST / "index.html"
    if page.exists():
        return FileResponse(page.open("rb"))
    return HttpResponse("API is running. Start the React app: cd frontend && npm run dev")


urlpatterns = [path("api/", include("api.urls")), path("", index)]
