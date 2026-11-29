from django.urls import path

from . import views

urlpatterns = [
    path("csrf/", views.csrf, name="csrf"),
    path("register/", views.RegisterView.as_view(), name="register"),
    path("activate/", views.ActivateView.as_view(), name="activate"),
    path("activation/resend/", views.ResendActivationView.as_view(), name="activation-resend"),
    path("login/", views.LoginView.as_view(), name="login"),
    path("logout/", views.LogoutView.as_view(), name="logout"),
    path("me/", views.MeView.as_view(), name="me"),
    path("reload/", views.ReloadView.as_view(), name="reload"),
]
