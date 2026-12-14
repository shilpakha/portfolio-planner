from django.contrib import admin
from django.urls import include, path
from rest_framework.authtoken.views import obtain_auth_token
from core.views import health_check

urlpatterns = [
    path("", health_check, name="root-health-check"),
    path("admin/", admin.site.urls),
    path("api/health/", health_check, name="api-health-check"),
    path("api/portfolio/", include("portfolio.urls")),
    path("api/planning/", include("planning.urls")),
    path("api/auth/token/", obtain_auth_token, name="api-token-auth"),
    path("api/portfolio/", include("portfolio.urls")),
]
