from django.contrib import admin
from django.urls import include, path
from core.accounts import MeView, RegisterView, SignOutView
from core.invites import InviteCodeView
from core.password_reset import ForgotPasswordView, ResetPasswordView
from core.sign_in import SignInView
from core.users import UserDetailView, UserListView
from core.views import health_check

urlpatterns = [
    path("", health_check, name="root-health-check"),
    path("admin/", admin.site.urls),
    path("api/health/", health_check, name="api-health-check"),
    path("api/portfolio/", include("portfolio.urls")),
    path("api/planning/", include("planning.urls")),
    path("api/invite-code/", InviteCodeView.as_view(), name="api-invite-code"),
    path("api/users/", UserListView.as_view(), name="api-users"),
    path("api/users/<int:pk>/", UserDetailView.as_view(), name="api-user"),
    path("api/auth/token/", SignInView.as_view(), name="api-token-auth"),
    path("api/auth/register/", RegisterView.as_view(), name="api-register"),
    path("api/auth/password/forgot/", ForgotPasswordView.as_view(), name="api-password-forgot"),
    path("api/auth/password/reset/", ResetPasswordView.as_view(), name="api-password-reset"),
    path("api/auth/me/", MeView.as_view(), name="api-me"),
    path("api/auth/logout/", SignOutView.as_view(), name="api-logout"),
    path("api/portfolio/", include("portfolio.urls")),
]
