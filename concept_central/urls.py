from django.contrib import admin
from django.urls import include, path

from concept_central import views as core_views

handler403 = "django.views.defaults.permission_denied"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", core_views.dashboard, name="dashboard"),
    path("accounts/", include("accounts.urls")),
    path("students/", include("students.urls")),
    path("education/", include("education.urls")),
    path("wellbeing/", include("wellbeing.urls")),
    path("famille/", include("family.urls")),
    path("notifications/", include("notifications.urls")),
]
