from django.urls import path

from . import views

app_name = "game"

urlpatterns = [
    path("rules/", views.default_rules, name="default-rules"),
    path("sessions/", views.create_session, name="session-create"),
    path("sessions/current/", views.current_session, name="session-current"),
    path("sessions/<int:session_id>/rounds/", views.start_round, name="round-start"),
    path("rounds/<int:round_id>/actions/", views.round_action, name="round-action"),
]
