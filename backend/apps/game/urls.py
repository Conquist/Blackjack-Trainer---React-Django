from django.urls import path

from . import views

app_name = "game"

urlpatterns = [
    path("rules/", views.default_rules, name="default-rules"),
]
