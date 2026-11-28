from django.urls import path

from . import views

app_name = "progress"

urlpatterns = [
    path("", views.status, name="status"),
    path("training/", views.training_progress, name="training"),
    path("balance/", views.balance_series, name="balance"),
    path("reset/", views.reset_stats, name="reset"),
]
