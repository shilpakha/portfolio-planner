from rest_framework.permissions import BasePermission
from .models import Role


def get_user_role(user) -> str:
    if not user or not user.is_authenticated:
        return ""
    if user.is_superuser:
        return Role.ADMIN
    profile = getattr(user, "profile", None)
    return profile.role if profile else Role.CLIENT


class HasRolePermission(BasePermission):
    """Checks whether the authenticated user's role is allowed for the view."""

    allowed_roles: tuple[str, ...] = ()

    def has_permission(self, request, view) -> bool:
        role = get_user_role(request.user)
        if not role:
            return False
        if role == Role.ADMIN:
            return True
        allowed = getattr(view, "allowed_roles", self.allowed_roles)
        return role in allowed


class IsOwnerOrAdvisorOrManager(BasePermission):
    """Object-level check for records with a `.client` attribute."""

    def has_object_permission(self, request, view, obj) -> bool:
        user = request.user
        role = get_user_role(user)

        if role in (Role.ADMIN, Role.MANAGER):
            return True
        if role == Role.ADVISOR:
            client_profile = getattr(obj.client, "profile", None)
            return bool(client_profile and client_profile.assigned_advisor_id == user.id)
        return obj.client_id == user.id