from django.urls import path

from . import views

app_name = "training"

urlpatterns = [
    path("", views.status_view, name="status"),
    path("sessions/", views.start_session, name="session-start"),
    path("sessions/<int:session_id>/attempts/", views.add_attempt, name="attempt-create"),
]
