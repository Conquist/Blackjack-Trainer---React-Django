from django.urls import path

from . import views

app_name = "academy"

urlpatterns = [
    path("", views.status, name="status"),
    path("levels/", views.LevelIndexView.as_view(), name="levels"),
    path("lessons/<slug:slug>/", views.LessonDetailView.as_view(), name="lesson-detail"),
]
