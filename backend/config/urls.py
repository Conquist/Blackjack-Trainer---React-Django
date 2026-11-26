from django.contrib import admin
from django.urls import include, path

from .views import health

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/health/", health, name="health"),
    path("api/users/", include("apps.users.urls")),
    path("api/game/", include("apps.game.urls")),
    path("api/academy/", include("apps.academy.urls")),
    path("api/training/", include("apps.training.urls")),
    path("api/progress/", include("apps.progress.urls")),
]
