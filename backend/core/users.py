"""Admin-only: see who has registered, set roles, assign advisors, and delete accounts."""
from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Count
from rest_framework import serializers, status
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.permissions import BasePermission
from rest_framework.response import Response
from rest_framework.views import APIView

from portfolio.models import Role, UserProfile
from portfolio.permissions import get_user_role

User = get_user_model()


class IsAdmin(BasePermission):
    def has_permission(self, request, view):
        return get_user_role(request.user) == Role.ADMIN


def _users():
    return (
        User.objects.select_related("profile")
        .annotate(
            holding_count=Count("holdings", distinct=True),
            goal_count=Count("goals", distinct=True),
            plan_count=Count("recommendation_plans", distinct=True),
        )
        .order_by("username")
    )


def _describe(user):
    profile = getattr(user, "profile", None)
    return {
        "id": user.pk,
        "username": user.get_username(),
        "email": user.email,
        "role": get_user_role(user),
        "advisor": profile.assigned_advisor_id if profile else None,
        "joined": user.date_joined,
        "holdings": user.holding_count,
        "goals": user.goal_count,
        "plans": user.plan_count,
    }


def _get_changeable(pk):
    """Lock and return a user. Admins are off limits, so nobody can lock everyone out."""
    user = User.objects.select_for_update().filter(pk=pk).first()
    if user is None:
        raise NotFound("That user no longer exists.")
    if get_user_role(user) == Role.ADMIN:
        raise PermissionDenied("Admin accounts can't be changed here.")
    return user


class ChangeSerializer(serializers.Serializer):
    role = serializers.ChoiceField(choices=[Role.CLIENT, Role.ADVISOR, Role.MANAGER])
    advisor = serializers.IntegerField(allow_null=True)


class UserListView(APIView):
    permission_classes = [IsAdmin]

    def get(self, request):
        return Response([_describe(user) for user in _users()])


class UserDetailView(APIView):
    permission_classes = [IsAdmin]

    @transaction.atomic
    def patch(self, request, pk):
        serializer = ChangeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        role, advisor_id = serializer.validated_data["role"], serializer.validated_data["advisor"]
        user = _get_changeable(pk)
        if role != Role.CLIENT:
            advisor_id = None  # Only clients have an advisor.
        if advisor_id is not None and not (
            UserProfile.objects.select_for_update()
            .filter(user_id=advisor_id, role=Role.ADVISOR)
            .exclude(user=user)
            .exists()
        ):
            raise serializers.ValidationError({"detail": "That person is no longer an advisor."})
        UserProfile.objects.update_or_create(
            user=user, defaults={"role": role, "assigned_advisor_id": advisor_id}
        )
        if role != Role.ADVISOR:
            UserProfile.objects.filter(assigned_advisor=user).update(assigned_advisor=None)
        return Response(_describe(_users().get(pk=pk)))

    @transaction.atomic
    def delete(self, request, pk):
        user = _get_changeable(pk)
        # The name is checked too, so a stale page can't delete the wrong person.
        if request.data.get("username") != user.get_username():
            raise serializers.ValidationError({"detail": "The username doesn't match."})
        user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
