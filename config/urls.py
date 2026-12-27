from django.urls import include, path

urlpatterns = [
    path("", include("booking.urls")),
    path("accounts/", include("accounts.urls")),
    path("staff/", include("staffarea.urls")),
    path("reports/", include("reports.urls")),
]
