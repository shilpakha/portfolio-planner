from django.contrib import admin
from django.urls import include, path
from core.sign_in import SignInView
from core.views import health_check

urlpatterns = [
    path("", health_check, name="root-health-check"),
    path("admin/", admin.site.urls),
    path("api/health/", health_check, name="api-health-check"),
    path("api/portfolio/", include("portfolio.urls")),
    path("api/planning/", include("planning.urls")),
    path("api/auth/token/", SignInView.as_view(), name="api-token-auth"),
    path("api/portfolio/", include("portfolio.urls")),
]
