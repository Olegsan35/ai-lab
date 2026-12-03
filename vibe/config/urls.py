from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path

from exam import views as exam_views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/register/", exam_views.RegisterView.as_view(), name="register"),
    path(
        "accounts/login/",
        auth_views.LoginView.as_view(template_name="registration/login.html"),
        name="login",
    ),
    path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("", include("exam.urls")),
]
