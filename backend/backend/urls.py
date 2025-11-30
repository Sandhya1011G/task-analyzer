from django.contrib import admin
from django.urls import path, include
from tasks import views  # import home view from tasks app

urlpatterns = [
    path("admin/", admin.site.urls),           # Django admin
    path("", views.home, name="home"),        # Root path (optional homepage)
    path("api/tasks/", include("tasks.urls")), # Include tasks app URLs
]
