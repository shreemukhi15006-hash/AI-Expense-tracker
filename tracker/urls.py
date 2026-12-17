
from django.urls import path
from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("login/", views.login_view, name="login"),
    path("register/", views.register_view, name="register"),
    path("logout/", views.logout_view, name="logout"),
    path("face-register/", views.face_register_view, name="face_register"),
    path("face-login/", views.face_login_view, name="face_login"),
]
